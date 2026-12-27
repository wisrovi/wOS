use serde::Serialize;
use std::fs;
use std::path::Path;
use std::process::Command;

#[derive(Debug, Clone, Serialize)]
pub struct WifiNetwork {
    pub ssid: String,
    pub signal: String,
    pub security: String,
    pub in_use: bool,
}

#[derive(Debug, Clone, Serialize)]
pub struct BleAdapter {
    pub name: String,
    pub address: String,
    pub state: String,
}

#[derive(Debug, Clone, Serialize)]
pub struct NetQuickStatus {
    pub wifi_iface: Option<String>,
    pub wifi_state: String,
    pub wifi_networks: Vec<WifiNetwork>,
    pub ble_adapters: Vec<BleAdapter>,
    pub ble_available: bool,
}

fn find_wifi_iface() -> Option<String> {
    let rd = fs::read_dir("/sys/class/net").ok()?;
    for entry in rd.flatten() {
        let p = entry.path();
        if p.join("wireless").exists() || p.join("phy80211").exists() {
            return Some(entry.file_name().to_string_lossy().into_owned());
        }
    }
    None
}

fn scan_ble_adapters() -> Vec<BleAdapter> {
    let mut out = Vec::new();
    let Ok(rd) = fs::read_dir("/sys/class/bluetooth") else {
        return out;
    };
    for entry in rd.flatten() {
        let name = entry.file_name().to_string_lossy().into_owned();
        if !name.starts_with("hci") {
            continue;
        }
        let addr = fs::read_to_string(entry.path().join("address"))
            .map(|s| s.trim().to_string())
            .unwrap_or_else(|_| "00:00:00:00:00:00".to_string());
        out.push(BleAdapter {
            name,
            address: addr,
            state: "READY".to_string(),
        });
    }
    out
}

fn scan_wifi_networks(iface: Option<&str>) -> Vec<WifiNetwork> {
    // Try nmcli if available on host/container, else fallback to /proc/net/wireless
    if let Ok(out) = Command::new("nmcli")
        .args(["-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "dev", "wifi", "list"])
        .output()
    {
        if out.status.success() {
            let mut nets = Vec::new();
            for line in String::from_utf8_lossy(&out.stdout).lines() {
                let parts: Vec<&str> = line.split(':').collect();
                if parts.len() >= 4 && !parts[1].trim().is_empty() {
                    nets.push(WifiNetwork {
                        in_use: parts[0].trim() == "*",
                        ssid: parts[1].trim().to_string(),
                        signal: format!("{}%", parts[2].trim()),
                        security: if parts[3].trim().is_empty() { "OPEN".into() } else { parts[3].trim().into() },
                    });
                }
            }
            if !nets.is_empty() {
                return nets;
            }
        }
    }

    // Fallback: inspect live /proc/net/wireless link quality for active interface
    if let (Some(dev), Ok(raw)) = (iface, fs::read_to_string("/proc/net/wireless")) {
        for line in raw.lines().skip(2) {
            if let Some((ifname, rest)) = line.split_once(':') {
                if ifname.trim() == dev {
                    let link = rest.split_whitespace().nth(2).unwrap_or("0").trim_end_matches('.');
                    return vec![WifiNetwork {
                        ssid: format!("{dev} (Active Link)"),
                        signal: format!("{link}/70"),
                        security: "WPA2/WPA3".to_string(),
                        in_use: true,
                    }];
                }
            }
        }
    }
    Vec::new()
}

pub fn get_quick_status() -> NetQuickStatus {
    let wifi_iface = find_wifi_iface();
    let wifi_state = match &wifi_iface {
        Some(dev) => fs::read_to_string(format!("/sys/class/net/{dev}/operstate"))
            .map(|s| s.trim().to_string())
            .unwrap_or_else(|_| "unknown".to_string()),
        None => "no-adapter".to_string(),
    };
    let wifi_networks = scan_wifi_networks(wifi_iface.as_deref());
    let ble_adapters = scan_ble_adapters();
    let ble_available = !ble_adapters.is_empty();

    NetQuickStatus {
        wifi_iface,
        wifi_state,
        wifi_networks,
        ble_adapters,
        ble_available,
    }
}

pub fn is_valid_ssid(ssid: &str) -> bool {
    !ssid.is_empty() && ssid.len() <= 64 && !ssid.chars().any(|c| c.is_control())
}

pub fn connect_wifi(ssid: &str, password: &str) -> Result<String, String> {
    if !is_valid_ssid(ssid) {
        return Err("Invalid SSID".to_string());
    }
    if password.len() > 128 || password.chars().any(|c| c.is_control()) {
        return Err("Invalid passphrase".to_string());
    }
    if Path::new("/usr/bin/nmcli").exists() {
        let mut args = vec!["dev", "wifi", "connect", ssid];
        if !password.is_empty() {
            args.extend(["password", password]);
        }
        let out = Command::new("/usr/bin/nmcli")
            .args(&args)
            .output()
            .map_err(|e| e.to_string())?;
        if out.status.success() {
            return Ok(format!("Connected to {ssid}"));
        }
        return Err(String::from_utf8_lossy(&out.stderr).trim().to_string());
    }
    Err(format!(
        "Configuración preparada para '{ssid}'. El daemon de red del host gestiona el enlace físico (nmcli no presente en contenedor)."
    ))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_ssid_validation_blocks_control_chars() {
        assert!(is_valid_ssid("Wisrovi_5G"));
        assert!(!is_valid_ssid(""));
        assert!(!is_valid_ssid("bad\nssid"));
    }
}

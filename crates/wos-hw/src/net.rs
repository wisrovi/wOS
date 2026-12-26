use serde::{Deserialize, Serialize};
use std::fs;
use std::path::Path;

use crate::sysfs::{read_driver_symlink, read_sysfs_attr};

/// Represents a network interface and its bound kernel driver.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct NetworkInterface {
    pub name: String,
    pub operstate: String,
    pub mac_address: Option<String>,
    pub mtu: Option<u32>,
    pub driver: Option<String>,
}

/// Scans `/sys/class/net` for network interfaces and their bound drivers.
pub fn scan_network_interfaces(sys_root: &Path) -> Vec<NetworkInterface> {
    let net_dir = sys_root.join("class/net");
    let Ok(entries) = fs::read_dir(&net_dir) else {
        return Vec::new();
    };

    let mut ifaces = Vec::new();
    for entry in entries.flatten() {
        let name = entry.file_name().to_string_lossy().to_string();
        let path = entry.path();
        let operstate = read_sysfs_attr(&path, "operstate").unwrap_or_else(|| "unknown".to_string());
        let mac_address = read_sysfs_attr(&path, "address");
        let mtu = read_sysfs_attr(&path, "mtu").and_then(|s| s.parse::<u32>().ok());
        let driver = read_driver_symlink(&path.join("device"));

        ifaces.push(NetworkInterface {
            name,
            operstate,
            mac_address,
            mtu,
            driver,
        });
    }
    ifaces.sort_by(|a, b| a.name.cmp(&b.name));
    ifaces
}

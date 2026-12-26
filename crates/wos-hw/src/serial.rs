use serde::{Deserialize, Serialize};
use std::fs;
use std::path::Path;

use crate::sysfs::{read_driver_symlink, read_sysfs_attr, read_uevent_key};

/// Represents a hardware serial/UART port (e.g., ESP32 via `/dev/ttyACM0` or `/dev/ttyUSB0`).
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SerialDevice {
    pub name: String,
    pub dev_node: String,
    pub driver: Option<String>,
    pub vendor_id: Option<String>,
    pub product_id: Option<String>,
}

/// Scans `/sys/class/tty` for active hardware/USB serial ports.
pub fn scan_serial_devices(sys_root: &Path) -> Vec<SerialDevice> {
    let tty_dir = sys_root.join("class/tty");
    let Ok(entries) = fs::read_dir(&tty_dir) else {
        return Vec::new();
    };

    let mut devices = Vec::new();
    for entry in entries.flatten() {
        let name = entry.file_name().to_string_lossy().to_string();
        if !(name.starts_with("ttyUSB") || name.starts_with("ttyACM") || name.starts_with("ttyAMA")) {
            continue;
        }
        let path = entry.path();
        let dev_path = path.join("device");
        if !dev_path.exists() {
            continue;
        }

        let driver = read_driver_symlink(&dev_path).or_else(|| read_uevent_key(&dev_path, "DRIVER"));
        // Walk up to parent USB device if present to find idVendor / idProduct
        let (vendor_id, product_id) = fs::canonicalize(&dev_path)
            .ok()
            .and_then(|canon| {
                let mut cur = canon.as_path();
                for _ in 0..4 {
                    if let Some(vid) = read_sysfs_attr(cur, "idVendor") {
                        let pid = read_sysfs_attr(cur, "idProduct");
                        return Some((Some(vid), pid));
                    }
                    cur = cur.parent()?;
                }
                None
            })
            .unwrap_or((None, None));

        devices.push(SerialDevice {
            dev_node: format!("/dev/{name}"),
            name,
            driver,
            vendor_id,
            product_id,
        });
    }
    devices.sort_by(|a, b| a.name.cmp(&b.name));
    devices
}

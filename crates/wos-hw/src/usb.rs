use serde::{Deserialize, Serialize};
use std::fs;
use std::path::Path;

use crate::sysfs::{read_driver_symlink, read_sysfs_attr};

/// Represents a USB device and its bound kernel interface drivers.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct UsbDevice {
    pub bus_path: String,
    pub vendor_id: String,
    pub product_id: String,
    pub manufacturer: Option<String>,
    pub product: Option<String>,
    pub serial: Option<String>,
    pub drivers: Vec<String>,
}

/// Scans `/sys/bus/usb/devices` for top-level USB devices and their bound drivers.
pub fn scan_usb_devices(sys_root: &Path) -> Vec<UsbDevice> {
    let usb_dir = sys_root.join("bus/usb/devices");
    let Ok(entries) = fs::read_dir(&usb_dir) else {
        return Vec::new();
    };

    let mut devices = Vec::new();
    for entry in entries.flatten() {
        let name = entry.file_name().to_string_lossy().to_string();
        // Skip USB interface entries (contain ':') and root hubs without idVendor
        if name.contains(':') {
            continue;
        }
        let path = entry.path();
        let Some(vendor_id) = read_sysfs_attr(&path, "idVendor") else {
            continue;
        };
        let product_id = read_sysfs_attr(&path, "idProduct").unwrap_or_default();

        let mut drivers = Vec::new();
        if let Some(drv) = read_driver_symlink(&path) {
            drivers.push(drv);
        }
        // Check interface subdirectories (e.g., 1-2:1.0) for bound kernel drivers
        if let Ok(sub_entries) = fs::read_dir(&path) {
            for sub in sub_entries.flatten() {
                let sub_name = sub.file_name().to_string_lossy().to_string();
                if sub_name.starts_with(&format!("{name}:")) {
                    if let Some(drv) = read_driver_symlink(&sub.path()) {
                        if !drivers.contains(&drv) {
                            drivers.push(drv);
                        }
                    }
                }
            }
        }

        devices.push(UsbDevice {
            bus_path: name,
            vendor_id,
            product_id,
            manufacturer: read_sysfs_attr(&path, "manufacturer"),
            product: read_sysfs_attr(&path, "product"),
            serial: read_sysfs_attr(&path, "serial"),
            drivers,
        });
    }
    devices.sort_by(|a, b| a.bus_path.cmp(&b.bus_path));
    devices
}

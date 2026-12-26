use serde::{Deserialize, Serialize};
use std::fs;
use std::path::Path;

use crate::sysfs::{read_driver_symlink, read_sysfs_attr, read_uevent_key};

/// Represents a PCIe/PCI device and its bound Linux kernel driver.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PciDevice {
    pub slot: String,
    pub vendor_id: String,
    pub device_id: String,
    pub class_code: String,
    pub driver: Option<String>,
    pub modalias: Option<String>,
}

/// Scans `/sys/bus/pci/devices` (or a custom sysfs root for testing).
pub fn scan_pci_devices(sys_root: &Path) -> Vec<PciDevice> {
    let pci_dir = sys_root.join("bus/pci/devices");
    let Ok(entries) = fs::read_dir(&pci_dir) else {
        return Vec::new();
    };

    let mut devices = Vec::new();
    for entry in entries.flatten() {
        let path = entry.path();
        let slot = entry.file_name().to_string_lossy().to_string();
        let vendor_id = read_sysfs_attr(&path, "vendor").unwrap_or_default();
        let device_id = read_sysfs_attr(&path, "device").unwrap_or_default();
        let class_code = read_sysfs_attr(&path, "class").unwrap_or_default();
        let driver = read_driver_symlink(&path).or_else(|| read_uevent_key(&path, "DRIVER"));
        let modalias = read_sysfs_attr(&path, "modalias");

        devices.push(PciDevice {
            slot,
            vendor_id,
            device_id,
            class_code,
            driver,
            modalias,
        });
    }
    devices.sort_by(|a, b| a.slot.cmp(&b.slot));
    devices
}

use serde::{Deserialize, Serialize};
use std::fs;
use std::path::Path;

use crate::sysfs::{read_driver_symlink, read_sysfs_attr};

/// Represents a top-level block storage device and its bound driver.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct BlockDevice {
    pub name: String,
    pub size_bytes: u64,
    pub model: Option<String>,
    pub driver: Option<String>,
}

/// Scans `/sys/class/block` for physical/virtual disks (excluding partitions and loop/ram).
pub fn scan_block_devices(sys_root: &Path) -> Vec<BlockDevice> {
    let block_dir = sys_root.join("class/block");
    let Ok(entries) = fs::read_dir(&block_dir) else {
        return Vec::new();
    };

    let mut disks = Vec::new();
    for entry in entries.flatten() {
        let name = entry.file_name().to_string_lossy().to_string();
        if name.starts_with("loop") || name.starts_with("ram") {
            continue;
        }
        let path = entry.path();
        // Partitions have a `partition` attribute file; skip them to list whole disks
        if path.join("partition").exists() {
            continue;
        }
        let sectors = read_sysfs_attr(&path, "size")
            .and_then(|s| s.parse::<u64>().ok())
            .unwrap_or(0);
        let dev_dir = path.join("device");
        let model = read_sysfs_attr(&dev_dir, "model");
        let driver = read_driver_symlink(&dev_dir);

        disks.push(BlockDevice {
            name,
            size_bytes: sectors * 512,
            model,
            driver,
        });
    }
    disks.sort_by(|a, b| a.name.cmp(&b.name));
    disks
}

use std::fs;
use std::path::Path;

/// Reads a trimmed UTF-8 string from a sysfs attribute file, returning `None` if unreadable.
pub fn read_sysfs_attr(path: &Path, attr: &str) -> Option<String> {
    let content = fs::read_to_string(path.join(attr)).ok()?;
    let trimmed = content.trim();
    if trimmed.is_empty() {
        None
    } else {
        Some(trimmed.to_string())
    }
}

/// Resolves the bound Linux kernel driver name from a sysfs device `driver` symlink.
pub fn read_driver_symlink(device_path: &Path) -> Option<String> {
    let target = fs::read_link(device_path.join("driver")).ok()?;
    target
        .file_name()
        .and_then(|n| n.to_str())
        .map(|s| s.to_string())
}

/// Extracts `KEY=VALUE` from a sysfs `uevent` file.
pub fn read_uevent_key(device_path: &Path, key: &str) -> Option<String> {
    let content = fs::read_to_string(device_path.join("uevent")).ok()?;
    for line in content.lines() {
        if let Some((k, v)) = line.split_once('=') {
            if k == key && !v.trim().is_empty() {
                return Some(v.trim().to_string());
            }
        }
    }
    None
}

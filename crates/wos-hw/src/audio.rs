use serde::{Deserialize, Serialize};
use std::fs;
use std::path::Path;

use crate::sysfs::{read_driver_symlink, read_sysfs_attr};

/// Represents an ALSA/sound card and its bound Linux audio driver.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AudioDevice {
    pub card_name: String,
    pub id: Option<String>,
    pub driver: Option<String>,
}

/// Scans `/sys/class/sound/card*` for audio hardware and bound kernel drivers.
pub fn scan_audio_devices(sys_root: &Path) -> Vec<AudioDevice> {
    let sound_dir = sys_root.join("class/sound");
    let Ok(entries) = fs::read_dir(&sound_dir) else {
        return Vec::new();
    };

    let mut cards = Vec::new();
    for entry in entries.flatten() {
        let name = entry.file_name().to_string_lossy().to_string();
        if !name.starts_with("card") || name.contains('-') {
            continue;
        }
        let path = entry.path();
        let id = read_sysfs_attr(&path, "id");
        let driver = read_driver_symlink(&path.join("device"));
        cards.push(AudioDevice {
            card_name: name,
            id,
            driver,
        });
    }
    cards.sort_by(|a, b| a.card_name.cmp(&b.card_name));
    cards
}

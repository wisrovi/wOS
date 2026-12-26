pub mod audio;
pub mod block;
pub mod gpu;
pub mod net;
pub mod pci;
pub mod serial;
pub mod sysfs;
pub mod usb;

use serde::{Deserialize, Serialize};
use std::collections::BTreeSet;
use std::fs;
use std::path::Path;

use audio::{scan_audio_devices, AudioDevice};
use block::{scan_block_devices, BlockDevice};
use gpu::{scan_gpus, GpuDevice};
use net::{scan_network_interfaces, NetworkInterface};
use pci::{scan_pci_devices, PciDevice};
use serial::{scan_serial_devices, SerialDevice};
use usb::{scan_usb_devices, UsbDevice};

/// High-level readiness summary for Wisrovi workloads.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ReadinessSummary {
    pub mlops_gpu_ready: bool,
    pub audio_dsp_ready: bool,
    pub iot_serial_ready: bool,
    pub network_ready: bool,
    pub active_driver_count: usize,
    pub active_drivers: Vec<String>,
}

/// Complete hardware and Linux kernel driver manifest discovered by wOS.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HardwareManifest {
    pub kernel_release: String,
    pub architecture: String,
    pub gpus: Vec<GpuDevice>,
    pub pci_devices: Vec<PciDevice>,
    pub usb_devices: Vec<UsbDevice>,
    pub serial_devices: Vec<SerialDevice>,
    pub audio_devices: Vec<AudioDevice>,
    pub network_interfaces: Vec<NetworkInterface>,
    pub block_devices: Vec<BlockDevice>,
    pub readiness: ReadinessSummary,
}

fn read_kernel_release() -> String {
    fs::read_to_string("/proc/sys/kernel/osrelease")
        .map(|s| s.trim().to_string())
        .unwrap_or_else(|_| "unknown".to_string())
}

/// Scans `/sys` (or a custom sysfs root for testing) and builds the full `HardwareManifest`.
pub fn scan_sysfs(sys_root: &Path) -> HardwareManifest {
    let pci_devices = scan_pci_devices(sys_root);
    let usb_devices = scan_usb_devices(sys_root);
    let serial_devices = scan_serial_devices(sys_root);
    let gpus = scan_gpus(&pci_devices);
    let audio_devices = scan_audio_devices(sys_root);
    let network_interfaces = scan_network_interfaces(sys_root);
    let block_devices = scan_block_devices(sys_root);

    let mut drivers = BTreeSet::new();
    for d in &pci_devices {
        if let Some(drv) = &d.driver {
            drivers.insert(drv.clone());
        }
    }
    for d in &usb_devices {
        for drv in &d.drivers {
            drivers.insert(drv.clone());
        }
    }
    for d in &serial_devices {
        if let Some(drv) = &d.driver {
            drivers.insert(drv.clone());
        }
    }
    for d in &audio_devices {
        if let Some(drv) = &d.driver {
            drivers.insert(drv.clone());
        }
    }
    for d in &network_interfaces {
        if let Some(drv) = &d.driver {
            drivers.insert(drv.clone());
        }
    }
    for d in &block_devices {
        if let Some(drv) = &d.driver {
            drivers.insert(drv.clone());
        }
    }
    for g in &gpus {
        if let Some(drv) = &g.kernel_driver {
            drivers.insert(drv.clone());
        }
    }

    let mlops_gpu_ready = gpus.iter().any(|g| g.cuda_ready);
    let audio_dsp_ready = !audio_devices.is_empty();
    let iot_serial_ready = !serial_devices.is_empty();
    let network_ready = network_interfaces
        .iter()
        .any(|n| n.name != "lo" && n.operstate == "up");

    let active_drivers: Vec<String> = drivers.into_iter().collect();
    let active_driver_count = active_drivers.len();

    HardwareManifest {
        kernel_release: read_kernel_release(),
        architecture: std::env::consts::ARCH.to_string(),
        gpus,
        pci_devices,
        usb_devices,
        serial_devices,
        audio_devices,
        network_interfaces,
        block_devices,
        readiness: ReadinessSummary {
            mlops_gpu_ready,
            audio_dsp_ready,
            iot_serial_ready,
            network_ready,
            active_driver_count,
            active_drivers,
        },
    }
}

/// Scans the live host `/sys` tree.
pub fn scan_all() -> HardwareManifest {
    scan_sysfs(Path::new("/sys"))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::os::unix::fs::symlink;

    #[test]
    fn test_scan_mock_sysfs_discovers_drivers() {
        let tmp = std::env::temp_dir().join(format!("wos_hw_test_{}", std::process::id()));
        let _ = fs::remove_dir_all(&tmp);

        // Mock PCI GPU (NVIDIA 0x10de, class 0x030000) with driver symlink `nvidia`
        let pci_dev = tmp.join("bus/pci/devices/0000:01:00.0");
        fs::create_dir_all(&pci_dev).unwrap();
        fs::write(pci_dev.join("vendor"), "0x10de\n").unwrap();
        fs::write(pci_dev.join("device"), "0x1f95\n").unwrap();
        fs::write(pci_dev.join("class"), "0x030000\n").unwrap();
        let drv_target = tmp.join("bus/pci/drivers/nvidia");
        fs::create_dir_all(&drv_target).unwrap();
        symlink(&drv_target, pci_dev.join("driver")).unwrap();

        // Mock Serial ESP32 ttyACM0 with driver `cdc_acm`
        let tty_dev = tmp.join("class/tty/ttyACM0/device");
        fs::create_dir_all(&tty_dev).unwrap();
        let acm_drv = tmp.join("bus/usb/drivers/cdc_acm");
        fs::create_dir_all(&acm_drv).unwrap();
        symlink(&acm_drv, tty_dev.join("driver")).unwrap();

        // Mock Audio card0 with `snd_hda_intel`
        let audio_dev = tmp.join("class/sound/card0/device");
        fs::create_dir_all(&audio_dev).unwrap();
        fs::write(tmp.join("class/sound/card0/id"), "PCH\n").unwrap();
        let snd_drv = tmp.join("bus/pci/drivers/snd_hda_intel");
        fs::create_dir_all(&snd_drv).unwrap();
        symlink(&snd_drv, audio_dev.join("driver")).unwrap();

        // Mock Network eth0 up with `e1000e`
        let net_dev = tmp.join("class/net/eth0/device");
        fs::create_dir_all(&net_dev).unwrap();
        fs::write(tmp.join("class/net/eth0/operstate"), "up\n").unwrap();
        fs::write(tmp.join("class/net/eth0/mtu"), "1500\n").unwrap();
        let net_drv = tmp.join("bus/pci/drivers/e1000e");
        fs::create_dir_all(&net_drv).unwrap();
        symlink(&net_drv, net_dev.join("driver")).unwrap();

        let manifest = scan_sysfs(&tmp);
        assert_eq!(manifest.pci_devices.len(), 1);
        assert_eq!(manifest.pci_devices[0].driver.as_deref(), Some("nvidia"));
        assert_eq!(manifest.serial_devices.len(), 1);
        assert_eq!(manifest.serial_devices[0].driver.as_deref(), Some("cdc_acm"));
        assert_eq!(manifest.audio_devices.len(), 1);
        assert_eq!(manifest.audio_devices[0].driver.as_deref(), Some("snd_hda_intel"));
        assert!(manifest.readiness.iot_serial_ready);
        assert!(manifest.readiness.audio_dsp_ready);
        assert!(manifest.readiness.network_ready);
        assert!(manifest.readiness.active_drivers.contains(&"cdc_acm".to_string()));
        assert!(manifest.readiness.active_drivers.contains(&"nvidia".to_string()));

        let _ = fs::remove_dir_all(&tmp);
    }
}

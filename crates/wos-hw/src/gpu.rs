use serde::{Deserialize, Serialize};
use std::fs;
use std::path::Path;
use std::process::Command;

use crate::pci::PciDevice;

/// Represents a detected GPU device, its kernel driver, and optional CUDA/NVML telemetry.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GpuDevice {
    pub name: String,
    pub vendor: String,
    pub pci_slot: Option<String>,
    pub kernel_driver: Option<String>,
    pub driver_version: Option<String>,
    pub vram_mb: Option<u64>,
    pub cuda_ready: bool,
}

fn vendor_name(vendor_id: &str) -> &'static str {
    match vendor_id {
        "0x10de" => "NVIDIA",
        "0x1002" => "AMD",
        "0x8086" => "Intel",
        _ => "Unknown",
    }
}

/// Queries `nvidia-smi` if present in the container/host to obtain exact GPU model, driver version, and VRAM.
fn query_nvidia_smi() -> Vec<(String, String, u64)> {
    let Ok(output) = Command::new("nvidia-smi")
        .args([
            "--query-gpu=name,driver_version,memory.total",
            "--format=csv,noheader,nounits",
        ])
        .output()
    else {
        return Vec::new();
    };

    if !output.status.success() {
        return Vec::new();
    }

    let stdout = String::from_utf8_lossy(&output.stdout);
    let mut results = Vec::new();
    for line in stdout.lines() {
        let parts: Vec<&str> = line.split(',').map(|s| s.trim()).collect();
        if parts.len() >= 3 {
            let vram = parts[2].parse::<u64>().unwrap_or(0);
            results.push((parts[0].to_string(), parts[1].to_string(), vram));
        }
    }
    results
}

/// Discovers GPUs from PCIe display controllers (class `0x03xxxx`) and enriches with NVIDIA driver/VRAM info.
pub fn scan_gpus(pci_devices: &[PciDevice]) -> Vec<GpuDevice> {
    let nvidia_smi_info = query_nvidia_smi();
    let nvidia_proc_version = fs::read_to_string("/proc/driver/nvidia/version")
        .ok()
        .and_then(|s| s.lines().next().map(|l| l.trim().to_string()));
    let has_nvidia_dev = Path::new("/dev/nvidia0").exists() || Path::new("/dev/nvidiactl").exists();

    let mut gpus = Vec::new();
    let mut nv_idx = 0usize;

    for dev in pci_devices {
        if !dev.class_code.starts_with("0x03") {
            continue;
        }
        let vendor = vendor_name(&dev.vendor_id).to_string();
        if vendor == "NVIDIA" {
            let (name, driver_version, vram_mb) = if let Some((n, dv, mem)) = nvidia_smi_info.get(nv_idx) {
                nv_idx += 1;
                (n.clone(), Some(dv.clone()), Some(*mem))
            } else {
                (
                    format!("NVIDIA PCIe GPU ({})", dev.device_id),
                    nvidia_proc_version.clone(),
                    None,
                )
            };
            let cuda_ready = has_nvidia_dev || !nvidia_smi_info.is_empty();
            gpus.push(GpuDevice {
                name,
                vendor,
                pci_slot: Some(dev.slot.clone()),
                kernel_driver: dev.driver.clone(),
                driver_version,
                vram_mb,
                cuda_ready,
            });
        } else {
            gpus.push(GpuDevice {
                name: format!("{vendor} Display Controller ({})", dev.device_id),
                vendor,
                pci_slot: Some(dev.slot.clone()),
                kernel_driver: dev.driver.clone(),
                driver_version: None,
                vram_mb: None,
                cuda_ready: false,
            });
        }
    }

    // Fallback if PCI sysfs was filtered in a container but NVIDIA runtime injected nvidia-smi / /dev/nvidia0
    if gpus.is_empty() && !nvidia_smi_info.is_empty() {
        for (name, dv, mem) in nvidia_smi_info {
            gpus.push(GpuDevice {
                name,
                vendor: "NVIDIA".to_string(),
                pci_slot: None,
                kernel_driver: Some("nvidia".to_string()),
                driver_version: Some(dv),
                vram_mb: Some(mem),
                cuda_ready: true,
            });
        }
    }

    gpus
}

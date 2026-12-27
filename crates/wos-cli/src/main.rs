use std::env;
use std::process::{Command, ExitCode};

fn print_help() {
    println!(
        "wOS CLI v{} — Rust + Python 3.15.3 Operating System\n\
         Author: William Steve Rodriguez Villamizar (Wisrovi)\n\n\
         USAGE:\n\
           wos hw scan [--json]       Scan all hardware and bound Linux kernel drivers\n\
           wos hw check               Verify readiness for MLOps, Audio DSP, IoT, and Network\n\
           wos status                 Show OS, Python 3.15.3, and driver summary\n\
           wos projects               List registered Wisrovi project profiles\n\
           wos run <profile>          Validate drivers and run a Wisrovi project profile\n\
           wos mcp                    Start the wos-mcp stdio server for LLM agents\n\
           wos info                   Show Desktop GUI & SSH access endpoints\n\
           wos install --plan <disk>  Preview A/B bare-metal partition layout for <disk>\n\
           wos version                Show wOS version\n",
        env!("CARGO_PKG_VERSION")
    );
}

fn cmd_hw_scan(as_json: bool) {
    let m = wos_hw::scan_all();
    if as_json {
        println!("{}", serde_json::to_string_pretty(&m).unwrap());
        return;
    }

    println!("=== wOS Hardware & Driver Discovery ===");
    println!("Kernel: {} | Arch: {}", m.kernel_release, m.architecture);
    println!(
        "Active Kernel Drivers ({}): {}",
        m.readiness.active_driver_count,
        m.readiness.active_drivers.join(", ")
    );

    println!("\n[GPUs] ({})", m.gpus.len());
    for g in &m.gpus {
        println!(
            "  - {} [{}] | driver={} | vram={} MB | cuda_ready={}",
            g.name,
            g.vendor,
            g.kernel_driver.as_deref().unwrap_or("none"),
            g.vram_mb.map(|v| v.to_string()).unwrap_or_else(|| "?".into()),
            g.cuda_ready
        );
    }

    println!("\n[Serial / IoT Ports] ({})", m.serial_devices.len());
    for s in &m.serial_devices {
        println!(
            "  - {} | driver={} | vid:pid={}:{}",
            s.dev_node,
            s.driver.as_deref().unwrap_or("none"),
            s.vendor_id.as_deref().unwrap_or("?"),
            s.product_id.as_deref().unwrap_or("?")
        );
    }

    println!("\n[Audio / DSP Cards] ({})", m.audio_devices.len());
    for a in &m.audio_devices {
        println!(
            "  - {} ({}) | driver={}",
            a.card_name,
            a.id.as_deref().unwrap_or("?"),
            a.driver.as_deref().unwrap_or("none")
        );
    }

    println!("\n[Network Interfaces] ({})", m.network_interfaces.len());
    for n in &m.network_interfaces {
        println!(
            "  - {} | state={} | driver={}",
            n.name,
            n.operstate,
            n.driver.as_deref().unwrap_or("virtual/none")
        );
    }

    println!("\n[Block Storage] ({})", m.block_devices.len());
    for b in &m.block_devices {
        let gb = b.size_bytes as f64 / (1024.0 * 1024.0 * 1024.0);
        println!(
            "  - /dev/{} | {:.1} GB | model={} | driver={}",
            b.name,
            gb,
            b.model.as_deref().unwrap_or("?"),
            b.driver.as_deref().unwrap_or("none")
        );
    }
}

fn cmd_hw_check() -> ExitCode {
    let m = wos_hw::scan_all();
    let r = &m.readiness;
    println!("=== wOS Workload Hardware Readiness ===");
    println!("  MLOps / GPU (NVIDIA/CUDA): {}", if r.mlops_gpu_ready { "READY" } else { "NOT DETECTED" });
    println!("  Audio / DSP (ALSA):        {}", if r.audio_dsp_ready { "READY" } else { "NOT DETECTED" });
    println!("  IoT / Serial (ESP32):      {}", if r.iot_serial_ready { "READY" } else { "NOT DETECTED" });
    println!("  Network (NIC Up):          {}", if r.network_ready { "READY" } else { "NOT DETECTED" });
    println!("  Total Kernel Drivers:      {}", r.active_driver_count);
    ExitCode::SUCCESS
}

fn has_python3() -> bool {
    std::path::Path::new("/usr/local/bin/python3").exists()
        || std::path::Path::new("/usr/bin/python3").exists()
}

fn cmd_status_rust() -> ExitCode {
    let m = wos_hw::scan_all();
    let profiles_dir = env::var("WOS_PROFILES_DIR").unwrap_or_else(|_| "/opt/wos/profiles".to_string());
    let profile_count = std::fs::read_dir(&profiles_dir)
        .map(|d| d.filter_map(Result::ok).filter(|e| e.path().extension().and_then(|s| s.to_str()) == Some("toml")).count())
        .unwrap_or(0);
    let summary = serde_json::json!({
        "os": "wOS",
        "version": env!("CARGO_PKG_VERSION"),
        "runtime": "pure-rust-nano",
        "architecture": m.architecture,
        "kernel_release": m.kernel_release,
        "active_driver_count": m.readiness.active_driver_count,
        "gpus": m.gpus.len(),
        "serial_devices": m.serial_devices.len(),
        "audio_devices": m.audio_devices.len(),
        "network_interfaces": m.network_interfaces.len(),
        "registered_profiles": profile_count,
    });
    println!("{}", serde_json::to_string_pretty(&summary).unwrap_or_default());
    ExitCode::SUCCESS
}

fn cmd_projects_rust() -> ExitCode {
    let profiles_dir = env::var("WOS_PROFILES_DIR").unwrap_or_else(|_| "/opt/wos/profiles".to_string());
    let Ok(entries) = std::fs::read_dir(&profiles_dir) else {
        eprintln!("No profiles directory found at {profiles_dir}");
        return ExitCode::from(1);
    };
    let mut names: Vec<String> = entries
        .filter_map(Result::ok)
        .filter_map(|e| {
            let p = e.path();
            if p.extension().and_then(|s| s.to_str()) == Some("toml") {
                p.file_stem().map(|s| s.to_string_lossy().into_owned())
            } else {
                None
            }
        })
        .collect();
    names.sort();
    for n in names {
        println!("- {n}");
    }
    ExitCode::SUCCESS
}

fn run_python_module(args: &[&str]) -> ExitCode {
    let status = Command::new("python3").args(args).status();
    match status {
        Ok(s) if s.success() => ExitCode::SUCCESS,
        Ok(s) => ExitCode::from(s.code().unwrap_or(1) as u8),
        Err(e) => {
            eprintln!("Failed to invoke python3: {e}");
            ExitCode::from(1)
        }
    }
}

fn main() -> ExitCode {
    let args: Vec<String> = env::args().skip(1).collect();
    if args.is_empty() {
        print_help();
        return ExitCode::SUCCESS;
    }

    match args.iter().map(String::as_str).collect::<Vec<_>>().as_slice() {
        ["--help"] | ["-h"] | ["help"] => {
            print_help();
            ExitCode::SUCCESS
        }
        ["hw", "scan"] => {
            cmd_hw_scan(false);
            ExitCode::SUCCESS
        }
        ["hw", "scan", "--json"] => {
            cmd_hw_scan(true);
            ExitCode::SUCCESS
        }
        ["hw", "check"] => cmd_hw_check(),
        ["status"] => {
            if has_python3() {
                run_python_module(&["-m", "wos_runtime.orchestrator", "--status"])
            } else {
                cmd_status_rust()
            }
        }
        ["projects"] => {
            if has_python3() {
                run_python_module(&["-m", "wos_runtime.orchestrator", "--list"])
            } else {
                cmd_projects_rust()
            }
        }
        ["run", profile] => run_python_module(&["-m", "wos_runtime.orchestrator", "--run", profile]),
        ["mcp"] => run_python_module(&["-m", "wos_runtime.mcp_server"]),
        ["version"] | ["--version"] | ["-V"] => {
            if has_python3() {
                println!("wOS {} (Built From Scratch — Rust + Python 3.15.3)", env!("CARGO_PKG_VERSION"));
            } else {
                println!("wOS {} (Built From Scratch — Pure Rust + Static musl)", env!("CARGO_PKG_VERSION"));
            }
            ExitCode::SUCCESS
        }
        ["info"] => {
            let gui_port = env::var("WOS_GUI_PORT").unwrap_or_else(|_| "8899".to_string());
            let ssh_port = env::var("WOS_SSH_PORT").unwrap_or_else(|_| "2222".to_string());
            let headless = env::var("WOS_HEADLESS").map(|v| v == "1").unwrap_or(false)
                || !std::path::Path::new("/usr/local/bin/wos-desktop").exists();
            println!("wOS {} — Binary Universe OS", env!("CARGO_PKG_VERSION"));
            if headless {
                println!("  Edition:     Headless (Server / Nano — no GUI)");
            } else {
                println!("  Desktop GUI: http://localhost:{gui_port}");
            }
            println!("  SSH Access:  ssh -p {ssh_port} root@localhost");
            ExitCode::SUCCESS
        }
        ["install", "--plan", disk] => {
            println!("=== wOS Bare-Metal A/B Partition Plan for {disk} ===");
            println!("  1. {disk}p1  512 MiB   FAT32   /boot/efi   (GRUB UEFI + splash.gif)");
            println!("  2. {disk}p2  2.0 GiB   SquashFS Slot A     (wOS RootFS Active)");
            println!("  3. {disk}p3  2.0 GiB   SquashFS Slot B     (wOS RootFS Rollback)");
            println!("  4. {disk}p4  Rest      ext4    /var/lib/wos (Persistent apps, SSH, notes)");
            ExitCode::SUCCESS
        }
        _ => {
            eprintln!("Unknown command: {}", args.join(" "));
            print_help();
            ExitCode::from(2)
        }
    }
}

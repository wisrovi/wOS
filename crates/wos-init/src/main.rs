use std::env;
use std::fs;
use std::path::Path;
use std::process::{Child, Command, ExitCode};
use std::thread;
use std::time::Duration;

fn write_hardware_snapshot(state_dir: &Path) {
    let _ = fs::create_dir_all(state_dir);
    let manifest = wos_hw::scan_all();
    let out_path = state_dir.join("hardware.json");
    match serde_json::to_string_pretty(&manifest) {
        Ok(json) => {
            if let Err(e) = fs::write(&out_path, json) {
                eprintln!("[wos-init] failed to write {}: {e}", out_path.display());
            } else {
                println!(
                    "[wos-init] hardware snapshot written to {} ({} active drivers, {} GPUs, {} serial, {} audio)",
                    out_path.display(),
                    manifest.readiness.active_driver_count,
                    manifest.gpus.len(),
                    manifest.serial_devices.len(),
                    manifest.audio_devices.len()
                );
            }
        }
        Err(e) => eprintln!("[wos-init] failed to serialize hardware manifest: {e}"),
    }
}

fn spawn_python_daemon() -> Option<Child> {
    let cmd = Command::new("python3")
        .args(["-m", "wos_runtime.orchestrator", "--daemon"])
        .spawn();
    match cmd {
        Ok(child) => {
            println!("[wos-init] started wos_runtime daemon (pid={})", child.id());
            Some(child)
        }
        Err(e) => {
            eprintln!("[wos-init] failed to start Python 3.15 runtime daemon: {e}");
            None
        }
    }
}

fn spawn_desktop_daemon() -> Option<Child> {
    match Command::new("/usr/local/bin/wos-desktop").spawn() {
        Ok(child) => {
            println!("[wos-init] started Rust wos-desktop (pid={})", child.id());
            Some(child)
        }
        Err(e) => {
            eprintln!("[wos-init] failed to start Rust wos-desktop: {e}");
            None
        }
    }
}

fn configure_and_spawn_ssh() -> Option<Child> {
    let ssh_dir = Path::new("/etc/dropbear");
    let _ = fs::create_dir_all(ssh_dir);
    let _ = fs::create_dir_all("/root/.ssh");

    // Optional public key injection via WOS_SSH_PUBKEY (disables password auth when set)
    let mut key_only = false;
    if let Ok(pubkey) = env::var("WOS_SSH_PUBKEY") {
        let trimmed = pubkey.trim();
        if !trimmed.is_empty() {
            let _ = fs::write("/root/.ssh/authorized_keys", format!("{trimmed}\n"));
            key_only = true;
        }
    }

    let port = env::var("WOS_SSH_PORT").unwrap_or_else(|_| "2222".to_string());
    let mut args = vec!["-R".to_string(), "-F".to_string(), "-E".to_string(), "-p".to_string(), port.clone()];
    if key_only {
        args.push("-s".to_string());
    }

    match Command::new("/usr/sbin/dropbear").args(&args).spawn() {
        Ok(child) => {
            println!("[wos-init] started Dropbear SSH daemon on port {port} (pid={})", child.id());
            Some(child)
        }
        Err(e) => {
            eprintln!("[wos-init] failed to start Dropbear SSH daemon: {e}");
            None
        }
    }
}

fn main() -> ExitCode {
    let args: Vec<String> = env::args().skip(1).collect();
    let state_dir = env::var("WOS_STATE_DIR").unwrap_or_else(|_| "/run/wos".to_string());
    let state_path = Path::new(&state_dir);

    println!(
        "[wos-init] booting wOS v{} (PID={}, arch={})",
        env!("CARGO_PKG_VERSION"),
        std::process::id(),
        env::consts::ARCH
    );

    // Phase 1 boot step: discover all host/kernel drivers and persist snapshot
    write_hardware_snapshot(state_path);

    // If invoked with an explicit command other than `serve`, execute it directly
    if !args.is_empty() && args[0] != "serve" {
        let status = Command::new(&args[0]).args(&args[1..]).status();
        return match status {
            Ok(s) if s.success() => ExitCode::SUCCESS,
            Ok(s) => ExitCode::from(s.code().unwrap_or(1) as u8),
            Err(e) => {
                eprintln!("[wos-init] exec failed for '{}': {e}", args[0]);
                ExitCode::from(127)
            }
        };
    }

    // Supervisor loop: keep Rust wos-desktop (unless headless), Python 3.15.3 orchestrator & Dropbear SSH alive
    let headless = env::var("WOS_HEADLESS")
        .map(|v| v == "1" || v.eq_ignore_ascii_case("true"))
        .unwrap_or(false)
        || !Path::new("/usr/local/bin/wos-desktop").exists();

    let has_python = Path::new("/usr/local/bin/python3").exists() || Path::new("/usr/bin/python3").exists();
    let mut desktop_child = if headless {
        println!("[wos-init] headless Server mode active (wos-desktop disabled)");
        None
    } else {
        spawn_desktop_daemon()
    };
    let mut child = if has_python {
        spawn_python_daemon()
    } else {
        println!("[wos-init] pure-Rust Nano mode active (no Python runtime)");
        None
    };
    let mut ssh_child = configure_and_spawn_ssh();
    let mut tick: u64 = 0;

    loop {
        thread::sleep(Duration::from_secs(2));
        tick += 1;

        if !headless {
            if let Some(ref mut d) = desktop_child {
                if let Ok(Some(status)) = d.try_wait() {
                    eprintln!("[wos-init] wos-desktop exited ({status}), restarting...");
                    desktop_child = spawn_desktop_daemon();
                }
            } else if tick % 5 == 0 {
                desktop_child = spawn_desktop_daemon();
            }
        }

        if has_python {
            if let Some(ref mut c) = child {
                match c.try_wait() {
                    Ok(Some(status)) => {
                        eprintln!("[wos-init] wos_runtime exited ({status}), restarting in 2s...");
                        thread::sleep(Duration::from_secs(2));
                        child = spawn_python_daemon();
                    }
                    Ok(None) => {}
                    Err(e) => eprintln!("[wos-init] error checking child: {e}"),
                }
            } else if tick % 5 == 0 {
                child = spawn_python_daemon();
            }
        }

        if let Some(ref mut s) = ssh_child {
            if let Ok(Some(status)) = s.try_wait() {
                eprintln!("[wos-init] dropbear exited ({status}), restarting...");
                ssh_child = configure_and_spawn_ssh();
            }
        } else if tick % 5 == 0 {
            ssh_child = configure_and_spawn_ssh();
        }

        // Refresh hardware/driver snapshot every 30s to catch hotplugged ESP32/USB devices
        if tick % 15 == 0 {
            write_hardware_snapshot(state_path);
        }
    }
}

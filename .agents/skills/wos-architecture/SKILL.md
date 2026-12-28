---
name: wos-architecture
description: Arquitectura global FROM scratch de wOS (ediciones Desktop, Python 3.15 y Lite musl), workspace Rust, runtime Python 3.15.3 y módulos internos.
---

# Skill: wOS Global Architecture

Define la estructura completa de **wOS 0.1.0** (`FROM scratch`) y la separación de responsabilidades entre sus capas.

## 1. Capas del Sistema
- **Kernel & Baremetal (`baremetal/`):** configuración de kernel Linux (`kernel.config`), `initramfs_init.sh`, `grub.cfg`, `wayland_session.sh`, `build_iso.sh` y `test_qemu.sh`.
- **Núcleo Rust (`crates/`):**
  - `wos-init` (PID 1, Dropbear SSH, `/run/wos/hardware.json`, supervisión de `wos-desktop` y `wos_runtime.orchestrator`).
  - `wos-hw` (telemetría nativa vía 8 submódulos: `audio.rs`, `block.rs`, `gpu.rs`, `net.rs`, `pci.rs`, `serial.rs`, `sysfs.rs`, `usb.rs`).
  - `wos-cli` (`wos`, `wos fetch`), `wos-tui` (`ratatui = "=0.26.3"` + `crossterm = "=0.27.0"`), `wos-pkg` (gestor SHA-256), `wos-browser` (cliente HTTP/HTTPS + `apply_brave_shields`), `wos-desktop` (servidor `:8899`), `wos-sys` (`PyO3` / `maturin`).
- **Runtime Python (`python/wos_runtime/`):** Python `3.15.3` compilado desde fuente oficial para **wOS Python 3.15** y **wOS Desktop** (excluido en **wOS Lite**):
  - `__init__.py`, `orchestrator.py` (`--daemon`, `get_system_status`), `profiles.py` (`load_profiles`, `validate_profile_hardware`), `mcp_server.py` (`wos-mcp` JSON-RPC 2.0 `stdio`), `desktop.py`.

## 2. Reglas de Diseño
- Todo binario en **wOS Lite** (`docker/Dockerfile.lite`, `docker-compose.lite.yml`) debe compilarse para `x86_64-unknown-linux-musl` con `0% glibc` y `0% Python`.
- `wos-desktop` embebe `python/wos_runtime/static/index.html` y todos los assets estáticos en tiempo de compilación; cualquier cambio visual requiere recompilar `wos-desktop`.

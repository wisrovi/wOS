---
name: wos-architecture
description: Arquitectura global FROM scratch de wOS (ediciones Desktop, Python 3.15 y Lite musl), workspace Rust y runtime Python 3.15.3.
---

# Skill: wOS Global Architecture

Define la estructura completa de **wOS 0.1.0** (`FROM scratch`) y la separación de responsabilidades entre sus capas.

## 1. Capas del Sistema
- **Kernel & Baremetal (`baremetal/`):** configuración de kernel Linux, `initramfs_init.sh`, `grub.cfg`, `build_iso.sh` y `test_qemu.sh`.
- **Núcleo Rust (`crates/`):**
  - `wos-init` (PID 1), `wos-hw` (telemetría nativa), `wos-cli` (`wos`, `wos fetch`), `wos-tui` (`ratatui`), `wos-pkg` (paquetes), `wos-browser` (navegador), `wos-desktop` (servidor `:8899`), `wos-sys` (`PyO3`).
- **Runtime Python (`python/wos_runtime`):** Python `3.15.3` compilado desde fuente oficial para `wos-python` y `wos` Desktop (excluido en `wos-lite`).

## 2. Reglas de Diseño
- Todo binario en `wos-lite` debe compilarse para `x86_64-unknown-linux-musl`.
- `wos-desktop` embebe `python/wos_runtime/static/index.html` en tiempo de compilación; cualquier cambio visual requiere recompilar `wos-desktop`.

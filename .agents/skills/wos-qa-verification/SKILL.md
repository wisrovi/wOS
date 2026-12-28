---
name: wos-qa-verification
description: Procedimiento obligatorio de QA y cero regresiones en las 3 ediciones: cargo test, verify_wos.sh, suite pytest en tests/, Chrome DevTools MCP y tamaño ISO.
---

# Skill: wOS QA & Verification Gate

Ningún cambio en **wOS** se da por terminado sin pasar la matriz completa de verificación.

## 1. Pruebas Obligatorias
- **Rust (`musl` y `glibc`):** `cargo test` en todos los crates afectados (`wos-hw`, `wos-desktop`, `wos-browser`, `wos-pkg`, `wos-cli`, `wos-init`, `wos-tui`, `wos-sys`).
- **Ediciones Docker:**
  - `docker compose -f docker-compose.lite.yml up -d --build` + verificación SSH `:2224` (`wos fetch`, Zsh, herramientas `musl`, `0` archivos `libc.so*`).
  - `docker compose -f docker-compose.python.yml up -d --build` + `/opt/wos/scripts/verify_wos.sh` (`13` passed, `2` desktop skipped).
  - `docker compose up -d --build` + `/opt/wos/scripts/verify_wos.sh` (`15` passed).
- **Suite `pytest` (`tests/`):**
  - `tests/test_desktop_gui.py`: valida HTML, APIs de `:8899` y enforcement obligatorio del token CSRF `X-WOS-Token`.
  - `tests/test_security_and_functional.py`: rechazo de perfiles maliciosos, manejo seguro de métodos/tools desconocidos en MCP, cero secretos hardcoded, `wos hw scan --json`, roundtrip `stdio` de `wos-mcp`, perfiles TOML, snapshot `/run/wos/hardware.json` y Zsh `jonathan`.
  - `tests/test_wos_runtime.py`: Python `3.15.3`, `wos_sys.scan_hardware()`, `load_profiles()`, `get_system_status()` y protocolo MCP.
- **Escritorio (`:8899`):** inspección en **Chrome DevTools MCP** (`list_console_messages` -> `0` errores).
- **Peso exacto:** medir con `docker images` y `docker export "$CID" | gzip -9 | wc -c`.

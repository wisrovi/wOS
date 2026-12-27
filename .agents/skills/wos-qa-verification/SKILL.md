---
name: wos-qa-verification
description: Procedimiento obligatorio de QA y cero regresiones en las 3 ediciones: cargo test, verify_wos.sh, pytest, Chrome DevTools MCP y tamaño ISO.
---

# Skill: wOS QA & Verification Gate

Ningún cambio en **wOS** se da por terminado sin pasar la matriz completa de verificación.

## 1. Pruebas Obligatorias
- **Rust (`musl` y `glibc`):** `cargo test` en todos los crates afectados.
- **Ediciones Docker:**
  - `docker compose -f docker-compose.lite.yml up -d --build` + verificación SSH `:2224` (`wos fetch`, Zsh, herramientas `musl`, `0` archivos `libc.so*`).
  - `docker compose -f docker-compose.server.yml up -d --build` + `/opt/wos/scripts/verify_wos.sh`.
  - `docker compose up -d --build` + `/opt/wos/scripts/verify_wos.sh`.
- **Escritorio (`:8899`):** inspección en **Chrome DevTools MCP** (`list_console_messages` -> `0` errores).
- **Peso exacto:** medir con `docker images` y `docker export | gzip -9 | wc -c`.

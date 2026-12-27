---
name: wos-browser-engine
description: Motor de navegador web propio en Rust (crates/wos-browser) para peticiones HTTP/TLS y renderizado en wOS Desktop y wOS TUI.
---

# Skill: wOS Browser Engine (`crates/wos-browser`)

`crates/wos-browser` provee el cliente HTTP/HTML nativo en Rust utilizado por el navegador integrado y por la pestaña `Navegador` de `wos-tui`.

## 1. Capacidades
- Resolución y descarga HTTPS con certificados CA (`/etc/ssl/certs/ca-certificates.crt`).
- Extracción y previsualización de contenido web para modo consola (`wos-tui`) y proxy/renderizado hacia la interfaz de escritorio.
- Compilación compatible con `x86_64-unknown-linux-musl` (`wos-lite`) y `glibc`.

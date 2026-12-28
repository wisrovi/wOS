---
name: wos-browser-engine
description: Motor de navegador web propio en Rust (crates/wos-browser) con validación de esquema, Brave Shields y renderizado en wOS Desktop y wOS TUI.
---

# Skill: wOS Browser Engine (`crates/wos-browser`)

`crates/wos-browser` provee el cliente HTTP/HTML nativo en Rust utilizado por `wOS Browser` en el escritorio (`:8899`), por el binario CLI `wos-browser` y por la pestaña `Navegador` de `wos-tui`.

## 1. API Pública (`crates/wos-browser/src/lib.rs`)
- `validate_url(raw: &str)`: validación estricta de esquema (`http://` y `https://` únicamente).
- `upgrade_https(url: &str)`: promoción automática a HTTPS cuando aplica.
- `apply_brave_shields(html: &str, base_url: &str)`: saneamiento HTML/scripts y reporte (`ShieldsReport`) usado por `wos-desktop` (`/api/browse/raw`) antes de renderizar en iframe.
- `parse_html(url: &str, html: &str)` y `fetch_page(raw_url: &str)`: descarga HTTPS con certificados CA (`/etc/ssl/certs/ca-certificates.crt`) y extracción estructurada (`WebPage`).

## 2. Compatibilidad
- Compilación compatible con `x86_64-unknown-linux-musl` (**wOS Lite**) y `glibc` (**wOS Python 3.15** / **Desktop**).

---
name: wos-desktop-server
description: Servidor HTTP/WebSocket de escritorio embebido en Rust (crates/wos-desktop en :8899) con PTY real, APIs del sistema, CSRF X-WOS-Token y confinamiento de rutas.
---

# Skill: wOS Desktop Server (`crates/wos-desktop`)

`crates/wos-desktop` sirve la interfaz gráfica de escritorio en `http://localhost:8899/` y expone los endpoints del sistema mediante un servidor HTTP/1.1 + WebSocket multihilo en Rust.

## 1. Módulos Rust Internos (`crates/wos-desktop/src/`)
- `main.rs`: router HTTP/1.1, generación de token CSRF por arranque (`WOS_SESSION_TOKEN` / `X-WOS-Token`) y cabecera `X-Content-Type-Options: nosniff`.
- `pty.rs`: terminal PTY real sobre WebSocket en `GET /ws/terminal` (`handle_terminal_ws`), conectado a `xterm.min.js` + `addon-fit.min.js`.
- `files.rs`: operaciones de archivos confinadas (`resolve_safe_path`, `copy_path`, `list_directory`) estrictamente a `/opt/wos`, `/etc/wos` y `/run/wos`.
- `calc.rs`: evaluador de expresiones (`eval_expr`) y conversión de bases (`format_bases`).
- `net.rs`: estado rápido de red (`get_quick_status`), validación de SSID (`is_valid_ssid`) y conexión Wi-Fi (`connect_wifi`).

## 2. Endpoints API y WebSocket
- **WebSocket:** `GET /ws/terminal`
- **GET:** `/api/hardware`, `/api/status`, `/api/profiles`, `/api/files`, `/api/file`, `/api/file/raw`, `/api/notes`, `/api/packages`, `/api/net/status`, `/api/search`, `/api/browse/raw`
- **POST (requieren `X-WOS-Token`):** `/api/calc`, `/api/net/wifi/connect`, `/api/browse`, `/api/packages/install`, `/api/packages/remove`, `/api/notes`, `/api/terminal`, `/api/file/save`, `/api/file/mkdir`, `/api/file/delete`, `/api/file/copy`, `/api/file/move`, `/api/run`

## 3. Regla de Embebido Estático
- Se embeben en tiempo de compilación (`include_str!` / `include_bytes!`): `index.html`, `logo.svg`, `wallpaper.png`, `splash.gif`, `vendor/xterm.min.js`, `vendor/xterm.min.css`, `vendor/addon-fit.min.js` y los 10 iconos `/static/icons/*.svg` (`hardware`, `launcher`, `terminal`, `files`, `browser`, `packages`, `calc`, `notes`, `office`, `refresh`).
- **Cualquier edición en `python/wos_runtime/static/` requiere reconstruir `wos-desktop`** (`docker compose up -d --build`) para reflejarse en `:8899`.

## 4. Exclusión por Edición
- Presente únicamente en **wOS Desktop** (`docker/Dockerfile`). Excluido de **wOS Python 3.15** y **wOS Lite**.

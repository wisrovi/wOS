---
name: wos-desktop-server
description: Servidor HTTP/API de escritorio embebido en Rust (crates/wos-desktop en :8899) que sirve el entorno web de wOS.
---

# Skill: wOS Desktop Server (`crates/wos-desktop`)

`crates/wos-desktop` sirve la interfaz gráfica de escritorio en `http://localhost:8899/` y expone los endpoints del sistema.

## 1. Regla de Embebido Estático
- `python/wos_runtime/static/index.html` se embebe en el binario en tiempo de compilación (`include_str!`/`include_bytes!`).
- **Cualquier edición a `index.html` requiere reconstruir `wos-desktop`** (`docker compose up -d --build`) para reflejarse en `:8899`.

## 2. Exclusión por Edición
- Presente únicamente en **wOS Desktop** (`docker/Dockerfile`).
- Excluido de **wOS Python 3.15** y **wOS Lite**.

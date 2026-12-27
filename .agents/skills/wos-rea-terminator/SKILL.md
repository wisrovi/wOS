---
name: wos-rea-terminator
description: Estándar REA para el emulador de terminal de wOS Desktop inspirado en GNOME Terminator (paneles divididos y atajos).
---

# Skill: wOS REA — GNOME Terminator

Define los requisitos del emulador de terminal (`win-term`) en `python/wos_runtime/static/index.html`.

## 1. Requisitos Obligatorios (REA GNOME Terminator)
- **Paneles divididos (Tiling):** soporte para dividir horizontal y verticalmente dentro de la misma ventana de terminal.
- **Atajos de teclado reales:**
  - `Ctrl+Shift+E`: dividir verticalmente.
  - `Ctrl+Shift+O`: dividir horizontalmente.
  - `Ctrl+Shift+X`: maximizar/restaurar panel activo.
- **Ejecución real:** conectado al backend de comandos/PTY de `wos-desktop` con soporte de `wos fetch`, `wos-hw` y herramientas CLI.

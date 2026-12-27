---
name: wos-cli-fetch
description: Estándar de wos CLI (crates/wos-cli), comando wos fetch estilo Ubuntu MOTD + fastfetch y script wos-welcome.sh.
---

# Skill: wOS CLI & `wos fetch` MOTD

`crates/wos-cli` genera el binario `/usr/local/bin/wos`, punto de entrada estándar de administración en consola.

## 1. `wos fetch` (`cmd_fetch`)
- Muestra un banner ANSI en 2 columnas:
  - Columna izquierda: logo ASCII de **wOS** + marca `Binary Universe OS` / `wisrovi.dev`.
  - Columna derecha: `OS`, `Kernel`, `Uptime`, `Runtime`, `CPU`, `GPU`, `Memory`, `Drivers` activos, `ESP32`, `ALSA`, `NICs UP`, `Shell` y puerto `SSH`.
- Lee dinámicamente `/etc/os-release`, `/proc/uptime` y `wos-hw`.

## 2. Bienvenida Automática (`scripts/wos-welcome.sh`)
- Invocado en shells interactivos desde `/root/.zshrc` (`[ -t 1 ] && sh /opt/wos/scripts/wos-welcome.sh`) y vía alias `help`.
- Presenta `wos fetch` y accesos rápidos (`wos-tui`, `zellij`, `edit`, `btm`, `gitui`, `wos pkg`).

---
name: wos-shell-wagents
description: Experiencia de terminal híbrida inspirada en wAgents: Zsh jonathan, plugins, wos-welcome.sh y utilidades Rust TUI/CLI.
---

# Skill: wOS Shell & `wAgents` TUI/CLI Suite

Estandariza el entorno de consola en `wos-lite`, `wos-python` y `wos` Desktop.

## 1. Stack de Shell
- **Zsh** con Oh My Zsh podado: tema `jonathan`, `zsh-autosuggestions` y `zsh-syntax-highlighting`.
- **Bienvenida:** `scripts/wos-welcome.sh` ejecutando `wos fetch` al abrir sesión interactiva.
- **Aliases estándar:** `ll="ls -lah"`, `cat="bat --paging=never"`, `help="sh /opt/wos/scripts/wos-welcome.sh"`, `eval "$(zoxide init zsh)"`.

## 2. Herramientas TUI/CLI Incluidas
- `zellij` (multiplexor de terminal), `bat`, `rg` (ripgrep), `fd`, `zoxide`, `btm` (bottom), `dust`, `gitui`, `xh`.
- Editor en terminal: `microsoft/edit` en `wos-python`/`wos` (`glibc`), y `nano` estático (`musl`) con symlink `/usr/local/bin/edit` en `wos-lite`.

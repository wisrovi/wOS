---
name: wos-tui-ratatui
description: Estándar de la TUI nativa de wOS en crates/wos-tui (ratatui 0.26.3 + crossterm 0.27.0) con 4 pestañas interactivas.
---

# Skill: wOS TUI (`crates/wos-tui`)

Interfaz de terminal interactiva multiplataforma para `wos-lite`, `wos-server` y `wos` Desktop.

## 1. Restricción Crítica de Versiones
- En `crates/wos-tui/Cargo.toml`, mantener fijadas:
  - `ratatui = "=0.26.3"`
  - `crossterm = "=0.27.0"`
- **Motivo:** `rust:1.85-bookworm` no soporta crates más recientes (`darling 0.24.1` requiere `rustc 1.88+`).

## 2. Estructura de 4 Pestañas
1. **Hardware:** métricas en vivo desde `wos-hw`.
2. **App Center:** catálogo y estado de paquetes de `wos-pkg`.
3. **Proyectos Wisrovi:** perfiles cargados desde `/opt/wos/profiles/*.toml`.
4. **Navegador:** acceso rápido HTTP/texto mediante `wos-browser`.

## 3. Verificación Rápida
```bash
wos-tui --version
```

---
name: wos-rea-brave-browser
description: Estándar REA para el navegador web de wOS Desktop inspirado en Brave (pestañas, barra de URL y navegación a wisrovi.dev).
---

# Skill: wOS REA — Brave Browser

Define los requisitos del navegador integrado (`win-browser`) en `python/wos_runtime/static/index.html`.

## 1. Requisitos Obligatorios (REA Brave)
- **Gestión de pestañas:** abrir, cerrar y alternar múltiples pestañas activas.
- **Barra de navegación:** atrás, adelante, recargar, indicador de protocolo y campo de URL editable.
- **Renderizado completo:** carga real de sitios externos (prueba canónica: `https://wisrovi.dev`) a través del motor `wos-browser` / proxy de `wos-desktop`.

---
name: wos-rea-dolphin-files
description: Estándar REA para el explorador de archivos de wOS Desktop inspirado en KDE Dolphin (Split View, Drag & Drop y operaciones de archivo).
---

# Skill: wOS REA — Dolphin File Explorer

Define los requisitos visuales y funcionales del gestor de archivos (`win-files`) en `python/wos_runtime/static/index.html`.

## 1. Requisitos Obligatorios (REA KDE Dolphin)
- **Split View:** doble panel lateral/horizontal independiente (`renderPane`) con barra de ruta interactiva.
- **Drag & Drop:** cada tarjeta de archivo/carpeta debe asignar `card.setAttribute("draggable", "true")` con eventos `dragstart`, `dragover` y `drop` entre paneles.
- **Operaciones completas:** copiar, pegar, renombrar, eliminar, crear carpeta y vista de propiedades/inspector.
- **Cero datos falsos:** lee y muta el filesystem real del contenedor vía API de `wos-desktop`.

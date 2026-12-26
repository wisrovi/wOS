# `static/` — Activos Visuales Nativos de wOS

Contiene la identidad visual oficial embebida en tiempo de compilación por [`wos-desktop`](../../../crates/wos-desktop/README.md):

- [`index.html`](index.html): Escritorio glassmorphic con ventanas arrastrables, menú contextual de clic derecho y apps integradas.
- [`logo.svg`](logo.svg): Logotipo vectorial oficial de `wOS` (usado como favicon, barra superior y ventana Acerca de).
- [`wallpaper.png`](wallpaper.png): Fondo de escritorio Universo Binario (`1920×1080`) con el icono oficial de `wOS`.
- [`icons/`](icons/README.md): Pack de 9 iconos vectoriales originales propios de cada aplicación.

```mermaid
flowchart LR
    ASSETS["static/ (HTML + SVG + PNG)"] -->|"include_bytes!"| RUST["wos-desktop (Rust)"] --> UI["http://localhost:8899"]

    style ASSETS fill:#1e293b,color:#fff,stroke:#a855f7,stroke-width:2px
    style RUST fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style UI fill:#1e293b,color:#fff,stroke:#38bdf8,stroke-width:2px
```

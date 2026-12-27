# `docs/` — Sitio Web Oficial de wOS (GitHub Pages)

Portal estático de marketing y documentación rápida para **wOS (`0.1.0`)**, desplegado automáticamente mediante [`.github/workflows/docs.yml`](../.github/workflows/docs.yml).

- [`index.html`](index.html): Landing page bilingüe (`EN` / `ES`) con selector de tema (`Dark` / `Light`), comparativa de las 3 ediciones (`Lite`, `Server Pro`, `Desktop`), comandos de inicio rápido, 8 crates en Rust, 10 apps REA, terminal transparente, galería anotada y vitrina de vídeos.
- [`assets/`](assets/README.md): Logotipo SVG oficial y capturas anotadas servidas localmente por GitHub Pages.

```mermaid
flowchart LR
    PUSH["Push to main"] --> GHA["GitHub Actions (docs.yml)"]
    GHA --> ART["upload-pages-artifact (docs/)"]
    ART --> PAGES["GitHub Pages (wisrovi.github.io/wOS)"]

    style PUSH fill:#1e293b,color:#fff,stroke:#38bdf8,stroke-width:2px
    style GHA fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style ART fill:#1e293b,color:#fff,stroke:#a855f7,stroke-width:2px
    style PAGES fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
```

# `docs/assets/` — Activos Estáticos para GitHub Pages

Contiene los recursos visuales servidos directamente por GitHub Pages para [`../index.html`](../index.html):

- `logo.svg` — Logotipo oficial del Universo Binario de **wOS** (copiado desde [`python/wos_runtime/static/logo.svg`](../../python/wos_runtime/static/logo.svg)).
- `01_desktop_annotated.png` — Escritorio **wOS Desktop** anotado.
- `02_browser_annotated.png` — **wOS Browser** en Rust navegando a `https://wisrovi.dev`.
- `03_pkg_store_annotated.png` — **wOS Store (`wos-pkg`)** con `wpokemon-kids`.
- `04_terminal_and_hw_annotated.png` — Descubrimiento de hardware real y terminal `zsh` (`jonathan`).

```mermaid
flowchart LR
    SRC["media/annotated/*.png + logo.svg"] -->|"Copia estática"| ASSETS["docs/assets/"] --> HTML["docs/index.html"]

    style SRC fill:#1e293b,color:#fff,stroke:#38bdf8,stroke-width:2px
    style ASSETS fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style HTML fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
```

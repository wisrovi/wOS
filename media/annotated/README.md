# `media/annotated/` — Annotated Visual Tour Screenshots

Edited screenshots with numbered callout badges highlighting **wOS** components for the main [`README.md`](../../README.md):

- [`01_desktop_annotated.png`](01_desktop_annotated.png) — Binary Universe Desktop, custom SVG Dock, and top telemetry bar.
- [`02_browser_annotated.png`](02_browser_annotated.png) — Pure-Rust `wOS Browser` rendering `https://wisrovi.dev`.
- [`03_pkg_store_annotated.png`](03_pkg_store_annotated.png) — Pure-Rust `wOS Store (wos-pkg)` with `wpokemon-kids` available on demand.
- [`04_terminal_and_hw_annotated.png`](04_terminal_and_hw_annotated.png) — Live hardware/driver discovery and `zsh` (`jonathan`) terminal.

```mermaid
flowchart LR
    RAW["Real wOS Screenshots"] -->|"scripts/generate_annotated_screenshots.py"| ANN["4 Annotated Callout PNGs"] --> README["Root README.md"]

    style RAW fill:#1e293b,color:#fff,stroke:#38bdf8,stroke-width:2px
    style ANN fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style README fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
```

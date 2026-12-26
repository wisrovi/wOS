# `wos-desktop` — Servidor Gráfico y Apps Nativas en Rust

Implementa desde cero en **Rust** (`std::net::TcpListener`, `wos-hw`, `serde_json`) todo el entorno de escritorio de **wOS**:

- **Activos embebidos:** `index.html`, `logo.svg`, `/favicon.ico` y `wallpaper.png`.
- **Apps nativas en Rust:** `wOS Navigator` (`/api/files`, `/api/file`, `/api/file/save`, `/api/file/mkdir`), `Terminal zsh` (`/api/terminal`), `Calculadora` (`/api/calc`), `Bloc de Notas` (`/api/notes`), `Hardware` (`/api/hardware`) y `Lanzador` (`/api/profiles`, `/api/run`).
- **Seguridad:** Token CSRF por arranque (`X-WOS-Token`) y confinamiento estricto de rutas.

```mermaid
flowchart LR
    UI["Browser (:8899)"] -->|"HTTP + X-WOS-Token"| RUST["wos-desktop (Rust)"]
    RUST --> HW["wos-hw (Drivers)"]
    RUST --> FS["wOS Navigator (std::fs)"]
    RUST --> CALC["Calculadora (Parser Rust)"]
    RUST --> ZSH["Terminal (zsh)"]

    style UI fill:#1e293b,color:#fff,stroke:#38bdf8,stroke-width:2px
    style RUST fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style HW fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
    style FS fill:#1e293b,color:#fff,stroke:#a855f7,stroke-width:2px
    style CALC fill:#1e293b,color:#fff,stroke:#eab308,stroke-width:2px
    style ZSH fill:#1e293b,color:#fff,stroke:#94a3b8,stroke-width:2px
```

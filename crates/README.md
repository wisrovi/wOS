# `crates/` — Workspace Rust de wOS

Contiene los siete crates que forman el núcleo y las aplicaciones nativas de **wOS**:

- [`wos-hw`](wos-hw/README.md): Motor de descubrimiento de hardware y drivers del kernel Linux (`/sys`, `/proc`, `/dev`, `nvidia-smi`).
- [`wos-sys`](wos-sys/README.md): Extensión nativa PyO3 para **Python 3.15.3**.
- [`wos-init`](wos-init/README.md): Supervisor PID 1 del sistema operativo.
- [`wos-cli`](wos-cli/README.md): Herramienta de línea de comandos `wos`.
- [`wos-desktop`](wos-desktop/README.md): Servidor gráfico HTTP/REST nativo en Rust (`:8899`), Calculadora, Notas, Navigator y Lanzador.
- [`wos-browser`](wos-browser/README.md): Navegador web nativo en Rust (CLI + `/api/browse`).
- [`wos-pkg`](wos-pkg/README.md): Gestor de paquetes nativo en Rust (`wos-pkg install wpokemon-kids`).

```mermaid
flowchart LR
    HW["wos-hw"] --> SYS["wos-sys (PyO3)"]
    HW --> INIT["wos-init (PID 1)"]
    HW --> CLI["wos-cli (wos)"]
    HW --> DESK["wos-desktop (:8899)"]
    BR["wos-browser"] --> DESK
    PKG["wos-pkg"] --> DESK

    style HW fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style SYS fill:#1e293b,color:#fff,stroke:#a855f7,stroke-width:2px
    style INIT fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
    style CLI fill:#1e293b,color:#fff,stroke:#3b82f6,stroke-width:2px
    style DESK fill:#1e293b,color:#fff,stroke:#eab308,stroke-width:2px
    style BR fill:#1e293b,color:#fff,stroke:#38bdf8,stroke-width:2px
    style PKG fill:#1e293b,color:#fff,stroke:#ec4899,stroke-width:2px
```

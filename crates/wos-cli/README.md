# `wos-cli` — Interfaz de Comandos `wos`

Binario unificado para operar el sistema operativo desde terminal:

- `wos hw scan [--json]` — Lista hardware y drivers de kernel activos.
- `wos hw check` — Resume disponibilidad para MLOps/GPU, Audio DSP, IoT/Serie y Red.
- `wos status` / `wos projects` / `wos run <profile>` / `wos mcp`.

```mermaid
flowchart LR
    CLI["wos CLI"] -->|"hw scan / check"| HW["wos-hw (Rust)"]
    CLI -->|"status / run / mcp"| PY["wos_runtime (Python 3.15.3)"]

    style CLI fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style HW fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
    style PY fill:#1e293b,color:#fff,stroke:#3b82f6,stroke-width:2px
```

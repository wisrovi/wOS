# `tests/` — Suite de Pruebas Automatizadas

Valida con `pytest` sobre **Python 3.15.3** que la extensión nativa Rust (`wos_sys`), el descubrimiento de hardware/drivers, los perfiles `*.toml` y el servidor `wos-mcp` funcionen correctamente.

```mermaid
flowchart LR
    PYTEST["pytest /opt/wos/tests"] --> T1["Python 3.15.x check"]
    PYTEST --> T2["Rust wos_sys.scan_hardware()"]
    PYTEST --> T3["Profiles & wos-mcp JSON-RPC"]

    style PYTEST fill:#1e293b,color:#fff,stroke:#3b82f6,stroke-width:2px
    style T1 fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
    style T2 fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style T3 fill:#1e293b,color:#fff,stroke:#a855f7,stroke-width:2px
```

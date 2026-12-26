# `wos_runtime` — Orquestador, Validador de Perfiles y `wos-mcp`

- `profiles.py`: Parseo de manifiestos `*.toml` con `tomllib` (Python 3.15.3 stdlib) y validación de capacidades de hardware/drivers.
- `orchestrator.py`: Estado del sistema (`--status`), listado (`--list`), ejecución controlada por hardware gate (`--run <profile>`) y modo daemon (`--daemon`).
- `mcp_server.py`: Servidor JSON-RPC 2.0 stdio (`wos-mcp`) con herramientas `wos_system_status`, `wos_scan_hardware` y `wos_check_project`.

```mermaid
flowchart TD
    ORCH["orchestrator.py"] --> GATE["validate_profile_hardware()"]
    GATE -->|"OK"| EXEC["Ejecuta Probe / Proyecto"]
    GATE -->|"Falta Driver"| FAIL["Aborta con Exit Code 3"]

    style ORCH fill:#1e293b,color:#fff,stroke:#3b82f6,stroke-width:2px
    style GATE fill:#1e293b,color:#fff,stroke:#a855f7,stroke-width:2px
    style EXEC fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
    style FAIL fill:#1e293b,color:#fff,stroke:#ef4444,stroke-width:2px
```

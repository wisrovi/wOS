# `scripts/` — Scripts de Verificación

Contiene [`verify_wos.sh`](verify_wos.sh) para ejecutar la batería completa de comprobaciones dentro del contenedor `wOS` (Python 3.15.3, `wos hw check`, `wos hw scan`, `wos status`, `wos projects` y `pytest`).

```mermaid
flowchart LR
    SH["verify_wos.sh"] --> CLI["wos hw check & scan"] --> PY["pytest /opt/wos/tests"]

    style SH fill:#1e293b,color:#fff,stroke:#94a3b8,stroke-width:2px
    style CLI fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style PY fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
```

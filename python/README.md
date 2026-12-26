# `python/` — Capa de Orquestación en Python 3.15.3

Paquete instalable `wos-runtime` para **Python 3.15.3** que consume la extensión nativa en Rust [`wos_sys`](../crates/wos-sys/README.md) para validar drivers antes de lanzar cargas de trabajo del ecosistema Wisrovi.

```mermaid
flowchart LR
    SYS["wos_sys (Rust PyO3)"] --> RT["wos_runtime (Python 3.15.3)"]
    RT --> PROF["Perfiles *.toml"]
    RT --> MCP["wos-mcp (JSON-RPC)"]

    style SYS fill:#1e293b,color:#fff,stroke:#a855f7,stroke-width:2px
    style RT fill:#1e293b,color:#fff,stroke:#3b82f6,stroke-width:2px
    style PROF fill:#1e293b,color:#fff,stroke:#eab308,stroke-width:2px
    style MCP fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
```

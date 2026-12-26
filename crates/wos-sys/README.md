# `wos-sys` — Puente Nativo PyO3 (Rust → Python 3.15.3)

Compila la librería compartida `wos_sys` mediante `maturin` para que Python 3.15.3 consulte directamente el inventario de hardware y drivers de `wos-hw` sin subprocesos externos.

```mermaid
flowchart LR
    RUST["wos-hw (Rust)"] --> PYO3["wos-sys (PyO3 cdylib)"] --> PY["Python 3.15.3 (import wos_sys)"]

    style RUST fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style PYO3 fill:#1e293b,color:#fff,stroke:#a855f7,stroke-width:2px
    style PY fill:#1e293b,color:#fff,stroke:#3b82f6,stroke-width:2px
```

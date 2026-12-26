# `wos-init` — Supervisor PID 1 en Rust

Actúa como proceso inicial (`ENTRYPOINT` en Docker y PID 1 en bare-metal): realiza el escaneo inicial de hardware, guarda `/run/wos/hardware.json`, lanza el daemon `wos_runtime` en Python 3.15.3 y lo supervisa ante caídas o cambios *hotplug*.

```mermaid
flowchart LR
    BOOT["Arranque wos-init"] --> SNAP["Snapshot /run/wos/hardware.json"]
    SNAP --> SUP["Supervisión Python 3.15.3 Daemon"]
    SUP -->|"Cada 30s"| SNAP

    style BOOT fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style SNAP fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
    style SUP fill:#1e293b,color:#fff,stroke:#3b82f6,stroke-width:2px
```

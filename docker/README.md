# `docker/` — Imagen Multi-Stage de wOS

Compila el workspace completo en **Rust** (`wos-init`, `wos-cli`, wheel `wos-sys` con Maturin/PyO3) sobre el ABI de **Python 3.15.3** y empaqueta la imagen runtime final con utilidades de introspección de hardware (`udev`, `pciutils`, `usbutils`, `alsa-utils`, `iproute2`).

```mermaid
flowchart LR
    S1["Stage 1: rust:1.85-bookworm<br/>+ python:3.15-slim headers"] -->|"cargo build + maturin"| ART["Binarios Rust + Wheel wos_sys"]
    ART --> S2["Stage 2: python:3.15-slim-bookworm<br/>+ udev / pciutils / alsa-utils"]
    S2 --> RUN["ENTRYPOINT wos-init (PID 1)"]

    style S1 fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style ART fill:#1e293b,color:#fff,stroke:#a855f7,stroke-width:2px
    style S2 fill:#1e293b,color:#fff,stroke:#3b82f6,stroke-width:2px
    style RUN fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
```

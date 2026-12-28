# `docker/` — Imágenes Multi-Stage `FROM scratch` de wOS

Compila desde código fuente en **tres ediciones independientes** (`FROM scratch`):

- **`Dockerfile`** (`docker-compose.yml` -> `wisrovi/wos:v0.1.0-desktop`, **1.09 GB**): Edición **Desktop** completa con `wos-desktop` (`:8899`), `wos-browser`, `wos-pkg`, Python 3.15.3, Zsh (`jonathan`), `git`, `curl`, `nano` y SSH (`:2222`).
- **`Dockerfile.server`** (`docker-compose.server.yml` -> `wisrovi/wos:v0.1.0-server-python3.15`, **386 MB / 106.05 MB gz**): Edición **Server Headless** (`WOS_HEADLESS=1`) con Python 3.15.3 (`python315.zip`), Zsh (`jonathan`), herramientas Rust/Go y SSH (`:2223`), sin `wos-desktop` ni `wos-browser`.
- **`Dockerfile.lite`** (`docker-compose.lite.yml` -> `wisrovi/wos:v0.1.0-lite`, **5.15 MB / 1.64 MB gz**): Edición **Lite-Server** 100% estática con `musl` (sin `glibc`, sin `.so`, sin Python): Rust (`wos-init` PID 1, `wos`, `wos-pkg` con `opt-level=z` + `lto=fat`) + BusyBox 1.37.0 (`musl`) + `dropbearmulti` SSH (`:2224`, solo clave pública).

```mermaid
flowchart LR
    S1["Upstream Sources<br/>BusyBox + Dropbear + Rust"] -->|"Full GUI"| D["Dockerfile -> wOS Desktop<br/>1.09 GB | :8899 + :2222"]
    S1 -->|"Python 3.15.3 + Zsh"| S["Dockerfile.server -> wOS Server<br/>138 MB (35.3 MB gz) | :2223"]
    S1 -->|"Static musl + LTO + multi-call"| N["Dockerfile.lite -> wOS Lite<br/>5.15 MB (1.64 MB gz) | :2224"]

    style S1 fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style D fill:#1e293b,color:#fff,stroke:#3b82f6,stroke-width:2px
    style S fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
    style N fill:#1e293b,color:#fff,stroke:#a855f7,stroke-width:2px
```

# `docker/` — Imágenes Multi-Stage `FROM scratch` de wOS

Compila desde código fuente (BusyBox 1.37.0, Zsh 5.9 + Oh My Zsh `jonathan`, nano 8.3, curl 8.11.1, git 2.47.1, Dropbear 2024.86, Python 3.15.3 y los binarios en **Rust** + wheel `wos-sys` vía Maturin/PyO3) en dos ediciones independientes:

- **`Dockerfile`** (`docker-compose.yml` -> `wisrovi/wos:0.1.0`): Edición **Desktop** completa con `wos-desktop` (`:8899`), `wos-browser`, `wos-pkg` y SSH (`:2222`).
- **`Dockerfile.server`** (`docker-compose.server.yml` -> `wisrovi/wos-server:0.1.0`): Edición **Server Headless** (`WOS_HEADLESS=1`), sin `wos-desktop`, sin `wos-browser` ni assets web estáticos, con `wos-init` (PID 1), `wos` CLI, `wos-pkg`, Python 3.15.3 y SSH (`:2223`).

```mermaid
flowchart LR
    S1["Stage 1: Toolchain Builder<br/>BusyBox + Zsh + Python 3.15.3 + Rust"] -->|"Desktop (GUI)"| D["Dockerfile -> FROM scratch<br/>wos-desktop (:8899) + SSH (:2222)"]
    S1 -->|"Server (Headless)"| S["Dockerfile.server -> FROM scratch<br/>WOS_HEADLESS=1 + SSH (:2223)"]

    style S1 fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style D fill:#1e293b,color:#fff,stroke:#3b82f6,stroke-width:2px
    style S fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
```

# `wos-pkg` — Gestor de Paquetes Nativo en Rust

Gestor de paquetes construido desde cero en **Rust** para **wOS** (`/usr/local/bin/wos-pkg`):

- `wos-pkg list` — Muestra paquetes instalados y disponibles (`wpokemon-kids`, `suite-wisrovi`, `neuralforge-mlops`, `process-audio`, `esp32-aura-iot`).
- `wos-pkg search <texto>` — Busca en el catálogo oficial de wOS.
- `wos-pkg install <paquete>` — Instala paquetes PyPI o repositorios Git en `/opt/wos/apps/<paquete>` y registra estado en `/var/lib/wos-pkg/installed.json`.
- `wos-pkg remove <paquete>` — Desinstala limpiamente el paquete.

```mermaid
flowchart LR
    CAT["Catálogo wos-pkg<br/>(wpokemon-kids, Wisrovi Suite)"] -->|"wos-pkg install"| INST["/opt/wos/apps + /var/lib/wos-pkg"]
    INST --> GUI["App 📦 Paquetes en wOS Desktop"]

    style CAT fill:#1e293b,color:#fff,stroke:#eab308,stroke-width:2px
    style INST fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style GUI fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
```

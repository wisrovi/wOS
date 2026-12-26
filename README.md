<p align="center">
  <img src="python/wos_runtime/static/logo.svg" width="96" alt="wOS Logo" />
</p>

# wOS — 100% Built-From-Scratch Rust + Python 3.15.3 Operating System

[![Rust](https://img.shields.io/badge/Rust-1.85+-000000?style=for-the-badge&logo=rust)](https://www.rust-lang.org/)
[![Python](https://img.shields.io/badge/Python-3.15.3-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Built From Scratch](https://img.shields.io/badge/Base-FROM%20scratch-f97316?style=for-the-badge)](docker/Dockerfile)
[![SSH](https://img.shields.io/badge/SSH-Dropbear%20:2222-10b981?style=for-the-badge)](crates/wos-init/README.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)](LICENSE)

> **wOS** es un sistema operativo construido **100% desde cero (`FROM scratch`)** —sin Ubuntu, Debian, Alpine ni Windows— con núcleo supervisor y aplicaciones nativas en **Rust** (`wos-init`, `wos-hw`, `wos-desktop`, `wos-browser`, `wos-pkg`, `wos-cli`), puente **PyO3 (`wos-sys`)** hacia **Python 3.15.3**, terminal **Zsh (`jonathan`)**, acceso **SSH** y escritorio gráfico moderno para ejecutar el ecosistema **Wisrovi** y cargas de **Agentes de IA**.

<p align="center">
  <img src="media/00_clean_desktop.png" width="88%" alt="wOS Desktop" />
</p>

---

## Arquitectura del Sistema

```mermaid
flowchart TD
    HW["Hardware Real del Ordenador<br/>GPU NVIDIA CUDA / Audio ALSA / USB-UART ESP32 / NIC / NVMe"] --> KERNEL["Kernel Linux & Drivers<br/>nvidia, cdc_acm, cp210x, snd_hda_intel, nvme"]
    KERNEL --> WOSHW["wos-hw (Rust)<br/>Descubrimiento en /sys, /proc & nvidia-smi"]
    WOSHW --> WOSINIT["wos-init (Rust PID 1)<br/>Supervisa wos-desktop, Python 3.15.3 & Dropbear SSH"]
    WOSINIT --> DESK["wos-desktop (Rust :8899)<br/>Navigator · Browser · wos-pkg · Calc · Notes · Terminal"]
    WOSHW --> WOSSYS["wos-sys (PyO3)<br/>Bridge nativo a Python 3.15.3"]
    WOSSYS --> PY["wos_runtime + wos-mcp<br/>Perfiles Wisrovi & Agentes LLM"]

    style HW fill:#1e293b,color:#fff,stroke:#38bdf8,stroke-width:2px
    style KERNEL fill:#1e293b,color:#fff,stroke:#94a3b8,stroke-width:2px
    style WOSHW fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style WOSINIT fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style DESK fill:#1e293b,color:#fff,stroke:#eab308,stroke-width:2px
    style WOSSYS fill:#1e293b,color:#fff,stroke:#a855f7,stroke-width:2px
    style PY fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
```

---

## Quickstart

```bash
# 1. Construir y levantar wOS (FROM scratch) con passthrough de hardware real
docker compose build
docker compose up -d

# 2. Abrir el Escritorio Gráfico Moderno (Rust wos-desktop)
#    -> http://localhost:8899  (clic derecho en escritorio o Dock inferior)

# 3. Entrar por SSH (Zsh + tema jonathan)
ssh -p 2222 root@localhost

# 4. Usar herramientas nativas en Rust desde terminal
wos hw check
wos-pkg list
wos-pkg install wpokemon-kids
wos-browser https://wisrovi.dev
```

---

## Mapa del Repositorio

| Ruta | Descripción |
| :--- | :--- |
| [`crates/`](crates/README.md) | 7 crates Rust: `wos-hw`, `wos-sys`, `wos-init`, `wos-cli`, `wos-desktop`, `wos-browser`, `wos-pkg` |
| [`docker/`](docker/README.md) | `Dockerfile` `FROM scratch` compilando BusyBox, Zsh, nano, curl, git, Dropbear, Python 3.15.3 y Rust |
| [`python/`](python/README.md) | Runtime `wos_runtime` (Python 3.15.3), servidor `wos-mcp` y activos gráficos en `static/` |
| [`profiles/`](profiles/README.md) | Manifiestos `*.toml` (`suite-wisrovi`, `neuralforge-mlops`, `process-audio`, `esp32-aura-iot`, `data-fabric`) |
| [`baremetal/`](baremetal/README.md) | Constructor de ISO UEFI/BIOS booteable (`Linux LTS + Rust PID 1`) |
| [`media/`](media/README.md) | Capturas reales y 10 vídeos de marketing narrados en [`media/marketing/`](media/marketing/README.md) |
| [`scripts/`](scripts/README.md) | Scripts de verificación y generación de vídeos |
| [`tests/`](tests/README.md) | Suite `pytest` de seguridad, hardware, GUI, CLI y MCP |

---

## Autor

- **William Steve Rodriguez Villamizar (Wisrovi)** — Principal Software Engineer & AI Solutions Architect
- **Email:** `wisrovi.rodriguez@gmail.com`
- **ORCID:** [0009-0005-0710-1861](https://orcid.org/0009-0005-0710-1861)
- **Web:** [https://wisrovi.dev](https://wisrovi.dev) | **GitHub:** [https://github.com/wisrovi](https://github.com/wisrovi)

## Licencia

Distribuido bajo licencia **MIT**. Consulta [`LICENSE`](LICENSE).

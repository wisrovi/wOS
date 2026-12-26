<p align="center">
  <img src="python/wos_runtime/static/logo.svg" width="110" alt="wOS Official Logo" />
</p>

<h1 align="center">wOS — Built-From-Scratch Rust + Python 3.15.3 Operating System</h1>

<p align="center">
  <strong>A 100% <code>FROM scratch</code> Operating System engineered in Rust &amp; Python 3.15.3 for Real Hardware Discovery, MLOps, Embedded IoT, and Autonomous AI Agents.</strong>
</p>

<p align="center">
  <a href="https://www.rust-lang.org/"><img src="https://img.shields.io/badge/Rust-1.85+-000000?style=for-the-badge&logo=rust" alt="Rust" /></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.15.3-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.15.3" /></a>
  <a href="docker/Dockerfile"><img src="https://img.shields.io/badge/Base-FROM%20scratch-f97316?style=for-the-badge" alt="FROM scratch" /></a>
  <a href="crates/wos-init/README.md"><img src="https://img.shields.io/badge/SSH-Dropbear%20:2222-10b981?style=for-the-badge" alt="Dropbear SSH" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge" alt="MIT License" /></a>
</p>

---

## Executive Summary

**wOS** is a modular, container-first and bare-metal-ready operating system built **completely from upstream source code (`FROM scratch`)** — with **zero Ubuntu, Debian, Alpine, or Windows base layers**. Every core system service, desktop application, web browser, package manager, and hardware driver scanner is written from scratch in **Rust**, bridged natively via **PyO3** to **Python 3.15.3** to orchestrate the **Wisrovi Suite** (23 PyPI libraries), **NeuralForgeAI**, **ProcessAudio**, **ESP32-AURA**, and **FastMCP** AI agents.

### Why `FROM scratch`?
- **Zero Legacy Distro Bloat:** No `apt`, no `dpkg`, no `systemd` — the final runtime image starts from a 0-byte `scratch` layer containing only binaries compiled directly from upstream sources (**BusyBox 1.37.0**, **Zsh 5.9** + Oh My Zsh `jonathan`, **GNU nano 8.3**, **curl 8.11.1**, **git 2.47.1**, **Dropbear SSH 2024.86**, **Python 3.15.3 + pip**, and **7 Rust crates**).
- **Deterministic Hardware Truth:** Built-in Rust hardware discovery (`wos-hw`) reads `/sys`, `/proc`, `/dev`, and `nvidia-smi` directly so AI agents never operate blind or rely on simulated data.
- **Agent-Native by Design:** Ships with a native **Model Context Protocol (`wos-mcp`)** JSON-RPC server, strict path-traversal confinement, and per-boot cryptographic CSRF tokens (`X-WOS-Token`).

---

## Visual Tour (Annotated Live Screenshots)

### 1. Binary Universe Desktop & Custom Icon Pack
<p align="center">
  <img src="media/annotated/01_desktop_annotated.png" width="92%" alt="wOS Desktop Annotated" />
</p>

- **(1) Official wOS Logo:** Vector SVG emblem (`logo.svg`) in the top bar; click to open *About wOS*.
- **(2) Rust PID 1 + Python 3.15.3:** Live system status pills backed by `wos-init` and `wos-sys`.
- **(3) Live Driver Counter:** Real-time count of bound Linux kernel drivers (`24` active on the reference workstation).
- **(4) Binary Universe Wallpaper:** Custom `1920×1080` wallpaper featuring the official `wOS` center emblem between twin Rust/Python suns.
- **(5) 9 Custom SVG App Icons:** Original vector icon pack (`static/icons/*.svg`) — zero generic system emojis.

---

### 2. `wOS Browser` — Pure-Rust Web Browser (`https://wisrovi.dev`)
<p align="center">
  <img src="media/annotated/02_browser_annotated.png" width="92%" alt="wOS Browser Annotated" />
</p>

- **(1) URL & Scheme Guard:** Written in Rust (`crates/wos-browser`), enforcing `http://` and `https://` only while blocking `file://`, `javascript:`, and `data:` schemes.
- **(2) Instant Bookmarks & History:** One-click navigation to `wisrovi.dev`, `python.org`, `rust-lang.org`, and `example.com` with back navigation.
- **(3) Native Rust HTML Parser:** Strips `<script>`/`<style>` blocks and renders clean, readable page text.
- **(4) Extracted Clickable Hyperlinks:** Resolves relative and absolute URLs into interactive links.

---

### 3. `wOS Store (wos-pkg)` — Native Rust Package Manager (`wpokemon-kids`)
<p align="center">
  <img src="media/annotated/03_pkg_store_annotated.png" width="92%" alt="wOS Package Manager Annotated" />
</p>

- **(1) `wpokemon-kids` On-Demand:** Intentionally **not** pre-installed; listed in the `wos-pkg` catalog as `available` for clean on-demand installation.
- **(2) One-Click / One-Command Install & Remove:** Install via GUI or CLI (`wos-pkg install wpokemon-kids` / `wos-pkg remove wpokemon-kids`) with persistent state tracking in `/var/lib/wos-pkg/installed.json`.
- **(3) Wisrovi Ecosystem Catalog:** Easy installation of `suite-wisrovi`, `neuralforge-mlops`, `process-audio`, and `data-fabric`.

---

### 4. Real Hardware Discovery & Zsh (`jonathan`) Terminal
<p align="center">
  <img src="media/annotated/04_terminal_and_hw_annotated.png" width="92%" alt="wOS Terminal and Hardware Annotated" />
</p>

- **(1) `wos-hw` Driver Telemetry:** Detects `NVIDIA GeForce GTX 1650 Ti` (`4096 MB` VRAM, `cuda_ready=true`), 7× ESP32 USB/UART ports (`cdc_acm`, `cp210x`), ALSA sound cards (`snd_hda_intel`), 22 network interfaces, and NVMe/SATA storage.
- **(2) Native `wos-pkg` CLI:** Instant package search and installation from terminal or SSH.
- **(3) Zsh 5.9 (`jonathan`) + Enhanced GUI Terminal:** Features `↑`/`↓` command history, `clear`, persistent `cd`, and right-click desktop context menu integration.

---

## System Architecture

```mermaid
flowchart TD
    HW["Physical Host Hardware<br/>NVIDIA GPU · ESP32 UART · ALSA Audio · NICs · NVMe"] --> KERNEL["Linux Kernel Drivers<br/>nvidia · cdc_acm · cp210x · snd_hda_intel · nvme"]
    KERNEL --> WOSHW["wos-hw (Rust)<br/>Direct /sys, /proc, /dev & nvidia-smi Scanner"]
    WOSHW --> WOSINIT["wos-init (Rust PID 1)<br/>Supervises wos-desktop, Python 3.15.3 & Dropbear SSH"]
    WOSINIT --> DESK["wos-desktop (Rust :8899)<br/>Navigator · Browser · wos-pkg · Calc · Notes · Context Menu"]
    WOSHW --> WOSSYS["wos-sys (PyO3 Native Extension)<br/>Zero-Copy Bridge to Python 3.15.3"]
    WOSSYS --> PY["wos_runtime + wos-mcp<br/>Declarative TOML Profiles & LLM Agent Tools"]

    style HW fill:#1e293b,color:#fff,stroke:#38bdf8,stroke-width:2px
    style KERNEL fill:#1e293b,color:#fff,stroke:#94a3b8,stroke-width:2px
    style WOSHW fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style WOSINIT fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style DESK fill:#1e293b,color:#fff,stroke:#eab308,stroke-width:2px
    style WOSSYS fill:#1e293b,color:#fff,stroke:#a855f7,stroke-width:2px
    style PY fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
```

### Rust Workspace Crates (`crates/`)
| Crate | Purpose |
| :--- | :--- |
| [`wos-hw`](crates/wos-hw/README.md) | Hardware & Linux kernel driver discovery engine (PCIe, USB, Serial, GPU, Audio, Net, Block) |
| [`wos-sys`](crates/wos-sys/README.md) | Native PyO3 extension exposing `wos-hw` directly to Python 3.15.3 |
| [`wos-init`](crates/wos-init/README.md) | Rust PID 1 supervisor managing `wos-desktop`, `wos_runtime`, and Dropbear SSH |
| [`wos-cli`](crates/wos-cli/README.md) | Unified `wos` CLI (`hw scan`, `hw check`, `status`, `projects`, `run`, `mcp`, `info`, `version`) |
| [`wos-desktop`](crates/wos-desktop/README.md) | Pure-Rust multi-threaded HTTP/1.1 Desktop OS server, File Navigator, Calculator & Notes |
| [`wos-browser`](crates/wos-browser/README.md) | Pure-Rust web browser CLI & HTML parser (`/api/browse`) |
| [`wos-pkg`](crates/wos-pkg/README.md) | Pure-Rust package manager (`list`, `search`, `install`, `remove`) |

---

## Quickstart

### 1. Build & Boot wOS in Docker (with Full Host Driver Passthrough)
```bash
git clone https://github.com/wisrovi/wOS.git
cd wOS
docker compose build
docker compose up -d
```

### 2. Access the Desktop GUI & SSH
- **Desktop GUI:** Open **`http://localhost:8899`** in your browser (right-click anywhere on the wallpaper for the native context menu, or use the bottom Dock).
- **SSH Access (Dropbear `:2222` → Zsh `jonathan`):**
  ```bash
  # Authorize your SSH public key once (persisted in wos_ssh volume)
  docker compose exec -T wos sh -c "cat > /root/.ssh/authorized_keys && chmod 600 /root/.ssh/authorized_keys" < ~/.ssh/id_rsa.pub
  ssh -p 2222 root@localhost
  ```

### 3. Essential Commands Inside wOS
```bash
wos version                       # Show wOS & Python 3.15.3 version
wos info                          # Print Desktop GUI & SSH endpoints
wos hw check                      # Verify MLOps/GPU, Audio, IoT/Serial & Network readiness
wos hw scan --json                # Full JSON hardware & kernel driver manifest
wos run neuralforge-mlops         # Validate GPU/CUDA drivers and run workload probe
wos-pkg list                      # List available & installed packages
wos-pkg install wpokemon-kids     # Install wpokemon-kids on demand
wos-browser https://wisrovi.dev   # Browse the web from CLI or GUI
```

---

## Security & Verification

- **CSRF Session Protection:** `wos-desktop` generates a per-boot cryptographic `X-WOS-Token` required on all `POST` endpoints (`/api/terminal`, `/api/calc`, `/api/notes`, `/api/file/save`, `/api/file/mkdir`, `/api/file/delete`, `/api/browse`, `/api/packages/*`, `/api/run`).
- **Strict Path Confinement:** `wos-desktop` normalizes and canonicalizes paths, confining File Navigator operations strictly to `/opt/wos`, `/etc/wos`, and `/run/wos`.
- **Automated Test Suite (`15 passed`):**
  ```bash
  docker compose exec -T wos /opt/wos/scripts/verify_wos.sh
  ```

---

## Narrated Marketing Video Series (`media/marketing/`)

10 Spanish-narrated H.264/AAC marketing videos (`1440×900`) demonstrating **wOS** in action are included in [`media/marketing/`](media/marketing/README.md):
- **Series 1 (`01`–`05`, >2 min each):** From-scratch architecture, real hardware drivers, `FastMCP` & Wisrovi Suite, Desktop/Zsh UX, and bare-metal roadmap.
- **Series 2 (`06`–`10`, clean desktop → live app usage):** `wOS Browser` visiting `https://wisrovi.dev`, `wOS Store (wos-pkg)` with `wpokemon-kids`, `wOS Navigator`, `Terminal zsh`, and `Calculator & Notes`.

---

## Repository Map

| Path | Description |
| :--- | :--- |
| [`crates/`](crates/README.md) | 7 Rust crates (`wos-hw`, `wos-sys`, `wos-init`, `wos-cli`, `wos-desktop`, `wos-browser`, `wos-pkg`) |
| [`docker/`](docker/README.md) | Multi-stage `FROM scratch` `Dockerfile` compiling all upstream sources |
| [`python/`](python/README.md) | Python 3.15.3 `wos_runtime`, `wos-mcp` server, and embedded desktop assets in `static/` |
| [`profiles/`](profiles/README.md) | Declarative TOML workload profiles (`suite-wisrovi`, `neuralforge-mlops`, `process-audio`, `esp32-aura-iot`, `data-fabric`) |
| [`baremetal/`](baremetal/README.md) | Bootable UEFI/BIOS ISO builder (`Linux LTS + Rust PID 1`) |
| [`media/`](media/README.md) | Raw screenshots, [`annotated/`](media/annotated/README.md) callout images, and 10 narrated videos |
| [`scripts/`](scripts/README.md) | Verification and media generation scripts |
| [`tests/`](tests/README.md) | `pytest` security, functional, GUI, CLI, and MCP test suite |

---

## Author

- **William Steve Rodriguez Villamizar (Wisrovi)** — Principal Software Engineer & AI Solutions Architect | Ph.D. Fellowship Candidate in AI & Formal Verification
- **Email:** `wisrovi.rodriguez@gmail.com`
- **ORCID:** [0009-0005-0710-1861](https://orcid.org/0009-0005-0710-1861)
- **Website:** [https://wisrovi.dev](https://wisrovi.dev) · **GitHub:** [https://github.com/wisrovi](https://github.com/wisrovi) · **PyPI:** [https://pypi.org/user/wisrovi/](https://pypi.org/user/wisrovi/)

## License

Released under the **MIT License**. See [`LICENSE`](LICENSE) for details.

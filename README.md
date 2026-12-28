<p align="center">
  <img src="python/wos_runtime/static/logo.svg" width="110" alt="wOS Official Logo" />
</p>

<h1 align="center">wOS — Binary Universe Operating System (Built From Scratch)</h1>

<p align="center">
  <strong>A 100% <code>FROM scratch</code> Linux Operating System engineered in Rust &amp; Python 3.15.3 across three editions (Desktop, Python 3.15, and Static <code>musl</code> Lite) for Real Hardware Discovery, MLOps, Embedded IoT, and Autonomous AI Agents.</strong>
</p>

<p align="center">
  <a href="https://www.rust-lang.org/"><img src="https://img.shields.io/badge/Rust-1.85+-000000?style=for-the-badge&logo=rust" alt="Rust" /></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.15.3-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.15.3" /></a>
  <a href="docker/Dockerfile"><img src="https://img.shields.io/badge/Base-FROM%20scratch-f97316?style=for-the-badge" alt="FROM scratch" /></a>
  <a href="docker/Dockerfile.lite"><img src="https://img.shields.io/badge/Editions-Desktop%20%7C%20Python%203.15%20%7C%20Lite-6366f1?style=for-the-badge" alt="Three Editions" /></a>
  <a href="crates/wos-init/README.md"><img src="https://img.shields.io/badge/SSH-Dropbear%20:2222--2224-10b981?style=for-the-badge" alt="Dropbear SSH" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge" alt="MIT License" /></a>
</p>

---

## Table of Contents

- [Executive Summary](#executive-summary)
- [Three Official Editions & Parity Architecture](#three-official-editions--parity-architecture)
- [System Architecture](#system-architecture)
- [Rust Workspace Crates (`crates/`)](#rust-workspace-crates-crates)
- [REA-Engineered Desktop Applications (`:8899`)](#rea-engineered-desktop-applications-8899)
- [Hybrid Terminal & `wAgents` TUI/CLI Experience](#hybrid-terminal--wagents-tuicli-experience)
- [`wos-tui` Native Terminal Workspace & `wos fetch` MOTD](#wos-tui-native-terminal-workspace--wos-fetch-motd)
- [`wos-pkg` Package Manager & Ecosystem Profiles](#wos-pkg-package-manager--ecosystem-profiles)
- [AI Workload Hardening (`wisrovi/wprotect` Integration)](#ai-workload-hardening-wisroviwprotect-integration)
- [Visual Tour (Annotated Live Screenshots)](#visual-tour-annotated-live-screenshots)
- [Quickstart (Desktop, Python 3.15 & Lite)](#quickstart-desktop-server-pro--nano)
- [Bare-Metal ISO & QEMU Boot](#bare-metal-iso--qemu-boot)
- [Security, QA & Verification](#security-qa--verification)
- [Agentic Skills & `AGENTS.md`](#agentic-skills--agentsmd)
- [Repository Map](#repository-map)
- [Author & License](#author--license)

---

## Executive Summary

**wOS** (`0.1.0`) is a modular, container-first and bare-metal-ready operating system compiled **directly from upstream source code (`FROM scratch`)** — containing **zero Ubuntu, Debian, Alpine, or Windows base layers**. Every core system daemon, hardware scanner, package manager, web browser, terminal TUI, and desktop environment is implemented in **Rust**, optionally bridged via **PyO3 (`wos-sys`)** to **Python 3.15.3** to orchestrate the **Wisrovi Suite** (23 official PyPI packages), **NeuralForgeAI**, **ProcessAudio**, **ESP32-AURA**, and **FastMCP** AI agents.

### Core Engineering Principles
- **Zero Legacy Distribution Bloat:** No `apt`, `dpkg`, or `systemd`. Every runtime layer starts from a 0-byte `scratch` image populated exclusively with binaries compiled from upstream sources (**BusyBox 1.37.0**, **Zsh 5.9**, **Dropbear SSH 2024.86**, **GNU nano 8.3**, **Python 3.15.3** where applicable, and **8 Rust crates**).
- **Deterministic Hardware Truth:** `wos-hw` reads `/sys`, `/proc`, `/dev`, ALSA, NICs, and `nvidia-smi` directly so operators and AI agents always observe real host hardware — never mocked or simulated telemetry.
- **Identical Terminal UX Across Editions:** Both headless editions (`wOS Lite` and `wOS Python 3.15`) deliver the exact same modern Zsh + `wos fetch` + `wos-tui` + Rust CLI/TUI experience; **Python 3.15.3** (and its `glibc`/`PyO3` runtime dependencies) is the sole functional differentiator between `Lite` and `Python 3.15`.
- **Agent-Native by Design:** Ships with a native **Model Context Protocol (`wos-mcp`)** JSON-RPC server, per-boot cryptographic CSRF tokens (`X-WOS-Token`), strict path-traversal confinement, and `20` domain skills in `.agents/skills/`.

---

## Three Official Editions & Parity Architecture

| Edition | Dockerfile | Compose File | Ports | Docker Size | `rootfs.cpio.gz` | Est. Bootable ISO (`+ ~17 MB` kernel) | C Runtime | Python 3.15.3 | Terminal UX | Desktop GUI (`:8899`) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **wOS Desktop** | [`docker/Dockerfile`](docker/Dockerfile) | [`docker-compose.yml`](docker-compose.yml) | SSH `:2222` · Web `:8899` | `1.34 GB` | `398.66 MB` | **`~415.66 MB`** | `glibc` | **Yes** (`PyO3`, `pip`, `pytest`) | **Yes** | **Yes** (10 REA Apps) |
| **wOS Python 3.15** | [`docker/Dockerfile.python`](docker/Dockerfile.python) | [`docker-compose.python.yml`](docker-compose.python.yml) | SSH `:2223` | `386 MB` | `106.05 MB` | **`~123.05 MB`** | `glibc` | **Yes** (`PyO3`, `pip`, `pytest`) | **Yes** | Headless |
| **wOS Lite** | [`docker/Dockerfile.lite`](docker/Dockerfile.lite) | [`docker-compose.lite.yml`](docker/compose.lite.yml) | SSH `:2224` | `268 MB` | `75.40 MB` | **`~92.40 MB`** | **100% Static `musl`** | **No** (`0%` Python, `0%` `glibc`) | **Yes** (`musl` Zsh `5.9` + static Rust/Go tools) | Headless |

> **Lite vs. Python 3.15 Parity Rule:** `wOS Lite` and `wOS Python 3.15` share the exact same terminal look, Zsh theme (`jonathan`), plugins, `wos fetch` MOTD banner, `wos-tui`, and Rust CLI/TUI toolset. `wOS Python 3.15` adds **Python 3.15.3** (`glibc`, `pip`, `pytest`, `wos_sys`, `wos_runtime`) for Python workloads and `wisrovi/wprotect`-hardened AI microservices.

---

## System Architecture

```mermaid
flowchart TD
    HW["Physical Host Hardware<br/>NVIDIA GPU · ESP32 UART · ALSA Audio · NICs · NVMe"] --> KERNEL["Linux Kernel Drivers<br/>nvidia · cdc_acm · cp210x · snd_hda_intel · nvme"]
    KERNEL --> WOSHW["wos-hw (Rust)<br/>Direct /sys, /proc, /dev & nvidia-smi Scanner"]
    WOSHW --> WOSINIT["wos-init (Rust PID 1)<br/>Supervises Dropbear SSH, wos-desktop & Python Runtime"]
    WOSINIT --> DESK["wos-desktop (Rust :8899)<br/>10 REA Desktop Apps · CSRF Guard · Path Confinement"]
    WOSINIT --> SHELL["Hybrid Shell (Zsh 5.9 + jonathan)<br/>wos fetch · wos-tui · zellij · edit/nano · bat · rg · fd · btm · gitui"]
    WOSHW --> WOSSYS["wos-sys (PyO3 Native Extension)<br/>Zero-Copy Bridge to Python 3.15.3"]
    WOSSYS --> PY["wos_runtime + wos-mcp<br/>Declarative TOML Profiles & FastMCP Agent Tools"]

    style HW fill:#1e293b,color:#fff,stroke:#38bdf8,stroke-width:2px
    style KERNEL fill:#1e293b,color:#fff,stroke:#94a3b8,stroke-width:2px
    style WOSHW fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style WOSINIT fill:#1e293b,color:#fff,stroke:#f97316,stroke-width:2px
    style DESK fill:#1e293b,color:#fff,stroke:#eab308,stroke-width:2px
    style SHELL fill:#1e293b,color:#fff,stroke:#6366f1,stroke-width:2px
    style WOSSYS fill:#1e293b,color:#fff,stroke:#a855f7,stroke-width:2px
    style PY fill:#1e293b,color:#fff,stroke:#10b981,stroke-width:2px
```

---

## Rust Workspace Crates (`crates/`)

| Crate | Binary / Library | Responsibility |
| :--- | :--- | :--- |
| [`wos-init`](crates/wos-init/README.md) | `wos-init` (PID 1) | Boots the OS, initializes Dropbear SSH host keys, supervises `wos-desktop` (on Desktop) and reaps child processes cleanly |
| [`wos-hw`](crates/wos-hw/README.md) | `wos_hw` | Native Linux hardware & kernel driver scanner (CPU, RAM, GPU/CUDA, PCIe, USB, ESP32 serial ports, ALSA, NICs, block devices) |
| [`wos-cli`](crates/wos-cli/README.md) | `wos` | Unified CLI (`fetch`, `hw scan`, `hw check`, `status`, `projects`, `run`, `mcp`, `info`, `version`) |
| `wos-tui` | `wos-tui` | Full-screen `ratatui` (`0.26.3`) + `crossterm` (`0.27.0`) 4-tab terminal workspace (`Hardware`, `App Center`, `Wisrovi Projects`, `Browser`) |
| [`wos-pkg`](crates/wos-pkg/README.md) | `wos-pkg` | Native Rust package manager with `SHA-256` binary verification, persistent state (`/var/lib/wos-pkg`), and on-demand packages |
| [`wos-browser`](crates/wos-browser/README.md) | `wos-browser` | Pure-Rust HTTP/HTTPS client & HTML parser with strict scheme validation (`http://`/`https://` only) |
| [`wos-desktop`](crates/wos-desktop/README.md) | `wos-desktop` | Multi-threaded Rust HTTP/1.1 server (`:8899`) embedding the Desktop UI and enforcing CSRF + path confinement |
| [`wos-sys`](crates/wos-sys/README.md) | `wos_sys` (`PyO3`) | Native `maturin` extension exposing `wos-hw` hardware telemetry directly to Python `3.15.3` |

---

## REA-Engineered Desktop Applications (`:8899`)

Every application in **wOS Desktop** was designed through **REA (Reverse Engineering & Architectural Analysis)** of mature desktop software, featuring resizable windows, title-bar double-click maximize/restore, right-click desktop context menus, and custom vector icons (`static/icons/*.svg`):

| wOS Desktop App | REA Reference | Key Implemented Capabilities |
| :--- | :--- | :--- |
| **wOS Navigator** (`win-files`) | **KDE Dolphin** | Dual-pane **Split View**, HTML5 **Drag & Drop** (`draggable="true"`) between panes, copy/paste, rename, mkdir, delete, and inspector panel |
| **wOS Terminal** (`win-term`) | **GNOME Terminator** | Multi-pane **split terminal** inside the browser with `Ctrl+Shift+E` (vertical split), `Ctrl+Shift+O` (horizontal split), `Ctrl+Shift+X` (zoom), and command history |
| **wOS Browser** (`win-browser`) | **Brave Browser** | Multi-tab browsing, back/forward/reload navigation, protocol guard, quick bookmarks, and live rendering of `https://wisrovi.dev` |
| **wOS Calculator** (`win-calc`) | **Windows 11 Calculator** | Standard & scientific modes, keyboard input, and expression history |
| **wOS Notes** (`win-notes`) | **Notepad++** | Multi-tab editor, line numbers, syntax-friendly layout, and real filesystem persistence |
| **wOS Office** (`win-office`) | **LibreOffice** | Document & spreadsheet editor with on-demand `libreoffice-full` installation support |
| **wOS Store** (`win-pkg`) | **Ubuntu App Center** | Visual frontend for `wos-pkg` (`wpokemon-kids`, `wagents-toolkit`, `brave-full`, `libreoffice-full`, ecosystem profiles) |
| **wOS Start** | **Ubuntu Search + Win11 Start** | Instant `Super`/Windows-key application launcher and command search |
| **Quick Settings & Power** | **Ubuntu Quick Settings** | Top-bar Wi-Fi, Bluetooth/BLE, volume, brightness toggles, and Shutdown/Reboot/Suspend power menu |
| **About wOS** (`win-about`) | **Ubuntu About** | Live OS version, kernel release, CPU, GPU, RAM, and active driver telemetry |

---

## Hybrid Terminal & `wAgents` TUI/CLI Experience

Inspired by [`wisrovi/wAgents`](https://github.com/wisrovi/wAgents), **wOS** ships a modern, keyboard-centric SSH & console environment across **Desktop**, **Python 3.15**, and **Nano**:

- **Shell & Prompt:** **Zsh 5.9** with pruned Oh My Zsh (`jonathan` theme), `zsh-autosuggestions`, `zsh-syntax-highlighting`, and `zoxide` smart directory jumping.
- **Terminal Multiplexer & Editor:** `zellij` (workspace tiling) + `microsoft/edit` (on `Python 3.15` / `Desktop`) or static `musl` `nano` aliased as `edit` (on `Nano`).
- **Modern Rust/Go CLI Suite (with transparent Ubuntu aliases in interactive Zsh):**
  - `ls` / `ll` / `la` / `tree` → `eza` (icons, colors, Git status, tree view)
  - `cat` → `bat` (syntax-highlighted pager)
  - `top` / `htop` → `btm` (`bottom` real-time CPU/memory/disk/network monitor)
  - `df` / `du` → `duf` / `dust` (visual disk and directory usage)
  - `grep` / `jq` / `ping` → `rg` (`ripgrep`) / `jaq` / `gping` (live latency graph)
  - `Ctrl+R` / `Ctrl+T` → `fzf` (instant fuzzy history & file search with `fd`)
  - `files` (`broot`), `panel` (`wos-tui`), `split` (`zellij`), `gitui`, `xh`, `wos help` (`cheat`)

---

## `wos-tui` Native Terminal Workspace & `wos fetch` MOTD

### 1. Ubuntu-Style MOTD & `wos fetch`
Upon every interactive SSH login (or via `wos fetch` / `help`), `scripts/wos-welcome.sh` displays a 2-column ANSI system summary combining the **wOS** ASCII emblem with live kernel, uptime, CPU, GPU, memory, active drivers, ESP32 USB count, ALSA cards, NICs `UP`, active shell, and SSH port.

### 2. `wos-tui` (`ratatui` 4-Tab Interface)
Run `wos-tui` over SSH or in any terminal for a zero-GUI interactive dashboard:
1. **Hardware:** Live CPU, RAM, GPU, NIC, ALSA, and ESP32 telemetry from `wos-hw`.
2. **App Center:** Browse, inspect, and manage `wos-pkg` packages.
3. **Wisrovi Projects:** Inspect declarative TOML profiles from `/opt/wos/profiles/`.
4. **Browser:** Fetch and read web pages directly in the terminal via `wos-browser`.

---

## `wos-pkg` Package Manager & Ecosystem Profiles

### Built-in & On-Demand Packages (`wos-pkg`)
- **On-Demand Apps:** `wpokemon-kids`, `wagents-toolkit`, `brave-full`, `libreoffice-full`.
- **SHA-256 Verification:** `PackageSpec` enforces `sha256` digest verification for binary package downloads before committing to `/opt/wos/apps` or `/usr/local/bin`.
- **Persistent State:** Installed packages are tracked in `/var/lib/wos-pkg/installed.json`.

### Declarative Ecosystem Profiles (`profiles/*.toml`)
| Profile | Domain |
| :--- | :--- |
| [`suite-wisrovi.toml`](profiles/suite-wisrovi.toml) | Core 23-package Python & FastMCP ecosystem (`wpipe`, `wkafka`, `wredis`, `wsqlite`, `wpostgresql`, `wyolo`, etc.) |
| [`neuralforge-mlops.toml`](profiles/neuralforge-mlops.toml) | Distributed Computer Vision MLOps (`NeuralForgeAI` / `wyoloservice`) with GPU/CUDA driver checks |
| [`esp32-aura-iot.toml`](profiles/esp32-aura-iot.toml) | `ESP32-C6` / `AURA` architectural home automation & UART/USB telemetry (`cdc_acm`, `cp210x`) |
| [`data-fabric.toml`](profiles/data-fabric.toml) | Distributed messaging, caching, and ACID persistence stack |
| [`process-audio.toml`](profiles/process-audio.toml) | Audio DSP, Mel spectrograms, and ALSA hardware verification (`ProcessAudio`) |

---

## AI Workload Hardening (`wisrovi/wprotect` Integration)

On **wOS Python 3.15** (which includes shared **Python 3.15.3**), complex AI microservices can be hardened using [`wisrovi/wprotect`](https://github.com/wisrovi/wprotect):
- **Selective Native Compilation:** Compiles proprietary Python business logic to stripped Linux `.so` extensions via `Nuitka --module` while sharing a single system Python 3.15.3 runtime.
- **O(1)-RAM Model Confidentiality:** Encrypts multi-GB model weights (`.onnx`, `.pt`, `.safetensors`, `.trt`, `.engine`) with streaming `AES-256-GCM` (`WENC\x02`) and decrypts them strictly in kernel RAM via `os.memfd_create` (`/proc/self/fd/<fd>`) — never touching disk or `/tmp`.
- **Zero-Trust Execution:** Enforces `Ed25519` manifest signatures, `RLIMIT_CORE=(0, 0)`, and `prctl(PR_SET_DUMPABLE, 0)` anti-dump protection.

---

## Visual Tour (Annotated Live Screenshots)

### 1. Binary Universe Desktop & Custom Icon Pack
<p align="center">
  <img src="media/annotated/01_desktop_annotated.png" width="92%" alt="wOS Desktop Annotated" />
</p>

### 2. `wOS Browser` — Pure-Rust Web Browser (`https://wisrovi.dev`)
<p align="center">
  <img src="media/annotated/02_browser_annotated.png" width="92%" alt="wOS Browser Annotated" />
</p>

### 3. `wOS Store (wos-pkg)` — Native Rust Package Manager (`wpokemon-kids`)
<p align="center">
  <img src="media/annotated/03_pkg_store_annotated.png" width="92%" alt="wOS Package Manager Annotated" />
</p>

### 4. Real Hardware Discovery & Zsh (`jonathan`) Terminal
<p align="center">
  <img src="media/annotated/04_terminal_and_hw_annotated.png" width="92%" alt="wOS Terminal and Hardware Annotated" />
</p>

---

## Quickstart (Desktop, Python 3.15 & Lite)

### 1. Clone & Boot Your Chosen Edition
```bash
git clone https://github.com/wisrovi/wOS.git
cd wOS

# Option A: Full wOS Desktop (SSH :2222 + Web Desktop :8899)
docker compose up -d --build

# Option B: Headless wOS Python 3.15 with Python 3.15.3 (SSH :2223)
docker compose -f docker-compose.python.yml up -d --build

# Option C: Ultra-Minimal Static musl wOS Lite without Python (SSH :2224)
docker compose -f docker-compose.lite.yml up -d --build
```

### 2. Authorize SSH & Connect
```bash
# Authorize your public key (example for wOS Desktop on :2222; use -f docker-compose.python.yml / .nano.yml for Server/Lite)
docker compose exec -T wos sh -c "mkdir -p /root/.ssh && cat > /root/.ssh/authorized_keys && chmod 600 /root/.ssh/authorized_keys" < ~/.ssh/id_rsa.pub

ssh -p 2222 root@localhost   # wOS Desktop
ssh -p 2223 root@localhost   # wOS Python 3.15
ssh -p 2224 root@localhost   # wOS Lite
```

### 3. Essential Commands Inside wOS
```bash
wos fetch                         # Display Ubuntu-style MOTD & live hardware summary
wos-tui                           # Launch 4-tab interactive Rust TUI
wos hw check                      # Verify GPU/CUDA, Audio, ESP32/Serial & NIC readiness
wos hw scan --json                # Full JSON hardware & kernel driver manifest
wos run neuralforge-mlops         # Validate GPU/CUDA drivers and run workload probe
wos-pkg list                      # List available & installed packages
wos-pkg install wpokemon-kids     # Install wpokemon-kids on demand
wos-browser https://wisrovi.dev   # Fetch and inspect web pages from CLI
```

---

## Bare-Metal ISO & QEMU Boot

The [`baremetal/`](baremetal/README.md) directory packages **wOS** into a bootable UEFI/BIOS ISO with Linux kernel configuration, `initramfs`, GRUB brand splash, and Wayland session scripts:

```bash
cd baremetal
./build_iso.sh    # Produces bootable ISO in dist-iso/
./test_qemu.sh    # Boots the generated ISO inside QEMU for verification
```

---

## Security, QA & Verification

- **CSRF Session Protection:** `wos-desktop` generates a per-boot cryptographic `X-WOS-Token` required on all `POST` endpoints (`/api/terminal`, `/api/calc`, `/api/notes`, `/api/file/save`, `/api/file/mkdir`, `/api/file/delete`, `/api/browse`, `/api/packages/*`, `/api/run`).
- **Strict Path Confinement:** `wos-desktop` canonicalizes all paths and confines File Navigator operations strictly to `/opt/wos`, `/etc/wos`, and `/run/wos`.
- **Automated Verification Suites:**
  ```bash
  # wOS Desktop (15 passed)
  docker compose exec -T wos /opt/wos/scripts/verify_wos.sh

  # wOS Python 3.15 (13 passed, 2 desktop-specific skipped)
  docker compose -f docker-compose.python.yml exec -T wos-python /opt/wos/scripts/verify_wos.sh

  # Compressed rootfs size measurement (example: wOS Python 3.15 ~90.56 MB rootfs.cpio.gz / ~107.56 MB ISO)
  CID=$(docker create wisrovi/wos:v0.1.0-python3.15)
  docker export "$CID" | gzip -9 | wc -c
  docker rm "$CID" >/dev/null
  ```

---

## Agentic Skills & `AGENTS.md`

- [`AGENTS.md`](AGENTS.md): Canonical architecture, edition parity rules, crate boundaries, and non-negotiable engineering constraints.
- [`.agents/skills/`](.agents/skills): **20 specialized operational skills** covering `wos-architecture`, `wos-init-pid1`, `wos-hw-telemetry`, `wos-cli-fetch`, `wos-tui-ratatui`, `wos-pkg-manager`, `wos-desktop-server`, `wos-browser-engine`, `wos-editions-lite-python`, `wos-shell-wagents`, `wos-rea-dolphin-files`, `wos-rea-terminator`, `wos-rea-brave-browser`, `wos-rea-productivity-apps`, `wos-rea-system-ux`, `wos-wprotect-integration`, `wos-baremetal-iso`, `wos-profiles-ecosystem`, `wos-qa-verification`, and `wos-git-marketing-sync`.

---

## Repository Map

| Path | Description |
| :--- | :--- |
| [`crates/`](crates/README.md) | 8 Rust crates (`wos-hw`, `wos-sys`, `wos-init`, `wos-cli`, `wos-tui`, `wos-desktop`, `wos-browser`, `wos-pkg`) |
| [`docker/`](docker/README.md) | Three `FROM scratch` Dockerfiles (`Dockerfile`, `Dockerfile.python`, `Dockerfile.lite`) |
| [`python/`](python/README.md) | Python 3.15.3 `wos_runtime`, `wos-mcp` server, and embedded desktop assets in `static/` |
| [`profiles/`](profiles/README.md) | Declarative TOML workload profiles (`suite-wisrovi`, `neuralforge-mlops`, `process-audio`, `esp32-aura-iot`, `data-fabric`) |
| [`baremetal/`](baremetal/README.md) | Bootable UEFI/BIOS ISO builder (`Linux + GRUB + initramfs + QEMU`) |
| [`media/`](media/README.md) | Raw screenshots, [`annotated/`](media/annotated/README.md) callouts, and [`marketing/`](media/marketing/README.md) narrated videos |
| [`scripts/`](scripts/README.md) | Verification (`verify_wos.sh`), MOTD (`wos-welcome.sh`), and media generation scripts |
| [`tests/`](tests/README.md) | `pytest` security, functional, GUI, CLI, and MCP test suite |
| [`papers/`](papers/AGENTS.md) | IEEE bilingual (`EN`/`ES`) research papers across `D/`, `ID/`, and `IDI/` tracks |
| [`.agents/skills/`](.agents/skills) | 21 domain skills + [`AGENTS.md`](AGENTS.md) |

---

## Scientific Research & IEEE Papers

All **wOS** papers are authored in IEEE double-column format (`en/` & `es/`) with zero synthetic data and reproducible `evidencias/run_all.sh` harnesses:

| ID | Track | Title | Status | PDFs |
| :--- | :---: | :--- | :---: | :--- |
| `paper_d1` | `D` | Zero-Base Operating System Engineering: Architectural Parity and Footprint Scaling Across Static musl, Python 3.15, and Embedded Web Desktop Editions | `APPROVED` (4 pp.) | [EN](papers/D/paper_d1_zero_base_editions_parity/en/main.pdf) · [ES](papers/D/paper_d1_zero_base_editions_parity/es/main.pdf) |
| `paper_d2` | `D` | Memory-Safe PID 1 Supervision in Rust: Deterministic Hardware Snapshotting and Multi-Daemon Lifecycle Control in wos-init | `APPROVED` (4 pp.) | [EN](papers/D/paper_d2_pid1_rust_supervision/en/main.pdf) · [ES](papers/D/paper_d2_pid1_rust_supervision/es/main.pdf) |
| `paper_d3` | `D` | Zero-Learning-Curve Systems Administration: Transparent Muscle-Memory Command Mapping to Static Rust/Go Binaries and ratatui TUI | `APPROVED` (4 pp.) | [EN](papers/D/paper_d3_transparent_zsh_wagents_tui/en/main.pdf) · [ES](papers/D/paper_d3_transparent_zsh_wagents_tui/es/main.pdf) |
| `paper_d4` | `D` | From Scratch RootFS to Bootable Bare-Metal ISO: Reproducible Container-to-Initramfs Packaging and QEMU Verification | `APPROVED` (4 pp.) | [EN](papers/D/paper_d4_baremetal_iso_qemu_pipeline/en/main.pdf) · [ES](papers/D/paper_d4_baremetal_iso_qemu_pipeline/es/main.pdf) |
| `paper_d5` | `D` | Reproducible Upstream Source Compilation for Minimalist Linux: Static musl vs. glibc Toolchain Pipelines in wOS | `APPROVED` (4 pp.) | [EN](papers/D/paper_d5_cross_compilation_musl_toolchain/en/main.pdf) · [ES](papers/D/paper_d5_cross_compilation_musl_toolchain/es/main.pdf) |
| `paper_id1` | `I+D` | Single-Binary Embedded Web Desktops in Rust: HTTP/WebSocket PTY Multiplexing, Per-Boot CSRF Tokens, and Path Confinement | `APPROVED` (4 pp.) | [EN](papers/ID/paper_id1_rust_web_desktop_pty_security/en/main.pdf) · [ES](papers/ID/paper_id1_rust_web_desktop_pty_security/es/main.pdf) |
| `paper_id2` | `I+D` | Pure-Rust Web Engine and Brave-Inspired Content Shielding for Minimalist musl and glibc Operating Systems | `APPROVED` (4 pp.) | [EN](papers/ID/paper_id2_pure_rust_browser_brave_shields/en/main.pdf) · [ES](papers/ID/paper_id2_pure_rust_browser_brave_shields/es/main.pdf) |
| `paper_id3` | `I+D` | REA-Driven Web Desktop Architecture: Systematic Capability Distillation from Mature Native Apps into a Zero-Framework Workspace | `APPROVED` (4 pp.) | [EN](papers/ID/paper_id3_rea_zero_framework_desktop_apps/en/main.pdf) · [ES](papers/ID/paper_id3_rea_zero_framework_desktop_apps/es/main.pdf) |
| `paper_id4` | `I+D` | SHA-256 Verified Package Management and Declarative TOML Workload Profiles for Modular Linux Distributions | `APPROVED` (4 pp.) | [EN](papers/ID/paper_id4_sha256_pkg_declarative_profiles/en/main.pdf) · [ES](papers/ID/paper_id4_sha256_pkg_declarative_profiles/es/main.pdf) |
| `paper_id5` | `I+D` | Dependency-Free Interactive OS Subsystems in Rust: Multi-Base Arithmetic, Network State Control, and Persistent Notes | `APPROVED` (4 pp.) | [EN](papers/ID/paper_id5_rust_calc_net_notes_subsystems/en/main.pdf) · [ES](papers/ID/paper_id5_rust_calc_net_notes_subsystems/es/main.pdf) |
| `paper_idi1` | `I+D+i` | Deterministic Hardware Truth for Autonomous AI Agents: Zero-Copy Kernel Sysfs Discovery via Rust, PyO3, and Model Context Protocol | `APPROVED` (4 pp.) | [EN](papers/IDI/paper_idi1_deterministic_hw_pyo3_mcp/en/main.pdf) · [ES](papers/IDI/paper_idi1_deterministic_hw_pyo3_mcp/es/main.pdf) |
| `paper_idi2` | `I+D+i` | In-Memory Confidentiality for Edge AI Microservices on Minimalist Linux: Selective Nuitka Compilation and AES-256-GCM via memfd_create | `APPROVED` (4 pp.) | [EN](papers/IDI/paper_idi2_wprotect_memfd_edge_ai/en/main.pdf) · [ES](papers/IDI/paper_idi2_wprotect_memfd_edge_ai/es/main.pdf) |
| `paper_idi3` | `I+D+i` | AI-Native Operating System Orchestration: Pre-Flight Hardware Contract Validation via FastMCP and Operational Agent Skills | `APPROVED` (4 pp.) | [EN](papers/IDI/paper_idi3_ai_native_os_agent_orchestration/en/main.pdf) · [ES](papers/IDI/paper_idi3_ai_native_os_agent_orchestration/es/main.pdf) |
| `paper_idi4` | `I+D+i` | Continuous Multi-Edition Verification and Reproducible Audiovisual Twin Generation for From-Scratch Operating Systems | `APPROVED` (4 pp.) | [EN](papers/IDI/paper_idi4_automated_qa_and_audiovisual_twin/en/main.pdf) · [ES](papers/IDI/paper_idi4_automated_qa_and_audiovisual_twin/es/main.pdf) |

---

## Author & License

- **William Steve Rodriguez Villamizar (Wisrovi)** — Principal Software Engineer & AI Solutions Architect | Ph.D. Fellowship Candidate in AI & Formal Verification
- **Email:** `wisrovi.rodriguez@gmail.com`
- **ORCID:** [0009-0005-0710-1861](https://orcid.org/0009-0005-0710-1861)
- **Website:** [https://wisrovi.dev](https://wisrovi.dev) · **GitHub:** [https://github.com/wisrovi](https://github.com/wisrovi) · **PyPI:** [https://pypi.org/user/wisrovi/](https://pypi.org/user/wisrovi/)

Released under the **MIT License**. See [`LICENSE`](LICENSE) for details.

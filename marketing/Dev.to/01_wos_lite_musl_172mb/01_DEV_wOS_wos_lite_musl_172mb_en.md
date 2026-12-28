---
title: "Why I Built a 2-Layer FROM scratch Linux OS in 172.32 MB (Zero glibc, Zero Python)"
published: false
tags: rust, linux, containers, opensource
---

# Why I Built a 2-Layer FROM scratch Linux OS in 172.32 MB (Zero glibc, Zero Python)

Most containers ship 400-900 MB of glibc/Python bloat and shell PID 1 scripts. wOS Lite packs 116 userland binaries/commands + Rust PID 1 (544 KB VmRSS) into 2 FROM scratch layers (172.32 MB)—matching Alpine cold boot at 279.366 ms vs 275.139 ms.

*By William Steve Rodriguez Villamizar (Wisrovi) · https://orcid.org/0009-0005-0710-1861 · Wisrovi Suite*

![wOS OCI Image Footprints (MB)](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/01_lite_footprints.png)

## Architecture & Trade-off
Stage 1 (rust:1.85-bookworm) compiles BusyBox 1.37.0, Dropbear 2024.86 (key-only SSH), Zsh 5.9, ncursesw 6.5, and Nano 8.3 with musl-gcc -Os -static, plus Rust crates for x86_64-unknown-linux-musl (opt-level=z, lto=fat, panic=abort) and 15 static Rust/Go tools. Stage 2 copies /rootfs into FROM scratch without any Alpine or Debian base (2 OCI layers, 0 libc.so*, 75.40 MB gzip -9 rootfs). At boot, wos-init (546.0 KB stripped static musl binary, 544 KB runtime VmRSS) scans /sys, /proc, and /dev via wos_hw::scan_all() to write /run/wos/hardware.json (12.35 KB) before running workloads.

Why 172.32 MB vs Alpine's 7.43 MB? Alpine is bare BusyBox ash; wOS Lite bundles 116 userland binaries/commands in /bin & /usr/local/bin (Zsh 5.9 + 15 Rust/Go CLI tools + wos-tui + Dropbear + Rust PID 1) yet matches alpine:3.21 cold boot within 1.6% (279.366 ms vs 275.139 ms median, N=30) thanks to 2 overlayfs layers and zero ld.so resolution.

![Cold Container Boot Latency p50 (ms, N=30)](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/02_cold_boot_parity.png)

```bash
# 1. Boot Rust PID 1 (wos-init), emit /run/wos/hardware.json, and verify 0 glibc
docker run --rm wisrovi/wos:v0.1.0-lite sh -c \
  'head -n 8 /run/wos/hardware.json && find / -name "libc.so*" 2>/dev/null | wc -l'
# PID 1 boot log: 18 active drivers, 1 GPUs, 0 serial, 2 audio | libc.so* count: 0

# 2. Launch interactive Zsh 5.9 and run native Rust telemetry
docker run --rm -it wisrovi/wos:v0.1.0-lite zsh -lc "wos fetch && wos hw scan"
# Image: 172.32 MB (2 layers) | Cold boot p50: 279.366 ms (N=30)
# /bin + /usr/local/bin entries: 116 | VmRSS wos-init: 544 KB
```

## Why This Architecture Matters
- **2-layer FROM scratch OCI image: 172.32 MB (75.40 MB gzip -9 rootfs, 0 libc.so* files)**
- **116 userland binaries/commands in /bin & /usr/local/bin: Zsh 5.9, BusyBox 1.37.0, Dropbear SSH, 15 Rust/Go CLI tools, wos-tui**
- **Rust PID 1 (wos-init, 544 KB VmRSS) emitting /run/wos/hardware.json via /sys before services start**
- **N=30 cold-boot parity: 279.366 ms median vs 275.139 ms on alpine:3.21 (within 1.6%)**

**Question for the community:** In your production containers, do you trade bare Alpine minimalism for pre-bundled static CLI tooling, or keep multi-stage musl builds strictly single-binary?

- GitHub: https://github.com/wisrovi/wOS
- Wisrovi Suite Portal: https://wos.wisrovi.dev & https://wisrovi.dev
- Zenodo DOI: https://doi.org/10.5281/zenodo.25715573

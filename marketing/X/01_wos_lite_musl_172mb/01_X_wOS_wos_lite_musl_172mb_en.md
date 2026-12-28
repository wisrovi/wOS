🧵 1/3 Most containers drag 400-900 MB of glibc/Python bloat. wOS Lite packs 116 userland tools (Zsh 5.9, 15 Rust/Go CLIs, wos-tui, Dropbear) into 2 FROM scratch musl layers—no Alpine/Debian base: 172.32 MB, 0 libc.so*.

[Attach chart: marketing/assets/charts/01_lite_footprints.png]

2/3 Rust PID 1 (wos-init, 544 KB VmRSS) scans /sys into /run/wos/hardware.json. 2 overlayfs layers + zero ld.so = 279.366 ms boot (vs 275.139 ms Alpine, N=30). Bare Alpine or pre-bundled static musl CLIs? Try: docker run --rm -it wisrovi/wos:v0.1.0-lite

[Attach chart: marketing/assets/charts/02_cold_boot_parity.png]

3/3 MIT · wOS · Suite Wisrovi (Wisrovi)
📦 docker run --rm -it wisrovi/wos:v0.1.0-lite
⭐ https://github.com/wisrovi/wOS
🌐 https://wos.wisrovi.dev · https://wisrovi.dev
📄 https://doi.org/10.5281/zenodo.25715573
🆔 https://orcid.org/0009-0005-0710-1861
#Rust #Linux #Containers #musl #WisroviSuite

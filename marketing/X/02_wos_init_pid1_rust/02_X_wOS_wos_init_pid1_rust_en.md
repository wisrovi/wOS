🧵 1/3 Replacing tini/bash FROM scratch (no Alpine/Debian base), wos-init is a 546.0 KB musl Rust PID 1 (544 KB VmRSS). Phase-1 wos_hw::scan_all() maps /sys into /run/wos/hardware.json (12,350 B) with 30s hotplug refresh.

[Attach chart: marketing/assets/charts/02_cold_boot_parity.png]

2/3 Reaps zombies & starts key-only Dropbear SSH (:2224, -s via WOS_SSH_PUBKEY) in 263.126 ms p50 (N=10). How do you handle pre-flight hardware checks? Try: docker run --rm wisrovi/wos:v0.1.0-lite

[Attach chart: marketing/assets/charts/01_lite_footprints.png]

3/3 MIT · wOS · Suite Wisrovi (Wisrovi)
📦 docker run --rm wisrovi/wos:v0.1.0-lite
⭐ https://github.com/wisrovi/wOS
🌐 https://wos.wisrovi.dev · https://wisrovi.dev
📄 https://doi.org/10.5281/zenodo.25715119
🆔 https://orcid.org/0009-0005-0710-1861
#Rust #Linux #PID1 #Containers #WisroviSuite

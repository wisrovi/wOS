Shell-script container entrypoints (tini/bash) leak zombie processes and know nothing about host GPUs or serial ports. wos-init is a 546.0 KB stripped static musl Rust PID 1 (544 KB VmRSS) that maps /sys before any service starts.

Replacing tini/bash directly FROM scratch without any Alpine or Debian base, wos-init (546.0 KB stripped static musl binary; 707.7 KB unstripped host release) executes Phase-1 discovery via wos_hw::scan_all() across Linux /sys, /proc, and /dev, persisting a 12,350 B /run/wos/hardware.json snapshot. In serve mode, it enforces key-only Dropbear SSH (:2224, -s) via WOS_SSH_PUBKEY, supervises child daemons, reaps zombies, and refreshes hardware snapshots every 30s to detect hotplugged USB/ESP32 devices.

Replacing tini/bash shell init with compiled Rust keeps resident memory at 544 KB VmRSS, executes wos-init + true in 35.532 ms median (N=30), and brings Dropbear SSH online in 263.126 ms median (194.706 ms min, N=10).

▸ 546.0 KB stripped static musl binary consuming 544 KB VmRSS in wOS Lite
▸ Phase-1 wos_hw::scan_all() writes 12,350 B /run/wos/hardware.json (30s hotplug refresh)
▸ Reaps zombies & enforces key-only Dropbear SSH (:2224, -s via WOS_SSH_PUBKEY)

Try & verify in 10 seconds:
# 1. Boot Rust PID 1 (wos-init) and inspect deterministic /run/wos/hardware.json
docker run --rm wisrovi/wos:v0.1.0-lite sh -c \
  'head -n 12 /run/wos/hardware.json && ps aux | head -n 5'
# [wos-init] booting wOS v0.1.0 (PID=1, arch=x86_64)
# [wos-init] hardware snapshot written to /run/wos/hardware.json

# 2. Verify stripped static musl binary size & live hardware scan
docker run --rm wisrovi/wos:v0.1.0-lite sh -c \
  'wc -c /usr/local/bin/wos-init && wos hw scan | head -n 6'
# 559096 /usr/local/bin/wos-init (546.0 KB) | VmRSS: 544 KB | SSH p50: 263.126 ms (N=10)

Swipe through the attached 7-slide A6 engineering guide (companion_en.pdf) for the architecture diagram, both N=30 benchmark charts, and full Wisrovi Suite references.

❓ How do your container entrypoints handle zombie reaping and pre-flight hardware checks before starting application workers?

Author: William Steve Rodriguez Villamizar (Wisrovi)
🔗 GitHub repo, Zenodo DOI, Wisrovi Suite portal & ORCID in the first comment and Slide 7 of the attached PDF.

#Rust #Linux #PID1 #Containers #WisroviSuite

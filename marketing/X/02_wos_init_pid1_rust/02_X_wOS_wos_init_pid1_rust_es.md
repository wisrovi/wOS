🧵 1/3 Sustituyendo tini/bash FROM scratch (sin base Alpine/Debian), wos-init es un PID 1 Rust musl de 546,0 KB (544 KB VmRSS). Phase-1 wos_hw::scan_all() mapea /sys en /run/wos/hardware.json (12.350 B) con refresco hotplug 30s.

[Adjuntar gráfico: marketing/assets/charts/02_cold_boot_parity.png]

2/3 Cosecha zombis y lanza Dropbear SSH solo con clave (:2224, -s vía WOS_SSH_PUBKEY) en 263,126 ms p50 (N=10). ¿Cómo validáis hardware al arrancar? Prueba: docker run --rm wisrovi/wos:v0.1.0-lite

[Adjuntar gráfico: marketing/assets/charts/01_lite_footprints.png]

3/3 MIT · wOS · Suite Wisrovi (Wisrovi)
📦 docker run --rm wisrovi/wos:v0.1.0-lite
⭐ https://github.com/wisrovi/wOS
🌐 https://wos.wisrovi.dev · https://wisrovi.dev
📄 https://doi.org/10.5281/zenodo.25715119
🆔 https://orcid.org/0009-0005-0710-1861
#Rust #Linux #PID1 #Contenedores #SuiteWisrovi

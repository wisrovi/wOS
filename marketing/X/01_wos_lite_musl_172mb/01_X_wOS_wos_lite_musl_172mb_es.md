🧵 1/3 Muchos contenedores arrastran 400-900 MB de glibc/Python. wOS Lite empaqueta 116 herramientas (Zsh 5.9, 15 CLIs Rust/Go, wos-tui, Dropbear) en 2 capas musl FROM scratch sin base Alpine/Debian: 172,32 MB, 0 libc.so*.

[Adjuntar gráfico: marketing/assets/charts/01_lite_footprints.png]

2/3 PID 1 Rust (wos-init, 544 KB VmRSS) escanea /sys en /run/wos/hardware.json. 2 capas overlayfs + cero ld.so = 279,366 ms (vs 275,139 ms Alpine, N=30). ¿Alpine puro o CLIs musl estáticas? Prueba: docker run --rm -it wisrovi/wos:v0.1.0-lite

[Adjuntar gráfico: marketing/assets/charts/02_cold_boot_parity.png]

3/3 MIT · wOS · Suite Wisrovi (Wisrovi)
📦 docker run --rm -it wisrovi/wos:v0.1.0-lite
⭐ https://github.com/wisrovi/wOS
🌐 https://wos.wisrovi.dev · https://wisrovi.dev
📄 https://doi.org/10.5281/zenodo.25715573
🆔 https://orcid.org/0009-0005-0710-1861
#Rust #Linux #Contenedores #musl #SuiteWisrovi

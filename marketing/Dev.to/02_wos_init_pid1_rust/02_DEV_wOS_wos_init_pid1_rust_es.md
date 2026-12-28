---
title: "PID 1 seguro en memoria con Rust: 544 KB VmRSS y telemetría hardware al arrancar"
published: false
tags: rust, linux, opensource, spanish
---

# PID 1 seguro en memoria con Rust: 544 KB VmRSS y telemetría hardware al arrancar

Los entrypoints en shell (tini/bash) dejan procesos zombis y desconocen las GPUs o puertos serie del host. wos-init es un PID 1 en Rust musl estático de 546,0 KB (544 KB VmRSS) que mapea /sys antes de arrancar servicios.

*Por William Steve Rodriguez Villamizar (Wisrovi) · https://orcid.org/0009-0005-0710-1861 · Suite Wisrovi*

![Latencia de Arranque en Frío p50 (ms, N=30)](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/02_cold_boot_parity.png)

## Arquitectura y Compromiso de Diseño
Sustituyendo tini/bash directamente FROM scratch sin ninguna base Alpine ni Debian, wos-init (binario musl estático de 546,0 KB; 707,7 KB release sin strip) realiza descubrimiento Fase 1 con wos_hw::scan_all() sobre /sys, /proc y /dev, guardando /run/wos/hardware.json (12.350 B). En modo serve impone Dropbear SSH solo con clave (:2224, -s) vía WOS_SSH_PUBKEY, supervisa daemons, cosecha zombis y refresca el snapshot cada 30 s para detectar dispositivos USB/ESP32 hotplug.

Sustituir tini/bash por Rust compilado mantiene la memoria residente en 544 KB VmRSS, ejecuta wos-init + true en 35,532 ms de mediana (N=30) y levanta Dropbear SSH en 263,126 ms de mediana (194,706 ms mín., N=10).

![Tamaños de Imagen OCI wOS (MB)](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/01_lite_footprints.png)

```bash
# 1. Arranca PID 1 en Rust (wos-init) e inspecciona /run/wos/hardware.json
docker run --rm wisrovi/wos:v0.1.0-lite sh -c \
  'head -n 12 /run/wos/hardware.json && ps aux | head -n 5'
# [wos-init] booting wOS v0.1.0 (PID=1, arch=x86_64)
# [wos-init] hardware snapshot written to /run/wos/hardware.json

# 2. Verifica el tamaño del binario musl estático y el escaneo hardware en vivo
docker run --rm wisrovi/wos:v0.1.0-lite sh -c \
  'wc -c /usr/local/bin/wos-init && wos hw scan | head -n 6'
# 559096 /usr/local/bin/wos-init (546,0 KB) | VmRSS: 544 KB | SSH p50: 263,126 ms (N=10)
```

## Por qué esta arquitectura marca la diferencia
- **Binario musl estático de 546,0 KB con solo 544 KB VmRSS en wOS Lite**
- **Phase-1 wos_hw::scan_all() escribe /run/wos/hardware.json (12.350 B, refresco hotplug 30 s)**
- **Cosecha zombis e impone Dropbear SSH solo con clave (:2224, -s vía WOS_SSH_PUBKEY)**
- **SSH operativo en 263,126 ms mediana (194,706 ms mín., N=10); init+true 35,532 ms (N=30)**

**Pregunta para la comunidad:** ¿Cómo gestionáis la cosecha de procesos zombis y la detección hardware previa en vuestros entrypoints de contenedores?

- GitHub: https://github.com/wisrovi/wOS
- Portal Suite Wisrovi: https://wos.wisrovi.dev y https://wisrovi.dev
- DOI Zenodo: https://doi.org/10.5281/zenodo.25715119

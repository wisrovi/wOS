# PID 1 seguro en memoria con Rust: 544 KB VmRSS y telemetría hardware al arrancar
## Inmersión Arquitectónica: Los entrypoints en shell (tini/bash) dejan procesos zombis y desconocen las GPUs o puertos serie del host. wos-init es un PID 1 en Rust musl estático de 546,0 KB (544 KB VmRSS) que mapea /sys antes de arrancar servicios.

*Por William Steve Rodriguez Villamizar (Wisrovi) · https://orcid.org/0009-0005-0710-1861 · Suite Wisrovi*

### 1. El Dilema Técnico
Usar tini o bash como PID 1 resuelve señales básicas, pero delega el inventario hardware y el control SSH a scripts frágiles en entornos musl mínimos sin base Alpine ni Debian.

Sustituir tini/bash por Rust compilado mantiene la memoria residente en 544 KB VmRSS, ejecuta wos-init + true en 35,532 ms de mediana (N=30) y levanta Dropbear SSH en 263,126 ms de mediana (194,706 ms mín., N=10).

![Latencia de Arranque en Frío p50 (ms, N=30)](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/02_cold_boot_parity.png)

### 2. Implementación Interna y Verificación en Vivo
Sustituyendo tini/bash directamente FROM scratch sin ninguna base Alpine ni Debian, wos-init (binario musl estático de 546,0 KB; 707,7 KB release sin strip) realiza descubrimiento Fase 1 con wos_hw::scan_all() sobre /sys, /proc y /dev, guardando /run/wos/hardware.json (12.350 B). En modo serve impone Dropbear SSH solo con clave (:2224, -s) vía WOS_SSH_PUBKEY, supervisa daemons, cosecha zombis y refresca el snapshot cada 30 s para detectar dispositivos USB/ESP32 hotplug.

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

![Tamaños de Imagen OCI wOS (MB)](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/01_lite_footprints.png)

### 3. Logros Clave de Ingeniería (Datos Reales N=30)
1. **Binario musl estático de 546,0 KB con solo 544 KB VmRSS en wOS Lite**
2. **Phase-1 wos_hw::scan_all() escribe /run/wos/hardware.json (12.350 B, refresco hotplug 30 s)**
3. **Cosecha zombis e impone Dropbear SSH solo con clave (:2224, -s vía WOS_SSH_PUBKEY)**

> **Pregunta Técnica Abierta:** ¿Cómo gestionáis la cosecha de procesos zombis y la detección hardware previa en vuestros entrypoints de contenedores?

---
*Pruébalo en 10s: `docker run --rm wisrovi/wos:v0.1.0-lite sh -c 'cat /run/wos/hardware.json'` · Explora [wisrovi/wOS](https://github.com/wisrovi/wOS) · Cita vía https://doi.org/10.5281/zenodo.25715119 · Suite Wisrovi: [wos.wisrovi.dev](https://wos.wisrovi.dev) · [wisrovi.dev](https://wisrovi.dev)*

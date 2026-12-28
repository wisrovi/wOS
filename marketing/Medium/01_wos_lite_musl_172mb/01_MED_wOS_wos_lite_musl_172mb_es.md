# Por qué construí un SO Linux FROM scratch en 2 capas y 172,32 MB (cero glibc, cero Python)
## Inmersión Arquitectónica: La mayoría de contenedores arrastran 400-900 MB de glibc/Python y scripts PID 1 en shell. wOS Lite empaqueta 116 binarios/comandos + PID 1 en Rust (544 KB VmRSS) en 2 capas FROM scratch (172,32 MB) e iguala a Alpine en 279,366 ms vs 275,139 ms.

*Por William Steve Rodriguez Villamizar (Wisrovi) · https://orcid.org/0009-0005-0710-1861 · Suite Wisrovi*

### 1. El Dilema Técnico
Las bases Debian/Ubuntu introducen deriva de ABI en glibc y CVEs opacos, mientras que Alpine puro (7,43 MB) solo trae BusyBox ash mínimo. En producción hace falta un espacio de usuario estático completo con herramientas Rust/Go (Zsh 5.9, bat, rg, eza, wos-tui, Dropbear SSH) sin perder el arranque en frío sub-300 ms de Alpine.

¿Por qué 172,32 MB frente a 7,43 MB de Alpine? Alpine es BusyBox ash desnudo; wOS Lite incluye 116 binarios/comandos en /bin y /usr/local/bin (Zsh 5.9 + 15 herramientas Rust/Go + wos-tui + Dropbear + PID 1 en Rust) pero iguala el arranque en frío de alpine:3.21 en un 1,6% (279,366 ms vs 275,139 ms mediana, N=30) gracias a 2 capas overlayfs y cero resolución dinámica ld.so.

![Tamaños de Imagen OCI wOS (MB)](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/01_lite_footprints.png)

### 2. Implementación Interna y Verificación en Vivo
La Etapa 1 (rust:1.85-bookworm) compila BusyBox 1.37.0, Dropbear 2024.86 (SSH solo con clave), Zsh 5.9, ncursesw 6.5 y Nano 8.3 con musl-gcc -Os -static, además de los crates Rust para x86_64-unknown-linux-musl (opt-level=z, lto=fat, panic=abort) y 15 herramientas estáticas Rust/Go. La Etapa 2 copia /rootfs sobre FROM scratch sin ninguna base Alpine ni Debian (2 capas OCI, 0 libc.so*, rootfs de 75,40 MB en gzip -9). Al arrancar, wos-init (binario musl estático de 546,0 KB, 544 KB VmRSS en ejecución) escanea /sys, /proc y /dev mediante wos_hw::scan_all() y escribe /run/wos/hardware.json (12,35 KB).

```bash
# 1. Arranca PID 1 en Rust (wos-init), genera /run/wos/hardware.json y verifica 0 glibc
docker run --rm wisrovi/wos:v0.1.0-lite sh -c \
  'head -n 8 /run/wos/hardware.json && find / -name "libc.so*" 2>/dev/null | wc -l'
# Log PID 1: 18 active drivers, 1 GPUs, 0 serial, 2 audio | libc.so*: 0

# 2. Inicia Zsh 5.9 interactivo y ejecuta telemetría nativa en Rust
docker run --rm -it wisrovi/wos:v0.1.0-lite zsh -lc "wos fetch && wos hw scan"
# Imagen: 172,32 MB (2 capas) | Arranque en frío p50: 279,366 ms (N=30)
# Entradas en /bin + /usr/local/bin: 116 | VmRSS wos-init: 544 KB
```

![Latencia de Arranque en Frío p50 (ms, N=30)](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/02_cold_boot_parity.png)

### 3. Logros Clave de Ingeniería (Datos Reales N=30)
1. **Imagen OCI FROM scratch de 2 capas: 172,32 MB (75,40 MB en gzip -9, 0 archivos libc.so*)**
2. **116 binarios/comandos en /bin y /usr/local/bin: Zsh 5.9, BusyBox 1.37.0, Dropbear SSH, 15 CLI Rust/Go, wos-tui**
3. **PID 1 en Rust (wos-init, 544 KB VmRSS) generando /run/wos/hardware.json vía /sys antes de los servicios**

> **Pregunta Técnica Abierta:** En vuestros contenedores de producción, ¿preferís la ligereza mínima de Alpine puro o empaquetar herramientas CLI estáticas musl listas para depurar sin glibc?

---
*Pruébalo en 10s: `docker run --rm -it wisrovi/wos:v0.1.0-lite zsh -lc "wos fetch && wos hw scan"` · Explora [wisrovi/wOS](https://github.com/wisrovi/wOS) · Cita vía https://doi.org/10.5281/zenodo.25715573 · Suite Wisrovi: [wos.wisrovi.dev](https://wos.wisrovi.dev) · [wisrovi.dev](https://wisrovi.dev)*

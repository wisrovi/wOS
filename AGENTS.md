# CONTEXTO DEL PROYECTO: wOS — Binary Universe Operating System (Built From Scratch)

## 1. Visión del Producto
- **Nombre comercial:** wOS (`0.1.0`)
- **Concepto:** Sistema operativo moderno construido **100% desde cero (`FROM scratch`)**, basado en núcleo Linux, sistema de arranque **PID 1 en Rust (`wos-init`)**, telemetría nativa de hardware (`wos-hw`), gestor de paquetes propio (`wos-pkg`), TUI nativa (`wos-tui`), navegador web propio (`wos-browser`), escritorio web/API embebido (`wos-desktop`) y entorno Python `3.15.3` integrado vía `PyO3` (`wos-sys`).
- **Autor:** William Steve Rodriguez Villamizar (Wisrovi) — `wisrovi.rodriguez@gmail.com` — https://wisrovi.dev

---

## 2. Las 3 Ediciones Oficiales y Regla de Paridad

| Edición | Dockerfile | Compose | Puerto SSH / Web | Stack Base |
| :--- | :--- | :--- | :--- | :--- |
| **wOS Desktop** | `docker/Dockerfile` | `docker-compose.yml` | SSH `:2222` · Web `:8899` | Rust + Python 3.15.3 (`PyO3`) + Zsh + 10 herramientas `wAgents` + Escritorio REA completo |
| **wOS Python 3.15** | `docker/Dockerfile.python` | `docker-compose.python.yml` | SSH `:2223` | Headless `glibc` + Python 3.15.3 (`PyO3`, `pip`, `pytest`, `wos_runtime`) + Zsh + 10 herramientas `wAgents` |
| **wOS Lite** | `docker/Dockerfile.lite` | `docker-compose.lite.yml` | SSH `:2224` | **100% estático `musl`** (`0% glibc`, `0% Python`) + BusyBox `1.37.0` + Dropbear + Zsh `5.9` estático + `nano`/`edit` + herramientas Rust `musl` |

### Regla Canónica de Paridad (`wos-lite` vs `wos-python`)
- **`wos-lite` y `wos-python` comparten exactamente la misma experiencia visual de terminal**: Zsh (`jonathan` + `zsh-autosuggestions` + `zsh-syntax-highlighting`), `wos-welcome.sh` (`wos fetch`), `wos-tui`, `wos`, `wos-pkg`, `wos-init` y utilidades TUI/CLI modernas.
- **Única diferencia funcional:** `wos-python` añade **Python 3.15.3** y sus dependencias (`glibc`, `pip`, `pytest`, `wos_sys`, `wos_runtime`) para ejecutar aplicaciones Python y microservicios protegidos con `wisrovi/wprotect`.

---

## 3. Workspace Rust (`crates/`)
1. `crates/wos-init`: PID 1 del sistema (`/proc`, `/sys`, `/dev`, `/tmp`, Dropbear SSH, `wos-desktop`).
2. `crates/wos-hw`: Detección nativa de CPU, RAM, GPU (`nvidia-smi` / PCIe), NICs, audio ALSA y placas ESP32 USB.
3. `crates/wos-cli`: Binario `wos` incluyendo `wos fetch` (MOTD estilo Ubuntu + `fastfetch`).
4. `crates/wos-tui`: Interfaz TUI en `ratatui = "=0.26.3"` + `crossterm = "=0.27.0"` (4 pestañas: `Hardware`, `App Center`, `Proyectos Wisrovi`, `Navegador`).
5. `crates/wos-pkg`: Gestor de paquetes propio con verificación `SHA-256` y catálogo (`wpokemon-kids`, `wagents-toolkit`, `brave-full`, `libreoffice-full`, etc.).
6. `crates/wos-browser`: Motor de navegador web propio en Rust.
7. `crates/wos-desktop`: Servidor HTTP/WebSocket embebido en `:8899` con `python/wos_runtime/static/index.html`.
8. `crates/wos-sys`: Bindings `PyO3` (`maturin`) para exponer `wos-hw` a Python 3.15.3.

---

## 4. Aplicaciones de Escritorio (Diseño REA en `:8899`)
Todas las aplicaciones de escritorio siguen un análisis **REA** (Reverse Engineering & Architectural Analysis) sobre referentes maduros:
- **Explorador de Archivos:** KDE Dolphin (Split View, Drag & Drop con `draggable="true"`, copiar/pegar).
- **Terminal:** GNOME Terminator (paneles divididos, `Ctrl+Shift+E/O/X`).
- **Navegador Web:** Brave (pestañas, renderizado web completo, pruebas sobre `wisrovi.dev`).
- **Calculadora:** Windows 11 Calculator.
- **Bloc de Notas:** Notepad++.
- **Suite Ofimática:** LibreOffice (`wOS Office`).
- **Acerca de / Configuración / Tienda / Lanzador:** Ubuntu About, Ubuntu Quick Settings (Wi-Fi/BLE), Ubuntu App Center, y wOS Start (tecla Windows/Super).

---

## 5. Repositorios y Flujo de Sincronización
- **Workspace de desarrollo:** `/home/wisrovi/Documents/wOS`
- **Repositorio espejo público GitHub:** `/home/wisrovi/Documents/w_libraries/wOS` (`origin git@github.com:wisrovi/wOS.git`, rama `main`).
- Tras cada cambio verificado:
  1. Ejecutar `cargo test`, reconstruir las ediciones afectadas y validar `scripts/verify_wos.sh`.
  2. Validar `:8899` en Chrome DevTools MCP (`0` errores en consola) si se tocó UI.
  3. Hacer commit en `/home/wisrovi/Documents/wOS`, sincronizar con `rsync` (excluyendo `.git`, `target`, `__pycache__`, `.pytest_cache`, `dist-iso`) hacia `/home/wisrovi/Documents/w_libraries/wOS`, y hacer `git commit` + `git push origin main`.

---

## 6. Reglas No Negociables
1. **Compilación Rust compatible con `rustc 1.85.1`:** mantener `ratatui = "=0.26.3"` y `crossterm = "=0.27.0"` fijados en `crates/wos-tui/Cargo.toml`.
2. **Pureza `musl` en `wos-lite`:** prohibido introducir `glibc` o Python en `docker/Dockerfile.lite`.
3. **Cero datos simulados en telemetría o pruebas:** `wos-hw` y `wos fetch` deben reportar hardware y procesos reales del host/contenedor.
4. **Cero regresiones:** validar siempre las 3 ediciones y medir tamaños reales (`docker images` y `rootfs.cpio.gz` con `gzip -9`).

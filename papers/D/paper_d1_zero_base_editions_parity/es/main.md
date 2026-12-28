# Ingeniería de Sistemas Operativos desde Cero: Paridad Arquitectónica y Escalado de Huella entre Ediciones Estática musl, Python 3.15 y Escritorio Web Embebido

**Autor:** William Steve Rodriguez Villamizar (wisrovi rodriguez)  
*AI Leader & Solutions Architect, wisrovi-suit* ([https://github.com/wisrovi/w-cli](https://github.com/wisrovi/w-cli))  
Badajoz, Extremadura, España  
wisrovi.rodriguez@gmail.com

---

## Resumen

Los contenedores Linux y las imágenes de dispositivos convencionales heredan capas de distribución como Ubuntu o Alpine, incorporando gestores de paquetes, bibliotecas C dinámicas y utilidades heredadas de espacio de usuario que amplían la superficie de ataque y oscurecen la procedencia de la compilación. Presentamos la arquitectura multiedición de **wOS**, un sistema operativo Linux compilado al 100 % `FROM scratch` a partir de fuentes originales en tres ediciones con paridad alineada: **wOS Lite** (`musl` estático, $0$ `glibc`, $0$ Python), **wOS Python 3.15** (`glibc` + Python 3.15.3 + `PyO3`) y **wOS Desktop** (que añade un escritorio web en Rust de binario único en el puerto `8899`). Las mediciones empíricas en un servidor Intel i7-9700F de 8 núcleos muestran que **wOS Lite** ocupa $172,32$ MB sin comprimir ($75,40$ MB de rootfs en `gzip -9`) y logra un arranque en frío mediano de $237,94$ ms ($N=30$), superando tanto a `alpine:3.21` ($340,72$ ms) como a `ubuntu:24.04` ($267,05$ ms) mientras preserva una ergonomía de terminal idéntica con `Zsh 5.9` y `wos-tui` en las tres ediciones.

**Palabras clave:** FROM scratch, musl, Rust, Python 3.15.3, Huella de Contenedor, Arranque en Frío, Sistemas Operativos, wOS

---

## 1. Introducción

Las cargas de trabajo modernas de IA, IoT en el borde y MLOps requieren espacios de usuario Linux predecibles que arranquen rápidamente, expongan herramientas de operador idénticas entre despliegues sin interfaz gráfica y con GUI, y eviten el exceso propio de las distribuciones. Los flujos de trabajo estándar con contenedores [1] suelen partir de imágenes base `ubuntu` o `alpine`, heredando repositorios externos y valores predeterminados de shell divergentes. Compilar directamente desde el código fuente original —como propuso Linux From Scratch [4]— elimina capas base ocultas, aunque las compilaciones manuales de LFS rara vez imponen una paridad funcional estricta entre objetivos estáticos `musl` [6], Python y escritorio web.

**wOS** resuelve esta brecha organizando tres ediciones `FROM scratch` en torno a un único espacio de trabajo en Rust [2, 3] (`wos-init`, `wos-hw`, `wos-cli`, `wos-tui`, `wos-pkg`, `wos-browser`, `wos-desktop` y `wos-sys`) y una regla canónica de paridad: **wOS Lite** y **wOS Python 3.15** ofrecen una ergonomía idéntica en `Zsh 5.9` (`jonathan`), `wos fetch` y CLI/TUI en Rust, diferenciándose estrictamente por la inclusión de `Python 3.15.3` y `glibc`.

**Justificación del Track (D — Desarrollo):** Este artículo pertenece al track de **Desarrollo (D)** porque su contribución principal es ingeniería de sistemas reproducible: compilar una distribución Linux multiedición desde fuentes originales, imponer restricciones de pureza binaria (`0` `glibc` en Lite) y cuantificar huellas reales de imagen, latencia de arranque en frío y ablaciones por directorio.

Respondemos tres preguntas empíricas:

- **RQ1 (Escalado de Huella):** ¿Cómo escalan los tamaños de imagen Docker sin comprimir y los archivos rootfs en `gzip -9` entre `Lite`, `Python 3.15` y `Desktop` respecto a `alpine:3.21` y `ubuntu:24.04`?
- **RQ2 (Latencia de Arranque en Frío):** ¿Cuál es la distribución de latencia de arranque en frío ($N=30$) de cada edición de **wOS** en comparación con las imágenes base estándar?
- **RQ3 (Pureza y Ablación por Capas):** ¿Mantiene **wOS Lite** una pureza estricta de `0` `glibc` / `0` Python, y cuánto almacenamiento aporta cada capa de directorio?

---

## 2. Trabajo Relacionado

La contenerización [1] popularizó los sistemas de archivos raíz en capas, mientras que los unikernels [5] demostraron que eliminar capas de sistema operativo de propósito general reduce drásticamente la latencia de arranque. Linux From Scratch [4] documenta la compilación manual desde fuentes originales, y `musl libc` [6] permite binarios estáticos compactos sin la sobrecarga de NSS/locales de `glibc`. A diferencia de imágenes mínimas de un solo objetivo como `alpine:3.21`, **wOS** proporciona un continuo de tres niveles que comparte una única base de código en Rust y una experiencia de terminal idéntica.

---

## 3. Arquitectura Propuesta y Reglas de Paridad

Cada edición de **wOS** parte de una capa `scratch` vacía y se construye mediante un Dockerfile dedicado: `docker/Dockerfile.lite` (SSH `:2224`), `docker/Dockerfile.python` (SSH `:2223`) y `docker/Dockerfile` (SSH `:2222` + Escritorio Web `:8899`). La Tabla I resume la matriz arquitectónica.

**Tabla I: Ediciones Oficiales de wOS y Matriz de Paridad** (`tab:editions`)

| Edición | Runtime C | Python 3.15.3 | Zsh + wos-tui | Puertos |
| :--- | :---: | :---: | :---: | :---: |
| **wOS Lite** | `musl` estático | No ($0\,\%$) | Sí | SSH `:2224` |
| **wOS Python 3.15** | `glibc` | Sí (`PyO3`) | Sí | SSH `:2223` |
| **wOS Desktop** | `glibc` | Sí (`PyO3`) | Sí + GUI | SSH `:2222`, `:8899` |

**Listado 1:** Sonda automatizada de pureza y directorios ejecutada por edición.

```bash
GLIBC=$(find / -name 'libc.so*' 2>/dev/null | wc -l)
PY=$(command -v python3 >/dev/null 2>&1 && python3 --version || echo none)
ZSH=$(command -v zsh >/dev/null 2>&1 && zsh --version || echo none)
WOS_BINS=$(ls -1 /usr/local/bin/wos* 2>/dev/null | wc -l)
```

**Listado 2:** Ensamblado desde cero `FROM scratch` en `docker/Dockerfile.lite`.

```dockerfile
FROM scratch
COPY --from=musl-builder /out/ /
COPY --from=rust-builder /build/target/x86_64-unknown-linux-musl/release/wos-init /usr/local/bin/wos-init
ENTRYPOINT ["/usr/local/bin/wos-init"]
CMD ["serve"]
```

### 3.1 Regla de Paridad de Terminal (`Lite` frente a `Python 3.15`)

Ambas ediciones sin interfaz gráfica comparten el mismo shell `Zsh 5.9` (`jonathan`), el banner MOTD `wos-welcome.sh`, `wos-tui` (`ratatui`) y herramientas estáticas de espacio de usuario en Rust/Go (`eza`, `bat`, `btm`, `duf`, `dust`, `rg`, `jaq`, `gping`, `fzf`, `broot`, `zellij`, `gitui`, `xh`). **wOS Lite** logra esto con `FROM scratch` + binarios estáticos `musl` y `nano` con alias `edit`, mientras que **wOS Python 3.15** añade `glibc`, `Python 3.15.3`, `wos_sys` y `wos_runtime` sin alterar la memoria muscular del operador. En todo el espacio de trabajo de ocho crates en Rust, `wos-init`, `wos-hw`, `wos-cli`, `wos-tui`, `wos-pkg` y `wos-browser` se compilan tanto para `musl` como para `glibc`, mientras que `wos-sys` (`PyO3`) se añade en **Python 3.15** y `wos-desktop` (`:8899`) es exclusivo de **Desktop**. La Figura 4 (`fig:desktop_live`) muestra la edición completa **wOS Desktop** ejecutándose de forma nativa en el puerto `8899`.

![Entorno en vivo de wOS Desktop (:8899) con dock SVG personalizado y barra de telemetría.](figures/fig4_desktop_live.pdf)  
**Figura 4 (`fig:desktop_live`):** Entorno en vivo de **wOS Desktop** (`:8899`) con dock SVG personalizado y barra de telemetría.

---

## 4. Configuración Experimental

Todas las mediciones se recopilaron mediante `evidencias/run_all.sh` en el equipo registrado en `evidencias/environment.json`: Linux `7.0.0-42-generic` (`x86_64`), Intel Core i7-9700F (8 núcleos, $32$ GB de RAM), Docker `29.1.3`, `rustc 1.88.0` y **wOS** commit `075d7b3`. Para **RQ1**, inspeccionamos los tamaños con `docker image inspect` y medimos los archivos rootfs comprimidos mediante `docker export | gzip -9 | wc -c`. Para **RQ2**, ejecutamos $N=30$ invocaciones en frío de `docker run --rm --entrypoint sh <tag> -c true` por imagen. Para **RQ3**, sondeamos contenedores en ejecución en busca de `libc.so*`, Python, Zsh, binarios `wos*` y uso de disco por directorio (`du -sk`). Además, todas las ediciones cumplen con la suite de verificación continua del repositorio (`scripts/verify_wos.sh`), que valida la disponibilidad de SSH, shell y entorno de ejecución.

---

## 5. Resultados y Discusión

### 5.1 RQ1: Escalado de Huella entre Ediciones y Líneas Base

La Tabla II (`tab:footprint`) y la Figura 1 (`fig:footprint`) presentan los tamaños exactos de imagen y rootfs comprimido. **wOS Lite** empaqueta una CLI/TUI completa en Rust, Zsh 5.9, BusyBox y Dropbear SSH en $172,32$ MB sin comprimir ($75,40$ MB en `gzip -9`). Añadir Python 3.15.3 y `glibc` en **wOS Python 3.15** incrementa el rootfs comprimido en solo $30,69$ MB ($+40,7\,\%$, hasta $106,09$ MB), mientras que **wOS Desktop** alcanza $398,65$ MB comprimidos ($852,54$ MB en Docker) debido a los recursos de escritorio embebidos y herramientas GUI.

**Tabla II: Huella de Imagen Medida frente a Líneas Base Externas** (`tab:footprint`)

| Imagen | Docker (MB) | RootFS gz (MB) | GLIBC | Python |
| :--- | ---: | ---: | ---: | ---: |
| `alpine:3.21` | 7,43 | 3,33 | 0 | Ninguno |
| `ubuntu:24.04` | 74,59 | 28,45 | 1 | Ninguno |
| **wOS Lite** | **172,32** | **75,40** | **0** | **Ninguno** |
| **wOS Python 3.15** | **248,44** | **106,09** | 1 | `3.15.3` |
| **wOS Desktop** | **852,54** | **398,65** | 1 | `3.15.3` |

![Tamaño de imagen Docker sin comprimir frente a archivo rootfs en gzip -9.](figures/fig1_footprint.pdf)  
**Figura 1 (`fig:footprint`):** Tamaño de imagen Docker sin comprimir frente a archivo rootfs en `gzip -9`.

### 5.2 RQ2: Latencia de Arranque en Frío ($N=30$)

Como muestran la Tabla III (`tab:coldstart`) y la Figura 2 (`fig:coldstart`), **wOS Lite** logra un arranque en frío mediano de $237,94$ ms ($p_{95}=276,67$ ms, $\sigma=17,75$ ms), y **wOS Python 3.15** le sigue de cerca con $244,40$ ms ($p_{95}=285,65$ ms). Ambas ediciones sin interfaz gráfica de **wOS** arrancan más rápido y con menor varianza que `ubuntu:24.04` ($267,05$ ms, $\sigma=41,94$ ms) y `alpine:3.21` ($340,72$ ms, $\sigma=44,03$ ms) en el mismo equipo, mientras que **wOS Desktop** promedia $351,64$ ms ($p_{50}=350,33$ ms). Esta ventaja de $30,2\%$ en el arranque en frío de **wOS Lite** sobre `alpine:3.21` proviene de capas mínimas de metadatos overlayfs (dos capas compactas) y del enlazado estático con `musl`, que evita la resolución de símbolos del cargador dinámico durante el inicio del proceso.

**Tabla III: Distribución de Latencia de Arranque en Frío ($N=30$, ms)** (`tab:coldstart`)

| Imagen | Mín | Media | Desv. | $p_{50}$ | $p_{95}$ | $p_{99}$ |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **wOS Lite** | 218,90 | 241,89 | 17,75 | **237,94** | 276,67 | 286,66 |
| **wOS Python 3.15** | 220,77 | 247,79 | 17,73 | **244,40** | 285,65 | 286,88 |
| `ubuntu:24.04` | 217,77 | 272,67 | 41,94 | 267,05 | 326,99 | 402,27 |
| `alpine:3.21` | 257,80 | 341,88 | 44,03 | 340,72 | 401,95 | 430,20 |
| **wOS Desktop** | 267,26 | 351,64 | 50,18 | 350,33 | 441,05 | 451,13 |

![Diagramas de caja de latencia de arranque en frío en N=30 invocaciones de docker run.](figures/fig2_coldstart.pdf)  
**Figura 2 (`fig:coldstart`):** Diagramas de caja de latencia de arranque en frío en $N=30$ invocaciones de `docker run`.

### 5.3 RQ3: Verificación de Pureza y Ablación Capa por Capa

**wOS Lite** superó la verificación de pureza con `GLIBC=0`, `PY=none`, `ZSH=zsh 5.9` y `WOS_BINS=4`, mientras que **wOS Python 3.15** y **wOS Desktop** reportaron `Python 3.15.3` y `GLIBC=1` (con `WOS_BINS=6` en Desktop). La Tabla IV (`tab:ablation`) y la Figura 3 (`fig:ablation`) cuantifican el crecimiento exacto de la huella a nivel de directorio en las tres ediciones de **wOS**.

**Tabla IV: Ablación de Huella por Directorio en las Ediciones de wOS** (`tab:ablation`)

| Edición | `/usr/local` | `/bin+/usr/bin+/sbin` | `/opt/wos` | Binarios `wos*` |
| :--- | ---: | ---: | ---: | ---: |
| **wOS Lite** | 160,48 MB | 4,50 MB | 44 KB | 4 |
| **wOS Python 3.15** | 197,15 MB | 13,04 MB | 424 KB | 4 |
| **wOS Desktop** | 259,59 MB | 23,84 MB | 1 260 KB | 6 |

![Ablación de huella a nivel de directorio en las tres ediciones de wOS.](figures/fig3_ablation.pdf)  
**Figura 3 (`fig:ablation`):** Ablación de huella a nivel de directorio en las tres ediciones de **wOS**.

### 5.4 Modos de Fallo y Amenazas a la Validez

**Modos de Fallo:** En **wOS Lite**, intentar invocar `python3` o binarios enlazados dinámicamente con `glibc` falla de forma determinista porque ninguno de los dos entornos de ejecución existe, preservando el aislamiento estático estricto. De forma similar, ejecutar las ediciones sin interfaz gráfica (**Lite** o **Python 3.15**) sin `wos-desktop` garantiza que el puerto `8899` permanezca cerrado, reduciendo la superficie de ataque de red únicamente a Dropbear SSH mientras se preservan flujos de trabajo de operador idénticos en `Zsh 5.9`. **Validez Interna:** La planificación del demonio Docker en el anfitrión introduce una fluctuación de $\pm 17$–$50$ ms entre las $N=30$ ejecuciones; reportar $p_{50}$, $p_{95}$ y $p_{99}$ evita el enmascaramiento de valores atípicos. **Validez Externa:** Las mediciones reflejan Linux `x86_64`; los objetivos ARM64 requieren compilación cruzada del espacio de trabajo Rust. **Validez de Constructo:** `rootfs_gz_mb` mide el sistema de archivos del contenedor comprimido mediante `gzip -9`, excluyendo los $\approx 17$ MB del núcleo Linux y la etapa GRUB necesarios para el arranque ISO en hardware físico.

---

## 6. Disponibilidad de Datos y Código

Todos los Dockerfiles, crates de Rust y el arnés de reproducibilidad de 1 comando (`evidencias/run_all.sh`, `bench_paper_d1.json`, `environment.json`) están disponibles bajo licencia MIT en [https://github.com/wisrovi/wOS](https://github.com/wisrovi/wOS).

---

## 7. Impacto Amplio y Ética

Eliminar las capas base opacas de las distribuciones mejora la auditabilidad de la cadena de suministro de software para despliegues de IA en el borde e IoT industrial, permitiendo a los operadores verificar cada binario compilado desde las fuentes originales.

---

## 8. Conclusión y Trabajo Futuro

Demostramos que **wOS** alcanza paridad completa de terminal en tres ediciones `FROM scratch` manteniendo a **wOS Lite** en $75,40$ MB comprimidos con $0$ dependencias de `glibc` y un arranque en frío mediano de $237,94$ ms. Añadir `Python 3.15.3` y `PyO3` (`wos_sys`) en **wOS Python 3.15** agrega solo $30,69$ MB al rootfs comprimido ($106,09$ MB en total) preservando un arranque mediano de $244,40$ ms, y **wOS Desktop** escala limpiamente hasta un entorno web completo de binario único en el puerto `8899` sin abandonar el flujo de trabajo subyacente del operador en `Zsh 5.9`.

Este diseño de tres niveles permite a los equipos estandarizar sobre una única base de código en Rust y una única interfaz de terminal de memoria muscular en pasarelas IoT con recursos limitados, trabajadores GPU MLOps sin interfaz gráfica y estaciones de trabajo interactivas para desarrolladores. El trabajo futuro extenderá las compilaciones multiarquitectura automatizadas a placas de borde `aarch64`, medirá los tiempos completos de arranque ISO en hardware físico bajo QEMU/UEFI con `baremetal/build_iso.sh` y evaluará la sobrecarga de descifrado de modelos en memoria de `wprotect` en **wOS Python 3.15**.

---

## Agradecimientos

Este trabajo forma parte del esfuerzo de ingeniería del sistema operativo **wOS** Binary Universe dentro del ecosistema `wisrovi-suit`.

---

## Referencias

- [1] `merkel2014docker`: Dirk Merkel, "Docker: Lightweight Linux Containers for Consistent Development and Deployment," *Linux Journal*, vol. 2014, no. 239, p. 2, 2014.
- [2] `klabnik2023rust`: Steve Klabnik and Carol Nichols, *The Rust Programming Language*, 2nd ed., No Starch Press, 2023, ISBN 978-1718503106.
- [3] `matsakis2014rust`: Nicholas D. Matsakis and Felix S. Klock II, "The Rust Language," *ACM SIGAda Ada Letters*, vol. 34, no. 3, pp. 103–104, 2014, doi: 10.1145/2692956.2663188.
- [4] `beekmans2016lfs`: Gerard Beekmans, *Linux From Scratch*, Linux From Scratch Project, 2016.
- [5] `manco2017unikernels`: Filipe Manco, Costin Lupu, Florian Schmidt, Jose Mendes, Simon Kuenzer, Sumit Sati, Kenichi Yasukata, Costin Raiciu, and Felipe Huici, "My VM is Lighter (and Safer) than Your Container," in *Proc. 26th Symposium on Operating Systems Principles (SOSP)*, pp. 218–233, 2017, doi: 10.1145/3132747.3132763.
- [6] `felker2015musl`: Rich Felker, "musl libc: A Lightweight, Fast, Simple, Free C Standard Library," *Linux Journal*, 2015.

# Compilación Reproducible desde Fuentes Upstream para Linux Minimalista: Pipelines Multietapa Estáticos musl frente a glibc en wOS

**Autor:** William Steve Rodriguez Villamizar  
**Afiliación:** wisrovi-suit, Badajoz, Extremadura, España  
**Correo:** `wisrovi.rodriguez@gmail.com`

---

## Resumen

Las distribuciones Linux contenerizadas estándar heredan habitualmente capas base opacas (`ubuntu`, `debian` o `alpine`), acoplando la huella en ejecución y la superficie de la cadena de suministro a mantenedores externos. Este artículo documenta la arquitectura de construcción multietapa `FROM scratch` de `wOS` en sus tres pipelines canónicos de contenedor: `Dockerfile.lite` (215 líneas), `Dockerfile.python` (279 líneas) y `Dockerfile` (255 líneas). Al compilar demonios de sistema en Rust y utilidades de espacio de usuario desde código fuente dentro de etapas deterministas `rust:1.85-bookworm` y exportar únicamente artefactos depurados hacia imágenes de ejecución `FROM scratch` de 2 capas, `wOS` alcanza huellas predecibles de `172,32 MB` (`v0.1.0-lite`, 116 binarios), `248,44 MB` (`v0.1.0-python3.15`, Python 3.15.3) y `852,54 MB` (`v0.1.0-desktop`). Medido sobre $N=30$ arranques en frío en Docker, `wos-lite` (`279,366 ms` de mediana) y `wos-python3.15` (`279,548 ms` de mediana) arrancan a menos de `4,4 ms` de `alpine:3.21` (`275,139 ms` de mediana) ejecutando inicialización de hardware nativa en Rust como PID 1.

**Palabras clave:** FROM scratch, musl libc, glibc, Docker multietapa, Compilación cruzada, Sistemas en Rust, wOS.

---

## 1. Introducción

La mayoría de las aplicaciones contenerizadas dependen de imágenes de distribución preconstruidas cuyos gestores de paquetes, bibliotecas compartidas y archivos de configuración acumulan superficie de ataque innecesaria y deriva no determinista [1]. Construir un sistema operativo desde `FROM scratch` [2] elimina las capas heredadas de distribución, pero exige una orquestación estricta de la cadena de herramientas para conciliar utilidades estáticas con `musl` [3] frente a ecosistemas enlazados dinámicamente con `glibc` (como extensiones de Python 3.15 y entornos de escritorio).

En `wOS` [4], las tres ediciones—Lite, Python y Desktop—se generan a partir de Dockerfiles multietapa autónomos basados en constructores `rust:1.85-bookworm` que culminan en etapas de ejecución `FROM scratch`. Este artículo detalla el diseño de ingeniería, el tamaño de los artefactos y el comportamiento en arranque en frío de dichos pipelines.

### 1.1 Justificación de la Vía: Desarrollo (D)

Este trabajo pertenece estrictamente a la vía de **Desarrollo (D)** porque su contribución principal es una implementación reproducible de ingeniería de sistemas y pipelines de construcción (`docker/Dockerfile.lite`, `Dockerfile.python` y `Dockerfile`), en lugar de proponer nueva teoría de compiladores o abstracciones novedosas de núcleo. Todas las mediciones reportadas validan las huellas concretas, las características de enlazado ELF y la paridad de arranque en frío de los artefactos `FROM scratch`.

---

## 2. Trabajos Relacionados

Merkel [1] introdujo los contenedores Linux por capas como mecanismo ligero de aislamiento de procesos, mientras que la especificación OCI [2] estandarizó las capas tar del sistema de archivos raíz sin requerir una imagen base de sistema operativo. Los unikernels [5] minimizan el tamaño enlazando las aplicaciones directamente con bibliotecas del núcleo, mientras que `wOS` preserva la compatibilidad estándar de llamadas al sistema Linux entre binarios `musl` [3] y `glibc` dentro de contenedores `FROM scratch` de 2 capas. Matsakis y Klock [6] consolidaron Rust como lenguaje de sistemas seguro en memoria idóneo para demonios de sistema operativo estáticos y de bajo consumo.

---

## 3. Arquitectura del Pipeline Multietapa

Cada edición en `wOS/docker/` sigue un patrón estricto de dos etapas: una etapa constructora (`FROM rust:1.85-bookworm`) seguida de un sistema de archivos raíz vacío (`FROM scratch`), verificado en la Tabla 1.

**Tabla 1: Estructura Multietapa `FROM scratch` de los Dockerfiles en `wOS`.**

| Dockerfile | Líneas | RUNs | Destino (`FROM scratch`) | Puerto |
| --- | ---: | ---: | --- | ---: |
| `Dockerfile.lite` | 215 | 10 | `wos-lite-runtime` | 2224 |
| `Dockerfile.python` | 279 | 15 | `wos-python-runtime` | 2223 |
| `Dockerfile` | 255 | 18 | `wos-runtime` | 8080 |

El Listado 1 ilustra la frontera entre constructor y `scratch` compartida por los tres Dockerfiles (`COPY --from=<builder> /rootfs /`), garantizando que ningún compilador de construcción (`gcc`, `cargo`, cabeceras) se filtre a la imagen de ejecución. En las tres etapas finales, el directorio de trabajo se fija en `/opt/wos`, `WOS_VERSION` toma el valor `"0.1.0"` y la ejecución entra directamente por `ENTRYPOINT ["/usr/local/bin/wos-init"]` con argumento por defecto `CMD ["serve"]`.

**Listado 1: Patrón verificado de etapa constructor a `scratch` en `wOS/docker/`.**
```dockerfile
FROM rust:1.85-bookworm AS wos-lite-builder
# ... compile workspace binaries & rootfs ...
FROM scratch AS wos-lite-runtime
COPY --from=wos-lite-builder /rootfs /
WORKDIR /opt/wos
ENTRYPOINT ["/usr/local/bin/wos-init"]
CMD ["serve"]
```

### 3.1 Segregación de Artefactos Constructor-Ejecución

En `Dockerfile.python` y `Dockerfile`, la etapa constructora `rust:1.85-bookworm` configura `LD_LIBRARY_PATH="/usr/local/lib"` y `PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1` para que los crates de Rust compilados con `PyO3` resuelvan limpiamente el entorno compartido Python 3.15.3 empaquetado sin depender de paquetes del anfitrión. Por el contrario, `Dockerfile.lite` omite las capas de Python 3.15.3 y escritorio, exportando un rootfs autónomo con 116 binarios y preservando idéntica semántica de inicialización PID 1 en `wos-init`.

### 3.2 Orquestación Estática `musl` frente a Dinámica `glibc`

Para eliminar dependencias dinámicas en la edición Lite, `Dockerfile.lite` instala `musl-tools` y registra el objetivo Rust `x86_64-unknown-linux-musl`. Los componentes C de espacio de usuario se compilan desde fuente con `CC=musl-gcc`, optimización de tamaño (`-Os`) y enlazado estático (`LDFLAGS="-static"`): BusyBox 1.37.0, Dropbear 2024.86 (`dropbearmulti`), `ncursesw` 6.5, Zsh 5.9 y Nano 8.3 (Tabla 2). Los crates centrales del espacio de trabajo Rust (`wos-hw`, `wos-pkg`, `wos-cli`, `wos-init`, `wos-browser` y `wos-tui`) se prueban y compilan para `x86_64-unknown-linux-musl`, junto con utilidades CLI/TUI estáticas `musl` (`zellij` 0.46.2, `bat` 0.27.0, `ripgrep` 14.1.1, `fd` 10.5.2, `zoxide` 0.11.0, `bottom` 0.16.1, `dust` 1.2.8, `xh` 0.26.3, `eza` 0.23.5, `broot`, `jaq` 3.2.0 y `gping` 1.21.0) antes de copiar `/rootfs` a `FROM scratch`.

**Tabla 2: Componentes Estáticos `musl` Compilados desde Fuente en `Dockerfile.lite`.**

| Componente | Versión | Toolchain / Banderas |
| --- | --- | --- |
| BusyBox | 1.37.0 | `CC=musl-gcc`, `EXTRA_CFLAGS="-Os"` |
| Dropbear | 2024.86 | `CC=musl-gcc`, `CFLAGS="-Os"`, `--disable-zlib` |
| `ncursesw` | 6.5 | `CC=musl-gcc`, `CFLAGS="-Os"` |
| Zsh | 5.9 | `CC=musl-gcc`, `LDFLAGS="-static"` |
| Nano | 8.3 | `CC=musl-gcc`, `LDFLAGS="-static"` |
| Crates `wOS` | 0.1.0 | `cargo build --release --target ...musl` |

En contraste, `Dockerfile.python` compila Python 3.15.3 directamente desde el código oficial de `python.org` (`Python-3.15.3.tar.xz`) mediante `./configure --prefix=/usr/local --enable-shared --with-ensurepip=install` y `make -j"$(nproc)"` junto a BusyBox, Zsh y Dropbear enlazados con `glibc` (`dropbear`, `dbclient`, `dropbearkey`, `scp`). Habilitar `--enable-shared` genera `libpython3.15.so` bajo `/usr/local/lib`, lo que explica tanto el incremento de `76,12 MB` desde `v0.1.0-lite` (`172,32 MB`) hasta `v0.1.0-python3.15` (`248,44 MB`) como la necesidad de `LD_LIBRARY_PATH="/usr/local/lib"` en la etapa constructora.

---

## 4. Configuración Experimental

Todas las mediciones se recolectaron en un anfitrión `x86_64` con núcleo Linux `7.0.0-42-generic` (`glibc 2.39`), `rustc 1.88.0` y `Docker 29.1.3` sobre las imágenes OCI construidas localmente (`wisrovi/wos:v0.1.0-lite`, `v0.1.0-python3.15`, `v0.1.0-desktop` y `alpine:3.21`) y binarios Cargo en modo release en el commit git `03489b3`. Los tamaños e índices de capas se consultaron con `docker image inspect`; el enlazado ELF se verificó con `file -b`; y la latencia de arranque en frío se midió en $N=30$ ejecuciones secuenciales de `docker run --rm` mediante `time.perf_counter()`. Las salidas brutas se archivan en `evidencias/bench_paper_d5.json`.

---

## 5. Resultados Empíricos

### 5.1 Huellas de Imagen y Densidad de Capas

La Tabla 3 y la Fig. 1 resumen los tamaños exactos en bytes y el número de capas de las tres ediciones de `wOS` frente a `alpine:3.21`. Cada imagen `wOS` compila exactamente en 2 capas OCI sobre `amd64`.

**Tabla 3: Huellas de Imagen OCI y Número de Capas (`amd64`).**

| Etiqueta de Imagen | Tamaño (Bytes) | Tamaño (MB) | Capas |
| --- | ---: | ---: | ---: |
| `alpine:3.21` | 7.794.615 | 7,43 | 1 |
| `wisrovi/wos:v0.1.0-lite` | 180.695.562 | 172,32 | 2 |
| `wisrovi/wos:v0.1.0-python3.15` | 260.508.222 | 248,44 | 2 |
| `wisrovi/wos:v0.1.0-desktop` | 893.952.095 | 852,54 | 2 |

![Figura 1: Comparación de huella de imagen OCI entre alpine:3.21 y las tres ediciones FROM scratch de wOS.](figures/fig1_image_footprints.pdf)

### 5.2 Tamaño de Binarios Nativos Rust en Modo Release

La Tabla 4 y la Fig. 2 reportan los tamaños ELF exactos en modo release de los seis ejecutables Rust en `wOS/target/release/`. Todos los binarios release del anfitrión compilan como ejecutables ELF 64-bit LSB PIE (`x86-64`, `SYSV`, enlazados dinámicamente mediante `/lib64/ld-linux-x86-64.so.2` para `GNU/Linux 3.2.0`, sin depurar en el anfitrión), abarcando desde `551,5 KB` (`wos-browser`) hasta `1.888,6 KB` (`wos-desktop`). Dentro de las sondas de contenedor `lite` y `python`, la salida `sh: ldd: not found` confirma que no se incluye ninguna herramienta de inspección de enlazador dinámico en el rootfs de ejecución.

**Tabla 4: Tamaño de Binarios ELF Release en Anfitrión (`wOS/target/release/`).**

| Binario | Tamaño (Bytes) | Tamaño (KB) | BuildID[sha1] (Prefijo) |
| --- | ---: | ---: | --- |
| `wos-browser` | 564.784 | 551,5 | `4ab3f904117f` |
| `wos-init` | 724.672 | 707,7 | `1ae2cb900cc3` |
| `wos-pkg` | 727.272 | 710,2 | `6773850bb2a7` |
| `wos-cli` | 841.816 | 822,1 | `1288e9dab9e7` |
| `wos-tui` | 1.384.336 | 1.351,9 | `c6c5215a436c` |
| `wos-desktop` | 1.933.936 | 1.888,6 | `20df8b75126c` |

![Figura 2: Huellas de binarios compilados en modo release para los seis crates principales de wOS.](figures/fig3_rust_binaries.pdf)

### 5.3 Paridad de Arranque en Frío ($N=30$)

La Tabla 5 y la Fig. 3 comparan la latencia de arranque en frío sobre $N=30$ ejecuciones. A pesar de ejecutar el descubrimiento de hardware de `wos-init` como PID 1 (`18 active drivers, 1 GPUs, 0 serial, 2 audio`) en cada arranque, `v0.1.0-lite` (`279,366 ms` p50, `324,999 ms` p95) y `v0.1.0-python3.15` (`279,548 ms` p50, `327,997 ms` p95) igualan a `alpine:3.21` (`275,139 ms` p50, `305,735 ms` p95) dentro de un margen del `1,6%` en la mediana.

**Tabla 5: Latencia de Arranque en Frío de Contenedores ($N=30$, ms).**

| Contenedor | Mín | Media | Desv. | p50 | p99 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `alpine:3.21` | 249,988 | 278,321 | 18,803 | 275,139 | 330,545 |
| `wos-lite` | 248,786 | 285,827 | 21,968 | 279,366 | 328,284 |
| `wos-python3.15` | 252,584 | 286,009 | 31,247 | 279,548 | 418,976 |

![Figura 3: Latencia de cola en arranque en frío (p50, p95, p99) entre alpine:3.21, wos-lite y wos-python3.15 (N=30).](figures/fig2_cold_boot_tails.pdf)

### 5.4 Verificación del Rootfs en Ejecución y Sondas

El Listado 2 reproduce las salidas exactas de las sondas de contenedor capturadas en `evidencias/bench_paper_d5.json`. Al arrancar, `wos-init` se ejecuta como PID 1 en `x86_64`, enumera 18 controladores activos (1 GPU, 0 serie, 2 audio) y escribe `/run/wos/hardware.json`. En `v0.1.0-lite`, el rootfs incluye 116 binarios de espacio de usuario, mientras que `v0.1.0-python3.15` expone `Python 3.15.3`; ambos devuelven `sh: ldd: not found`, verificando que las utilidades de compilación quedan excluidas de las capas finales `FROM scratch`.

**Listado 2: Salidas capturadas de sondas de contenedor para `lite` y `python` (`evidencias/bench_paper_d5.json`).**
```text
# wisrovi/wos:v0.1.0-lite
[wos-init] booting wOS v0.1.0 (PID=1, arch=x86_64)
[wos-init] hardware snapshot written to /run/wos/hardware.json (18 active drivers, 1 GPUs, 0 serial, 2 audio)
116
sh: ldd: not found
# wisrovi/wos:v0.1.0-python3.15
[wos-init] booting wOS v0.1.0 (PID=1, arch=x86_64)
[wos-init] hardware snapshot written to /run/wos/hardware.json (18 active drivers, 1 GPUs, 0 serial, 2 audio)
Python 3.15.3
sh: ldd: not found
```

---

## 6. Discusión y Amenazas a la Validez

La estrategia `FROM scratch` en 2 capas demuestra que distribuir 116 binarios en `v0.1.0-lite` o una pila completa de Python 3.15.3 en `v0.1.0-python3.15` añade una sobrecarga de arranque despreciable ($\approx 4{,}2\,\text{ms}$ de mediana) frente a un rootfs mínimo de Alpine de `7,43 MB`. En los $N=30$ arranques en frío, `wos-lite` presenta incluso un p99 ligeramente menor (`328,284 ms`) que `alpine:3.21` (`330,545 ms`), mientras que `wos-python3.15` muestra una cola p99/máxima superior (`418,976 ms`) coherente con su mayor rootfs de `248,44 MB` y sus bibliotecas compartidas de Python.

**Validez Interna:** Las mediciones secuenciales con `docker run --rm` incluyen por igual la sobrecarga de despacho del socket del demonio Docker en todas las imágenes. **Validez Externa:** Todas las pruebas se ejecutaron sobre Linux `amd64`; las huellas en compilación cruzada `arm64` pueden variar ligeramente. **Validez de Constructo:** Las sondas de arranque en frío ejecutaron `sh -c true` para aislar la inicialización PID 1 y el montaje del rootfs en lugar del arranque gráfico completo.

---

## 7. Conclusión

Este artículo ha documentado los pipelines reproducibles multietapa `FROM scratch` de `wOS`. La inspección empírica confirma imágenes OCI compactas de 2 capas (`172,32 MB` Lite, `248,44 MB` Python 3.15, `852,54 MB` Desktop), binarios Rust reducidos (`551,5–1.888,6 KB`) y paridad de arranque en frío de `279,366 ms` de mediana frente a `alpine:3.21`.

---

## Referencias

1. D. Merkel, "Docker: Lightweight Linux Containers for Consistent Development and Deployment," *Linux Journal*, vol. 2014, no. 239, 2014.
2. Open Container Initiative, "OCI Image Format Specification," https://github.com/opencontainers/image-spec, 2024.
3. R. Felker, "musl libc: Lightweight, Fast, Simple, Free C Standard Library," https://musl.libc.org, 2024.
4. W. S. Rodriguez Villamizar, "wOS: Zero-Base Polyglot Container and Bare-Metal Operating System," https://github.com/wisrovi/wOS, 2026.
5. A. Madhavapeddy et al., "Unikernels: Library Operating Systems for the Cloud," *Proc. ASPLOS*, pp. 461–472, 2013.
6. N. D. Matsakis and F. S. Klock II, "The Rust Language," *Proc. ACM SIGAda HILT*, pp. 103–104, 2014.

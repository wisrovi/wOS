# Verificación Continua Multiedición y Generación Reproducible de Gemelos Audiovisuales para Sistemas Operativos Desde Cero

**Autor:** William Steve Rodriguez Villamizar (`wisrovi-suit`, Badajoz, Extremadura, España, `wisrovi.rodriguez@gmail.com`)

## Resumen
Validar un sistema operativo multiedición construido `FROM scratch` exige comprobar tanto los invariantes de bajo nivel en Rust como los flujos de trabajo de terminal y escritorio orientados al usuario, generando al mismo tiempo evidencias de demostración reproducibles sin grabación manual de pantalla. Este artículo presenta y evalúa el flujo automatizado de aseguramiento de la calidad (QA) y gemelo audiovisual de `wOS`, combinando pruebas unitarias del espacio de trabajo en Rust (`cargo test`), verificación con `pytest` dentro de contenedores (`verify_wos.sh`) y síntesis determinista de vídeo sin interfaz gráfica (`produce_15_videos.py`). A lo largo de $N=30$ iteraciones medidas en el commit `03489b3`, las pruebas del espacio de trabajo Rust completan su ejecución en $219{,}559\,\text{ms}$ de mediana ($244{,}859\,\text{ms}$ p95), y la suite `pytest` de 15 pruebas en contenedor (`13 passed, 2 skipped` en `v0.1.0-python3.15`) se ejecuta en $1\,818{,}695\,\text{ms}$ de mediana mediante `docker exec`. Simultáneamente, la auditoría con `ffprobe` del corpus generado en `wOS/media/` verifica 26 artefactos MP4 reales en `h264` que totalizan $87{,}11\,\text{MB}$ y $5\,784{,}1\,\text{s}$ ($96{,}4\,\text{min}$) en resoluciones `1280x720` y `1440x900`.

**Palabras clave:** Verificación Continua, Gemelo Audiovisual, Pytest, Cargo Test, QA sin Interfaz Gráfica, FFmpeg, wOS.

---

## 1. Introducción
Las distribuciones tradicionales de sistemas operativos separan las pruebas unitarias de las demostraciones de aceptación de usuario: la integración continua (CI) automatizada comprueba APIs sin interfaz gráfica, mientras que los vídeos de lanzamiento se graban manualmente en sesiones GUI que quedan obsoletas rápidamente [fowler2006continuous]. Para un sistema operativo `FROM scratch` en rápida evolución como `wOS` [wos_repo_2026], la captura manual de demostraciones no es reproducible ni escala entre las ediciones Lite, Python 3.15 y Desktop.

`wOS` unifica la verificación funcional y la síntesis de demostraciones en una única base de código: `cargo test --workspace` valida los crates de Rust [matsakis2014rust], `scripts/verify_wos.sh` (16 líneas) ejecuta `pytest` dentro de contenedores OCI activos [merkel2014docker], y `scripts/produce_15_videos.py` (499 líneas, $18\,583\,\text{bytes}$) sintetiza gemelos audiovisuales deterministas de terminal (`pyte`) y escritorio-navegador codificados con `h264` [ffmpeg2024].

### 1.1 Justificación de la Línea: Investigación, Desarrollo e Innovación (I+D+i)
Este trabajo se enmarca en **Investigación, Desarrollo e Innovación (I+D+i)** porque introduce una metodología transferible de *Gemelo Audiovisual Reproducible* para sistemas operativos: acoplando la captura determinista de máquinas de estados de terminal y DOM (`pyte` + navegador sin cabecera + diálogo TTS) directamente a la verificación de QA en contenedores. Más allá de los scripts de ingeniería (D) y la caracterización de latencia del arnés de pruebas con $N=30$ (I+D), cierra la brecha entre las aserciones automatizadas de CI y los artefactos multimedia verificables de lanzamiento.

---

## 2. Trabajo Relacionado y Comparativa con el Estado del Arte
Fowler y Foemmel [fowler2006continuous] establecieron los flujos automatizados de compilación y prueba, y Merkel [merkel2014docker] habilitó entornos de prueba reproducibles basados en contenedores. Los sistemas de CI estándar solo emiten registros de texto; `wOS` extiende la CI hacia gemelos de vídeo sincronizados en `h264` (Tabla 1).

**Tabla 1: Comparativa de Flujos de Verificación y Evidencia de SO.**

| Flujo | Rust + Pytest | Consciente de Edición | Gemelo de Vídeo |
| :--- | :--- | :--- | :--- |
| Captura Manual | Externa | Manual | No reproducible |
| Logs de CI Estándar | Solo texto | Imagen única | Ninguno |
| `wOS` QA + Gemelo | Unificado ($N=30$) | `skip` / `pass` | 26 MP4 `h264` |

---

## 3. Arquitectura de QA y Gemelo Audiovisual
La capa de verificación abarca dos niveles de prueba complementarios diseñados para aislar los invariantes de compilación en el anfitrión del comportamiento en tiempo de ejecución dentro del contenedor:

1. **Espacio de Trabajo Rust en Anfitrión (`cargo test`):** Valida los crates principales de Rust en el anfitrión de compilación sin sobrecarga de despacho de contenedores.
2. **Suite Python/PyO3 en Contenedor (`verify_wos.sh`):** Ejecuta 15 pruebas distribuidas en tres módulos: `test_wos_runtime.py` (5 pruebas de ejecución), `test_security_and_functional.py` (8 pruebas funcionales y de seguridad) y `test_desktop_gui.py` (2 pruebas de interfaz gráfica, omitidas limpiamente en `python3.15` sin escritorio).

Complementariamente, `produce_15_videos.py` renderiza escenas SSH/terminal mediante `pyte` y escenas de escritorio mediante automatización de navegador sin cabecera en gemelos MP4 `h264` archivados bajo `wOS/media/`. Para caracterizar tanto la capacidad de respuesta de la verificación como la eficiencia de almacenamiento, medimos la distribución de latencia de ejecución $\{L_1, \dots, L_N\}$ a lo largo de $N=30$ ejecuciones mediante la mediana ($p_{50}$), cola ($p_{95}, p_{99}$) y dispersión ($\sigma$), auditando cada artefacto sintetizado $i \in \{1, \dots, 26\}$ por su tamaño en contenedor $S_i$ (MB), duración $D_i$ (s) y resolución $(W_i, H_i)$:

$$S_{\text{total}} = \sum_{i=1}^{26} S_i, \qquad D_{\text{total}} = \sum_{i=1}^{26} D_i. \quad (1)$$

---

## 4. Configuración Experimental
Todas las pruebas comparativas de QA se ejecutaron en el commit git `03489b3` durante $N=30$ iteraciones por suite: `cargo test --workspace --quiet` en el anfitrión y `docker exec pytest -q` dentro de un contenedor activo `wisrovi/wos:v0.1.0-python3.15`. Los 26 artefactos MP4 de `wOS/media/` fueron auditados con `ffprobe`. La Tabla 2 resume el entorno exacto registrado en `evidencias/environment.json` y `evidencias/bench_paper_idi4.json`.

**Tabla 2: Entorno de Pruebas Medido e Inventario de Scripts.**

| Parámetro | Valor Medido |
| :--- | :--- |
| SO Anfitrión / Kernel | Linux `7.0.0-42-generic` (`x86_64`, `glibc 2.39`) |
| Python / Docker | Python `3.13.5` / Docker `29.1.3` |
| Imagen Objetivo / Commit | `wisrovi/wos:v0.1.0-python3.15` / `03489b3` |
| Iteraciones / Ejecutor | $N=30$ por suite / `verify_wos.sh` (16 líneas) |
| Generador de Gemelos | `produce_15_videos.py` (499 líneas, $18\,583\,\text{B}$) |

---

## 5. Resultados Empíricos

### 5.1 Latencia de Ejecución de QA Automatizado ($N=30$)
La Tabla 3 y la Fig. 1 presentan las distribuciones de ejecución medidas ($N=30$) en los cinco objetivos evaluados. La ejecución de `cargo test` en el anfitrión finaliza en $219{,}559\,\text{ms}$ de mediana ($\sigma = 14{,}917\,\text{ms}$, $248{,}329\,\text{ms}$ p99), mientras que la suite completa `pytest` de 15 pruebas en contenedor (`13 passed, 2 skipped` en $0{,}75\,\text{s}$ de tiempo interno de prueba) finaliza en $1\,818{,}695\,\text{ms}$ de mediana ($\sigma = 80{,}063\,\text{ms}$, $2\,030{,}728\,\text{ms}$ p99) incluyendo el despacho de `docker exec`.

**Tabla 3: Latencia Medida de las Suites de QA ($N=30$, ms).**

| Suite | Resultado | Mín | Media | Desv. | p50 | p95 | p99 |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `cargo test` | Pass | 199,998 | 219,687 | 14,917 | 219,559 | 244,859 | 248,329 |
| `test_wos_runtime` | 5 passed | 1 054,593 | 1 144,360 | 88,058 | 1 130,650 | 1 192,235 | 1 572,865 |
| `test_desktop_gui` | 2 skipped | 1 154,267 | 1 209,552 | 38,975 | 1 202,877 | 1 274,712 | 1 286,932 |
| `test_security_func` | 8 passed | 1 615,649 | 1 749,207 | 95,554 | 1 734,500 | 1 956,557 | 2 049,791 |
| `pytest` (full) | 13 pass, 2 skip | 1 733,269 | 1 845,852 | 80,063 | 1 818,695 | 2 004,761 | 2 030,728 |

![Figura 1: Latencia mediana (p50) y p95 en pruebas del espacio de trabajo Rust y suites pytest en contenedor (N=30).](figures/fig1_qa_latency.pdf)

La comparación entre la latencia de reloj de pared extremo a extremo de `docker exec` y el tiempo interno de ejecución de `pytest` reportado dentro del contenedor cuantifica la sobrecarga de despacho del contenedor. En concreto, `test_wos_runtime.py` registra $0{,}03\,\text{s}$ de ejecución interna frente a $1\,130{,}650\,\text{ms}$ de mediana de reloj de pared ($\approx 1\,100{,}65\,\text{ms}$ de sobrecarga); `test_desktop_gui.py` registra $0{,}14\,\text{s}$ de omisión interna frente a $1\,202{,}877\,\text{ms}$ de mediana ($\approx 1\,062{,}88\,\text{ms}$ de sobrecarga); `test_security_and_functional.py` registra $0{,}60\,\text{s}$ de ejecución interna frente a $1\,734{,}500\,\text{ms}$ de mediana ($\approx 1\,134{,}50\,\text{ms}$ de sobrecarga); y la suite completa de 15 pruebas registra $0{,}75\,\text{s}$ internos frente a $1\,818{,}695\,\text{ms}$ de mediana ($\approx 1\,068{,}70\,\text{ms}$ de sobrecarga). Así, amortizar las 15 pruebas en una única invocación de `docker exec` ahorra $\approx 2{,}2\,\text{s}$ por ciclo de CI frente a invocar los tres módulos por separado. A lo largo de las $N=30$ ejecuciones, `cargo test` en el anfitrión muestra un rango estrecho mínimo--máximo de $199{,}998\,\text{ms}$ a $248{,}329\,\text{ms}$ (razón $1{,}24\times$), mientras que la suite `pytest` completa abarca de $1\,733{,}269\,\text{ms}$ a $2\,030{,}728\,\text{ms}$ ($1{,}17\times$), y `test_wos_runtime.py` abarca de $1\,054{,}593\,\text{ms}$ a $1\,572{,}865\,\text{ms}$ ($1{,}49\times$) debido a un único valor atípico en p99.

### 5.2 Auditoría del Corpus de Gemelos Audiovisuales (26 MP4 Reales)
La inspección con `ffprobe` confirma 26 archivos MP4 `h264` válidos en `wOS/media/` que totalizan $87{,}11\,\text{MB}$ y $5\,784{,}1\,\text{s}$ ($96{,}4\,\text{min}$), divididos entre explicaciones de Lite/Server/Desktop en `1280x720` y recorridos de Manifiesto, Demos de Aplicaciones y Promo Narrada en `1440x900` (Tabla 4, Fig. 2 y Fig. 3).

**Tabla 4: Desglose por Serie del Corpus MP4 `h264` Auditado (26 Artefactos).**

| Serie | Resolución | Archivos | Total MB | Media MB | Total s | Media s |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| Serie Lite | `1280x720` | 5 | 27,845 | 5,569 | 1 614,69 | 322,94 |
| Serie Server | `1280x720` | 5 | 21,987 | 4,397 | 1 627,31 | 325,46 |
| Serie Desktop | `1280x720` | 5 | 18,717 | 3,743 | 1 686,24 | 337,25 |
| Serie Manifiesto | `1440x900` | 5 | 13,958 | 2,792 | 649,74 | 129,95 |
| Demos de Apps | `1440x900` | 5 | 3,269 | 0,654 | 154,92 | 30,98 |
| Promo Narrada | `1440x900` | 1 | 1,331 | 1,331 | 51,20 | 51,20 |
| **Total** | **Todos (`h264`)** | **26** | **87,107** | **3,350** | **5 784,10** | **222,47** |

Para ofrecer una trazabilidad completa del corpus multimedia sintetizado, la Tabla 5 enumera cada artefacto MP4 `h264` verificado por `ffprobe` en `evidencias/bench_paper_idi4.json`, ordenado por nombre de archivo.

**Tabla 5: Inventario Completo con `ffprobe` de los 26 Artefactos MP4 de `wOS`.**

| Nombre del Artefacto | Res. | Tamaño (MB) | Dur. (s) |
| :--- | :--- | ---: | ---: |
| `01_Lite_Arquitectura_Musl_92MB.mp4` | `1280x720` | 6,216 | 337,25 |
| `01_wOS_Manifiesto_Desde_Cero.mp4` | `1440x900` | 3,025 | 138,65 |
| `02_Lite_Ubuntu_Con_Vitaminas.mp4` | `1280x720` | 5,123 | 319,01 |
| `02_wOS_Drivers_Hardware_Real.mp4` | `1440x900` | 2,905 | 131,96 |
| `03_Lite_wos_tui_y_Herramientas.mp4` | `1280x720` | 5,410 | 328,82 |
| `03_wOS_Agentes_MCP_y_Suite_Wisrovi.mp4` | `1440x900` | 2,789 | 129,05 |
| `04_Lite_Dialogo_Sysadmin_vs_Arquitecta.mp4` | `1280x720` | 5,515 | 313,63 |
| `04_wOS_Escritorio_Moderno_y_Zsh.mp4` | `1440x900` | 2,610 | 125,04 |
| `05_Lite_Dialogo_De_Cero_a_Produccion.mp4` | `1280x720` | 5,581 | 315,98 |
| `05_wOS_Futuro_BareMetal_y_Vision.mp4` | `1440x900` | 2,629 | 125,04 |
| `06_App_wOS_Browser_wisrovi_dev.mp4` | `1440x900` | 0,781 | 35,84 |
| `06_Server_Lite_Mas_Python315.mp4` | `1280x720` | 4,637 | 337,58 |
| `07_App_wOS_Pkg_wpokemon_kids.mp4` | `1440x900` | 0,631 | 29,71 |
| `07_Server_PyO3_Hardware_y_MCP.mp4` | `1280x720` | 4,332 | 335,38 |
| `08_App_wOS_Navigator.mp4` | `1440x900` | 0,616 | 30,29 |
| `08_Server_wprotect_IA_Segura.mp4` | `1280x720` | 4,162 | 324,74 |
| `09_App_Terminal_Zsh_Jonatan.mp4` | `1440x900` | 0,663 | 31,04 |
| `09_Server_Dialogo_MLOps_y_Edge.mp4` | `1280x720` | 4,341 | 316,70 |
| `10_App_Calculadora_y_Notas.mp4` | `1440x900` | 0,578 | 28,04 |
| `10_Server_Dialogo_QA_y_Productividad.mp4` | `1280x720` | 4,515 | 312,91 |
| `11_Desktop_Universo_Binario_y_Start.mp4` | `1280x720` | 3,630 | 335,50 |
| `12_Desktop_Dolphin_y_Terminator.mp4` | `1280x720` | 3,712 | 331,63 |
| `13_Desktop_Brave_Store_y_Productividad.mp4` | `1280x720` | 3,661 | 335,74 |
| `14_Desktop_Dialogo_Experiencia_Usuario.mp4` | `1280x720` | 3,696 | 334,27 |
| `15_Desktop_Dialogo_Futuro_Agentes_IA.mp4` | `1280x720` | 4,018 | 349,10 |
| `wOS_promo_narrado.mp4` | `1440x900` | 1,331 | 51,20 |

Entre los 26 artefactos, los 15 vídeos de terminal y diálogo de escritorio en `1280x720` representan $68{,}549\,\text{MB}$ ($78{,}7\,\%$ del almacenamiento del corpus) y $4\,928{,}24\,\text{s}$ ($85{,}2\,\%$ del tiempo total de reproducción), con una media de $4{,}570\,\text{MB}$ y $328{,}55\,\text{s}$ por vídeo. En contraste, los 11 vídeos de manifiesto, demos de aplicaciones y promo en `1440x900` consumen $18{,}558\,\text{MB}$ en $855{,}86\,\text{s}$ ($1{,}687\,\text{MB}$ y $77{,}81\,\text{s}$ de media), requiriendo demos individuales como `10_App_Calculadora_y_Notas.mp4` únicamente $0{,}578\,\text{MB}$ para $28{,}04\,\text{s}$ de vídeo `h264`.

![Figura 2: Distribución de duraciones entre los vídeos gemelos audiovisuales h264 en 1280x720 y 1440x900 (26 MP4).](figures/fig2_video_durations.pdf)

![Figura 3: Tamaño de archivo (MB) frente a duración (s) en los 26 artefactos MP4 generados de wOS (87,11 MB en total).](figures/fig3_video_size_vs_dur.pdf)

---

## 6. Discusión y Amenazas a la Validez
Ejecutar la suite completa de verificación Rust + Python/PyO3 en menos de $2{,}1\,\text{s}$ permite una retroalimentación ágil a nivel de commit, mientras que el gemelo audiovisual de 26 vídeos documenta cada edición del sistema operativo de forma determinista.

- **Validez Interna:** Los tiempos de `docker exec` incluyen la sobrecarga de comunicación IPC cliente--demonio de Docker ($\approx 1{,}07\,\text{s}$ por invocación), como evidencia `test_desktop_gui.py` al tardar $1\,202{,}877\,\text{ms}$ de mediana de reloj de pared pese a omitir sus 2 pruebas en $0{,}14\,\text{s}$ dentro del contenedor.
- **Validez Externa:** En `v0.1.0-python3.15`, las 2 pruebas de interfaz gráfica se omiten limpiamente porque `wos-desktop` se distribuye en `v0.1.0-desktop`; la ejecución contra la imagen Desktop ejercita dichas aserciones directamente.
- **Validez de Constructo:** `ffprobe` verifica la codificación del contenedor (`h264`), la resolución (`1280x720` y `1440x900`), el tamaño en bytes y la duración de los 26 MP4, en lugar de una evaluación perceptual MOS audiovisual.

### 6.1 Reproducibilidad y Procedencia de Artefactos
Todas las muestras brutas de latencia ($N=30$), los metadatos de `ffprobe` de los 26 archivos MP4 y los descriptores del entorno anfitrión se conservan en `evidencias/bench_paper_idi4.json` y `evidencias/environment.json` en el commit git `03489b3`. Las figuras de este manuscrito se generan directamente a partir de dichos registros JSON mediante `evidencias/generate_figures_idi4.py`, garantizando la trazabilidad numérica completa entre el estado del repositorio y cada estadística reportada.

### 6.2 Trabajo Futuro
Partiendo de la evaluación actual en `v0.1.0-python3.15`, se plantean tres extensiones concretas:

1. **Cobertura GUI Multiedición:** Ejecutar el mismo arnés de $N=30$ iteraciones sobre `v0.1.0-desktop` para ejercitar directamente las dos aserciones de `test_desktop_gui.py` en lugar de omitirlas.
2. **Auditoría de Calidad Perceptual:** Complementar la verificación estructural con `ffprobe` mediante comprobaciones automatizadas de SSIM/VMAF por fotograma y sincronización de audio en los 26 gemelos MP4 `h264`.
3. **Sesiones Persistentes en Contenedor:** Sustituir las invocaciones individuales de `docker exec` por un socket persistente de ejecución de pruebas dentro del contenedor para eliminar la sobrecarga IPC cliente--demonio de $\approx 1{,}07\,\text{s}$.

---

## 7. Conclusión
Este artículo ha evaluado el flujo de verificación continua y gemelo audiovisual de `wOS`. Las pruebas comparativas reales con $N=30$ confirman una mediana de $219{,}559\,\text{ms}$ en las pruebas de Rust y de $1\,818{,}695\,\text{ms}$ en la ejecución de `pytest` en contenedor, junto con 26 gemelos MP4 `h264` verificados ($87{,}11\,\text{MB}$, $5\,784{,}1\,\text{s}$).

---

## Referencias
- **[fowler2006continuous]** Martin Fowler and Matthew Foemmel, "Continuous Integration," *ThoughtWorks*, 2006.
- **[wos_repo_2026]** William Steve Rodriguez Villamizar, "wOS: Zero-Base Polyglot Container and Bare-Metal Operating System," `https://github.com/wisrovi/wOS`, 2026.
- **[matsakis2014rust]** Nicholas D. Matsakis and Felix S. Klock II, "The Rust Language," *Proceedings of the 2014 ACM SIGAda Annual Conference on High Integrity Language Technology (HILT)*, pp. 103--104, 2014, doi: `10.1145/2663171.2663188`.
- **[merkel2014docker]** Dirk Merkel, "Docker: Lightweight Linux Containers for Consistent Development and Deployment," *Linux Journal*, vol. 2014, no. 239, 2014.
- **[ffmpeg2024]** FFmpeg Developers, "FFmpeg Multimedia Framework," `https://ffmpeg.org`, 2024.

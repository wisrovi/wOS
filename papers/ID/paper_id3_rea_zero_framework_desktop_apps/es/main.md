# Arquitectura de Escritorio Web Sin Frameworks en wOS: Huella Estática y Análisis de Servicio HTTP de un Espacio de Trabajo Vanilla de 10 Aplicaciones

**Autor:** William Steve Rodriguez Villamizar (`wisrovi-suit`, Badajoz, Extremadura, España, `wisrovi.rodriguez@gmail.com`)

## Resumen
Los escritorios en contenedores accesibles desde el navegador suelen distribuir paquetes de frameworks JavaScript de varios megabytes (React, Vue, Angular o envoltorios Electron) junto con dependencias externas en CDN, lo que infla la carga inicial y rompe la reproducibilidad sin conexión. Este artículo evalúa la arquitectura de escritorio web sin frameworks de `wOS` (`wos-desktop`), que condensa diez aplicaciones interactivas de escritorio (`win-about`, `win-apps`, `win-browser`, `win-calc`, `win-files`, `win-hw`, `win-notes`, `win-office`, `win-pkg` y `win-term`) en un único documento HTML5/CSS/JS autocontenido ($141\,816\text{ bytes}$, $2\,192$ líneas) incrustado dentro de un binario Rust de $1\,888{,}6\text{ KB}$. La auditoría estática de dependencias confirma cero referencias a frameworks de interfaz externos o CDN públicas, apoyándose únicamente en recursos locales de `xterm.min.js` para el renderizado PTY. A través de $N=30$ peticiones HTTP en vivo por recurso frente a `wos-desktop`, `index.html` ($141\,831\text{ bytes}$) se sirve en $0{,}724\text{ ms}$ de mediana ($11{,}971\text{ ms}$ p95), los iconos SVG se sirven en $0{,}383\text{ ms}$ de mediana y `/api/notes` responde en $0{,}474\text{ ms}$ de mediana.

**Palabras clave:** Interfaz Web Sin Frameworks, Escritorio Incrustado, Servidor HTTP en Rust, Latencia de Cola, Auditoría de Recursos Estáticos, wOS.

## I. Introducción
Las plataformas modernas de desarrollo entregan cada vez más espacios de trabajo gráficos sobre HTTP para que los usuarios puedan inspeccionar archivos, terminales y telemetría desde cualquier navegador `[taivalsaari2017web]`. Sin embargo, los escritorios web convencionales dependen de cadenas de herramientas de aplicaciones de página única (SPA), árboles de dependencias de varios megabytes y descargas en tiempo de ejecución desde CDN, lo que introduce fragilidad en la cadena de suministro y picos de latencia en entornos aislados o en contenedores `[dean2013tail]`.

En `wOS` `[wos_repo_2026]`, el demonio en Rust `wos-desktop` `[matsakis2014rust]` incrusta todo el frontend del escritorio directamente en el binario mediante `include_bytes!` y lo sirve sobre HTTP estándar `[rfc9110_http]` sin Node.js, npm ni CDN externas. Este diseño elimina la transpilación en tiempo de compilación, evita la desincronización de versiones entre backend y frontend y garantiza un arranque determinista sin conexión en despliegues sobre contenedores o metal desnudo.

Este artículo audita la huella de recursos estáticos de este espacio de trabajo de 10 ventanas y evalúa su rendimiento de servicio HTTP en vivo frente a un binario compilado en modo release.

### A. Justificación de la Modalidad: Investigación y Desarrollo (I+D)
Este estudio se clasifica como **Investigación y Desarrollo (I+D)** y no como puro Desarrollo (D) porque audita de forma sistemática los invariantes de ausencia de frameworks en todo el corpus frontend, cuantifica la descomposición del tamaño de carga entre HTML, SVG, gráficos raster y recursos locales de terminal, y evalúa empíricamente distribuciones de servicio HTTP con $N=30$ (mínimo, media, desviación estándar, p50, p95, p99 y máximo) frente a una instancia viva compilada de `wos-desktop`. No se reclama I+D+i porque la manipulación DOM vanilla y el servicio HTTP estático incrustado son técnicas consolidadas de sistemas web y no nuevos algoritmos de renderizado.

## II. Trabajo Relacionado
Taivalsaari y Mikkonen `[taivalsaari2017web]` analizaron la tensión entre los entornos web programables y la sobrecarga de dependencias en entornos con recursos limitados, destacando cómo las pilas basadas en frameworks complican la mantenibilidad a largo plazo. Dean y Barroso `[dean2013tail]` demostraron que la latencia de cola en los percentiles 95 y 99 determina la capacidad de respuesta percibida en servicios interactivos, haciendo indispensable reportar la distribución completa incluso en servidores locales ligeros. Matsakis y Klock `[matsakis2014rust]` detallaron el modelo de propiedad de Rust y sus abstracciones de coste cero para servidores de sistemas de baja sobrecarga, mientras que la especificación RFC 9110 `[rfc9110_http]` define la semántica HTTP sin estado aprovechada por `wos-desktop` para servir recursos estáticos y rutas API JSON.

## III. Arquitectura del Espacio de Trabajo Sin Frameworks
La inspección estática de `wOS/python/wos_runtime/static/index.html` identifica exactamente diez contenedores de ventana distintos (`window_count = 10`): `win-about`, `win-apps`, `win-browser`, `win-calc`, `win-files`, `win-hw`, `win-notes`, `win-office`, `win-pkg` y `win-term`. Cada ventana se declara como un elemento `<section class="win">` con geometría inicial y estado de visibilidad explícitos, orquestada mediante manejadores de eventos DOM vanilla sin diferenciación de DOM virtual ni almacenes de estado externos.

**Tabla I: Desglose Verificado de Recursos Estáticos en `wos-desktop`.**

| Recurso / Categoría | Tamaño (Bytes) | Notas |
| --- | ---: | --- |
| `index.html` | 141 816 | 2 192 líneas, 10 ventanas |
| `wallpaper.png` | 126 464 | Fondo de escritorio |
| `splash.gif` | 47 745 | Animación de arranque |
| `icons/` (11 archivos) | 10 759 | 10 iconos SVG + README |
| `logo.svg` | 1 070 | Marca vectorial |
| `vendor/` (3 archivos) | --- | `xterm.min.js`, `css`, `addon-fit` |

La Tabla I resume el inventario de recursos estáticos. Excluyendo los recursos locales de terminal (`xterm.min.js`, `xterm.min.css` y `addon-fit.min.js`), la carga estática auditada suma $327\,854\text{ bytes}$ ($320{,}2\text{ KB}$), donde `index.html` representa el $43{,}3\%$ de esa huella y `wallpaper.png` el $38{,}6\%$. Los 11 archivos en `icons/` (`browser.svg`, `calc.svg`, `files.svg`, `hardware.svg`, `launcher.svg`, `notes.svg`, `office.svg`, `packages.svg`, `refresh.svg`, `terminal.svg` y `README.md`) ocupan en conjunto $10\,759\text{ bytes}$.

**Tabla II: Inventario DOM de 10 Ventanas y Mapeo de Capacidades en `index.html`.**

| ID de Ventana | Estado Inicial | Geometría por Defecto (px) | Rol de la Aplicación de Escritorio |
| --- | --- | --- | --- |
| `win-hw` | Visible | $580 \times 390$ (top 16, left 230) | Hardware y Controladores del Kernel Linux (`wos-hw`) |
| `win-apps` | Visible | $500 \times 390$ (top 16, left 820) | Lanzador del Ecosistema Wisrovi |
| `win-term` | Visible | $690 \times 332$ (top 422, left 220) | wOS Terminator PTY Multipanel (`xterm.js`) |
| `win-files` | Oculta | $1080 \times 590$ (top 40, left 110) | wOS Navigator Explorador de Archivos Split-View |
| `win-calc` | Oculta | $420 \times 610$ (top 48, left 390) | wOS Calc Calculadora de Escritorio |
| `win-notes` | Oculta | $700 \times 490$ (top 70, left 210) | wOS Notepad++ Editor Multipestaña |
| `win-about` | Oculta | $600 \times 500$ (top 68, left 320) | Configuración del Sistema y Acerca de wOS |
| `win-browser` | Oculta | $1020 \times 580$ (top 40, left 120) | wOS Brave Navegador Privado con Shields |
| `win-pkg` | Oculta | $880 \times 540$ (top 52, left 190) | wOS App Center Gestor de Paquetes (`wos-pkg`) |
| `win-office` | Oculta | $980 \times 560$ (top 44, left 140) | wOS Office Suite (Writer, Calc, Impress) |

La Tabla II mapea los diez contenedores de ventana extraídos de `index.html`. Tres paneles principales del espacio de trabajo (`win-hw`, `win-apps` y `win-term`) se muestran visibles en la carga inicial, mientras que siete aplicaciones especializadas permanecen ocultas hasta ser invocadas desde el lanzador o la barra de tareas.

**Tabla III: Auditoría Automatizada de Frameworks y CDN sobre `index.html`.**

| Patrón | Categoría | Coincidencias Regex |
| --- | --- | ---: |
| `react` | Framework SPA | 0 |
| `vuejs` | Framework SPA | 0 |
| `angular` | Framework SPA | 0 |
| `svelte` | Framework SPA | 0 |
| `webpack` | Empaquetador JS | 0 |
| `cdn.jsdelivr` | CDN Pública | 0 |
| `unpkg.com` | CDN Pública | 0 |

Como documenta la Tabla III, el escaneo automatizado mediante expresiones regulares insensibles a mayúsculas sobre las $2\,192$ líneas de `index.html` confirma `0` coincidencias para los principales frameworks SPA, empaquetadores y CDN públicas.

![Fig. 1: Desglose del tamaño de carga estática (KB) para el escritorio web sin frameworks wOS.](figures/fig1_static_payload.pdf)

## IV. Configuración Experimental
Todas las mediciones se realizaron en el commit de git `03489b3` frente al binario release `wOS/target/release/wos-desktop` compilado con `rustc 1.88.0 (6b00bc388 2025-06-23)` en `Linux-7.0.0-42-generic-x86_64-with-glibc2.39` (kernel `7.0.0-42-generic`, `x86_64`). El demonio se vinculó al puerto local `18993` con `WOS_STATE_DIR=/tmp/wos_bench_id3`.

Un arnés de instrumentación en Python (`evidencias/bench_paper_id3.py`) emitió $N=30$ peticiones HTTP `GET` secuenciales a cinco endpoints representativos: `/`, `/static/wallpaper.png`, `/static/logo.svg`, `/api/notes` y `/static/icons/calc.svg`. Cada petición utilizó `urllib.request.urlopen` con un tiempo límite de $3{,}0\text{ s}$, verificando códigos de estado HTTP `200`, conteos exactos de bytes de respuesta y latencias de reloj de pared mediante `time.perf_counter()`. Las estadísticas resumen (`min`, `mean`, `std`, `p50`, `p95`, `p99` y `max`) y los metadatos del entorno se almacenan en `evidencias/bench_paper_id3.json` y `evidencias/environment.json`.

## V. Resultados Empíricos
La Tabla IV resume las latencias de servicio HTTP medidas en los cinco endpoints ($N=30$ cada uno). Todas las peticiones devolvieron HTTP `200` con paridad exacta en longitud de bytes en todas las iteraciones.

**Tabla IV: Distribución de Latencia de Servicio HTTP en Vivo de `wos-desktop` ($N=30$, ms).**

| Endpoint | Bytes | Mín | Media | Desv. | p50 | p95 | p99 | Máx |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `/static/icons/calc.svg` | 1 021 | 0,305 | 0,498 | 0,462 | 0,383 | 0,979 | 2,853 | 2,853 |
| `/api/notes` | 14 | 0,318 | 0,727 | 0,716 | 0,474 | 2,862 | 3,244 | 3,244 |
| `/static/logo.svg` | 1 070 | 0,405 | 0,939 | 1,043 | 0,558 | 4,078 | 4,992 | 4,992 |
| `/` (`index.html`) | 141 831 | 0,389 | 2,097 | 3,995 | 0,724 | 11,971 | 19,740 | 19,740 |
| `/static/wallpaper.png` | 126 464 | 0,420 | 2,752 | 2,506 | 2,116 | 9,745 | 10,331 | 10,331 |

![Fig. 2: Latencias HTTP de mediana (p50) y percentil 95 (p95) en cinco endpoints de wos-desktop (N=30).](figures/fig2_http_latency.pdf)

Como muestran la Fig. 2 y la Fig. 3, los recursos vectoriales pequeños (`calc.svg` con $1\,021\text{ bytes}$, `logo.svg` con $1\,070\text{ bytes}$) y las respuestas JSON de API (`/api/notes` con $14\text{ bytes}$) mantienen medianas submilisegundo ($0{,}383\text{--}0{,}558\text{ ms}$) y desviaciones estándar bajas ($0{,}462\text{--}1{,}043\text{ ms}$). El cascarón completo del espacio de trabajo de $141\,831\text{ bytes}$ (`index.html`) se sirve en $0{,}724\text{ ms}$ de mediana ($2{,}097\text{ ms}$ de media, $11{,}971\text{ ms}$ p95, $19{,}740\text{ ms}$ p99), mientras que `wallpaper.png` de $126\,464\text{ bytes}$ presenta una mediana de $2{,}116\text{ ms}$ ($9{,}745\text{ ms}$ p95, $10{,}331\text{ ms}$ p99).

![Fig. 3: Latencia de cola HTTP en el percentil 99 (p99) entre recursos estáticos de escritorio y rutas API (N=30).](figures/fig3_p99_tails.pdf)

## VI. Discusión y Amenazas a la Validez
Entregar diez ventanas interactivas de escritorio en $141{,}8\text{ KB}$ de HTML/CSS/JS vanilla evita la transpilación en tiempo de compilación y logra una entrega de servidor en mediana inferior al milisegundo en cuatro de las cinco rutas evaluadas. Incrustar los recursos directamente en el binario Rust intercambia la invalidación granular de caché HTTP por un despliegue atómico: actualizar cualquier ventana requiere recompilar `wos-desktop`, mientras que la consistencia en arranque en frío queda garantizada sin servidores de recursos externos.

**Validez Interna:** Las peticiones HTTP secuenciales sobre localhost aíslan la serialización del servidor y la sobrecarga del socket de bucle invertido sin incluir el tiempo de diseño DOM del navegador ni el análisis de JavaScript. Con $N=30$ iteraciones, los valores empíricos p99 y máximo coinciden por construcción. **Validez Externa:** Los tiempos de ida y vuelta en enlaces WAN añadirán latencia de transporte proporcional al tamaño de carga ($141{,}8\text{ KB}$ de HTML más $126{,}5\text{ KB}$ de fondo de pantalla). **Validez de Constructo:** El escaneo de palabras clave verifica la ausencia de los principales frameworks SPA y CDN en `index.html`, mientras que `xterm.min.js`, `xterm.min.css` y `addon-fit.min.js` permanecen incluidos localmente de forma intencionada para la emulación de terminal ANSI/VT100.

## VII. Conclusión
Este artículo auditó y evaluó el escritorio web sin frameworks de `wOS`. El análisis estático confirma 10 ventanas de aplicaciones interactivas en $141\,816\text{ bytes}$ ($2\,192$ líneas) con cero dependencias de frameworks externos o CDN, mientras que las pruebas en vivo con $N=30$ verifican una entrega HTML de $0{,}724\text{ ms}$ de mediana y un servicio de recursos estáticos de $0{,}383\text{--}2{,}116\text{ ms}$ de mediana en todas las rutas evaluadas.

\bibliographystyle{IEEEtran}
\bibliography{references}
\end{document}

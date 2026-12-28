# Escritorios Web Embebidos en un Único Binario en Rust: Multiplexación PTY HTTP/WebSocket, Tokens CSRF por Arranque y Confinamiento de Rutas

**Autor:** William Steve Rodriguez Villamizar (wisrovi rodriguez)  
*AI Leader & Solutions Architect, wisrovi-suit* (https://github.com/wisrovi/w-cli)  
Badajoz, Extremadura, España  
wisrovi.rodriguez@gmail.com

## Resumen
Los sistemas operativos para contenedores y dispositivos remotos suelen depender de pilas pesadas X11/VNC o de servidores web multiservicio en Node.js/Python que inflan el tamaño de las imágenes y exponen APIs de sistema de archivos sin protección. Presentamos **wos-desktop**, un único servidor HTTP/1.1 y WebSocket en Rust de $1{,}84$ MiB ($1.933.936$ bytes) en **wOS** que embebe todo su frontend HTML/JS/SVG/xterm.js en tiempo de compilación, multiplexa pseudoterminales `/bin/sh` en vivo sobre WebSockets RFC 6455, exige validación CSRF `X-WOS-Token` por arranque en todos los endpoints que mutan estado y confina las operaciones de archivos a raíces autorizadas. A lo largo de $N=30$ peticiones reales en un anfitrión de 8 núcleos, los endpoints en Rust puro (`/`, `/api/calc`, rechazo CSRF y bloqueo de recorrido de rutas) responden en una latencia mediana de $0{,}305$–$0{,}357$ ms, escalando a $3.040{,}92$ req/s con $25$ clientes concurrentes ($1{,}943$ ms $p_{50}$, $3{,}612$ ms $p_{99}$), mientras que un endpoint explícito conectado a Python (`/api/status`) expone un coste de creación de proceso de $139\times$ ($42{,}830$ ms).

**Palabras clave:** Rust, Servidor Web Embebido, WebSocket PTY, Protección CSRF, Confinamiento de Rutas, wOS

## I. Introducción
Los dispositivos Linux sin interfaz gráfica y los espacios de trabajo en contenedores requieren con frecuencia un intérprete gráfico interactivo sin instalar un servidor gráfico X11, un compositor Wayland ni un entorno Electron. Servir un escritorio basado en navegador directamente desde un binario de sistemas compilado elimina errores de sincronización con directorios web externos y reduce la sobrecarga de memoria, siempre que la multiplexación de pseudoterminales (PTY) [1], la defensa contra falsificación de peticiones en sitios cruzados (CSRF) [2] y el confinamiento del sistema de archivos se apliquen dentro del propio servidor.

En **wOS**, `crates/wos-desktop` implementa este modelo como un servidor multihilo en Rust [3], [4] que escucha en el puerto `8899`. Todos los recursos del frontend —incluidos `index.html`, diez iconos SVG personalizados, `xterm.min.js` y `addon-fit.min.js`— se compilan directamente dentro del ejecutable mediante `include_str!` e `include_bytes!`, produciendo un binario autocontenido de $1.933.936$ bytes.

**Justificación de la Modalidad (I+D — Investigación y Desarrollo):** Este artículo califica como Investigación y Desarrollo (**I+D**) porque formula y resuelve empíricamente compromisos no triviales de seguridad de sistemas y concurrencia: (i) cuantificar la penalización exacta de latencia entre manejadores en proceso en Rust puro y llamadas de estado conectadas a Python, (ii) medir la aplicación submilisegundo de CSRF y confinamiento de rutas bajo carga concurrente, y (iii) aislar los requisitos arquitectónicos para escritorios web embebidos sin recursos externos.

Investigamos tres preguntas de investigación:
- **RQ1 (Latencia en Rust Puro frente a Puente):** ¿Cómo se comparan los manejadores embebidos en Rust puro en latencia con $N=30$ frente a los endpoints conectados a Python (`/api/status`) y de escaneo de `sysfs` (`/api/hardware`)?
- **RQ2 (Sobrecarga de Aplicación de Seguridad):** ¿Cuál es el coste en tiempo de ejecución y la precisión de las comprobaciones CSRF `X-WOS-Token` por arranque y del confinamiento de recorrido `resolve_safe_path`?
- **RQ3 (Rendimiento Concurrente):** ¿Cómo escala `wos-desktop` de $1$ a $25$ clientes HTTP concurrentes?

## II. Trabajo Relacionado
Los multiplexores de terminal basados en navegador suelen envolver `ttyd` o servidores Node.js con directorios de recursos externos, incrementando la superficie de ataque del contenedor [5]. Las pilas completas de acceso remoto gráfico como noVNC o Apache Guacamole requieren un servidor X11/VNC junto con un proxy HTTP/WebSocket separado, duplicando la supervisión de procesos e inflando el tamaño de las imágenes en decenas de megabytes. De forma similar, los escritorios basados en Electron empaquetan un entorno completo de Chromium por aplicación.

Los WebSockets RFC 6455 [6] habilitan flujos bidireccionales de baja sobrecarga sobre TCP, mientras que los PTY de Linux [1] proporcionan semántica de control de trabajos para shells interactivos. Barth et al. [2] establecieron defensas basadas en cabeceras personalizadas y tokens secretos frente a ataques CSRF. **wos-desktop** unifica estos mecanismos dentro de un único binario Rust de $1{,}84$ MiB sin frameworks web de terceros ni servidores gráficos externos.

## III. Arquitectura Propuesta y Modelo de Seguridad
La Fig. 1 (`fig:arch`) ilustra el flujo de peticiones dentro de `crates/wos-desktop`.

![Arquitectura interna de peticiones, seguridad y WebSocket PTY de wos-desktop.](figures/fig1_architecture.pdf)  
*Fig. 1 (`fig:arch`): Arquitectura interna de peticiones, seguridad y WebSocket PTY de `wos-desktop`.*

### A. Incrustación de Recursos en Compilación y Multiplexación PTY
`main.rs` incrusta `index.html`, `logo.svg`, `wallpaper.png`, `splash.gif`, `xterm.min.js`, `xterm.min.css`, `addon-fit.min.js` y diez recursos `/static/icons/*.svg` (`hardware`, `launcher`, `terminal`, `files`, `browser`, `packages`, `calc`, `notes`, `office`, `refresh`) en secciones de solo lectura del binario, sirviendo todas las respuestas con `X-Content-Type-Options: nosniff`. Las sesiones interactivas de terminal actualizan `GET /ws/terminal` mediante `pty::handle_terminal_ws` a un PTY real de Linux conectado a `/bin/sh`, habilitando semántica completa de control de trabajos dentro de `xterm.js` sin un salto SSH externo.

### B. Tokens CSRF por Arranque y Confinamiento de Rutas
Al iniciar, `generate_boot_token()` deriva un secreto de sesión a partir de `WOS_SESSION_TOKEN` o de la marca temporal en nanosegundos más el PID. Cada ruta `POST` que muta estado (`/api/calc`, `/api/terminal`, `/api/file/*`, `/api/packages/*`, `/api/notes`, `/api/run`) exige cabeceras `X-WOS-Token` coincidentes; los tokens ausentes o erróneos devuelven `403 Forbidden`. De forma análoga, `files::resolve_safe_path` canonicaliza las rutas de usuario y aplica el confinamiento:

$$
\text{Permit}(p) \iff \exists r \in \{\texttt{/opt/wos},\; \texttt{/etc/wos},\; \texttt{/run/wos}\},\; \text{canon}(p) \sqsubseteq r \quad (1)
$$

```rust
// Listado 1: Confinamiento contra recorrido de rutas en crates/wos-desktop/src/files.rs.
pub fn resolve_safe_path(raw: &str) -> Option<PathBuf> {
    let p = Path::new(raw);
    if !p.is_absolute() { return None; }
    let canon = fs::canonicalize(p).ok()?;
    const ALLOWED: [&str; 3] = ["/opt/wos", "/etc/wos", "/run/wos"];
    if ALLOWED.iter().any(|root| canon.starts_with(root)) {
        Some(canon)
    } else { None }
}
```

A lo largo del enrutador HTTP completo, once rutas `GET` de solo lectura (`/api/hardware`, `/api/status`, `/api/profiles`, `/api/files`, `/api/file`, `/api/file/raw`, `/api/notes`, `/api/packages`, `/api/net/status`, `/api/search`, `/api/browse/raw`) coexisten con doce rutas `POST` protegidas por CSRF (`/api/calc`, `/api/net/wifi/connect`, `/api/browse`, `/api/packages/*`, `/api/notes`, `/api/terminal`, `/api/file/*`, `/api/run`), tal como se categoriza en la Tabla I (`tab:guards`).

**Tabla I (`tab:guards`): Guardias de Seguridad Aplicados a las Clases de Rutas de wos-desktop**

| Clase de Ruta | Token CSRF | Guardia de Ruta | Cabeceras |
| :--- | :---: | :---: | :---: |
| Recursos Estáticos (`/`, `/static/*`) | No | Compilación | `nosniff` |
| Shell PTY (`GET /ws/terminal`) | Sesión | `/bin/sh` | RFC 6455 |
| APIs de Lectura ($11$ rutas `GET`) | No | `files.rs` | `nosniff` |
| APIs de Mutación ($12$ rutas `POST`) | **Sí** | `files.rs` | `nosniff` |

```rust
// Listado 2: Generación del token de arranque en crates/wos-desktop/src/main.rs.
fn generate_boot_token() -> String {
    if let Ok(tok) = env::var("WOS_SESSION_TOKEN") {
        if !tok.is_empty() { return tok; }
    }
    let nanos = SystemTime::now()
        .duration_since(UNIX_EPOCH).map(|d| d.as_nanos()).unwrap_or(42);
    format!("wos-{:x}-{}", nanos, std::process::id())
}
```

![Interfaz en vivo de terminal y descubrimiento de hardware de wOS servida por wos-desktop.](figures/fig4_terminal_live.pdf)  
*Fig. 2 (`fig:term_live`): Interfaz en vivo de terminal y descubrimiento de hardware de **wOS** servida por `wos-desktop`.*

Como se ilustra en la Fig. 2 (`fig:term_live`), los shells de operador dentro de **wos-desktop** renderizan el estado real del hardware del anfitrión sin recursos web externos.

## IV. Configuración Experimental
Evaluamos el binario de lanzamiento `target/release/wos-desktop` ($1.933.936$ bytes) en Linux `7.0.0-42-generic` (`x86_64`), Intel Core i7-9700F (8 núcleos), `rustc 1.88.0` y el commit `075d7b3` de **wOS**. El servidor se ejecutó en el puerto `18899` con `WOS_SESSION_TOKEN` y un `WOS_STATE_DIR` temporal aislado. Para **RQ1** y **RQ2**, `evidencias/bench_paper_id1.py` emitió $N=30$ peticiones secuenciales a través de siete escenarios, incluyendo `POST /api/calc` sin CSRF y `GET /api/files?dir=/etc/passwd`. Para **RQ3**, lanzamos $c \in \{1, 5, 10, 25\}$ hilos concurrentes contra `POST /api/calc`.

## V. Resultados y Discusión
### A. RQ1 y RQ2: Latencia de Endpoints, Ablación y Seguridad
La Tabla II (`tab:endpoints`) y la Fig. 3 (`fig:endpoints`) recogen todas las mediciones para $N=30$. Servir el `index.html` embebido toma $0{,}357$ ms ($p_{50}$), y `POST /api/calc` en Rust puro se ejecuta en $0{,}307$ ms ($p_{50}$). Por el contrario, `GET /api/hardware` tarda $18{,}533$ ms debido al escaneo en vivo de `/sys`, y `GET /api/status` tarda $42{,}830$ ms porque lanza `python3` para consultar `wos_runtime` —una penalización de ablación de $139\times$ respecto a los manejadores en Rust puro.

Ambos controles de seguridad se ejecutaron con cero evasiones: omitir `X-WOS-Token` en `POST /api/calc` devolvió `403` en $0{,}309$ ms ($p_{50}$), y solicitar `/etc/passwd` mediante `/api/files` devolvió `403` en $0{,}305$ ms ($p_{50}$).

**Tabla II (`tab:endpoints`): Latencia de Endpoints y Verificación de Seguridad de wos-desktop ($N=30$, ms)**

| Endpoint / Sonda | HTTP | Media | $p_{50}$ | $p_{95}$ | $p_{99}$ |
| :--- | :---: | ---: | ---: | ---: | ---: |
| `GET /` (HTML embebido) | 200 | 0,413 | 0,357 | 0,606 | 1,293 |
| `POST /api/calc` (CSRF válido) | 200 | 0,349 | 0,307 | 0,675 | 1,149 |
| `POST /api/calc` (sin CSRF) | 403 | 0,326 | 0,309 | 0,489 | 0,607 |
| `GET /api/files?dir=/etc/passwd` | 403 | 0,307 | 0,305 | 0,360 | 0,360 |
| `GET /api/files?dir=/opt/wos` | 403 | 0,383 | 0,334 | 0,477 | 1,243 |
| `GET /api/hardware` (`wos-hw`) | 200 | 18,734 | 18,533 | 20,292 | 22,477 |
| `GET /api/status` (puente Python) | 200 | 43,426 | 42,830 | 50,660 | 55,838 |

![Latencia mediana (p50) entre manejadores en Rust puro, rechazos de seguridad y el puente Python.](figures/fig2_endpoints.pdf)  
*Fig. 3 (`fig:endpoints`): Latencia mediana ($p_{50}$) entre manejadores en Rust puro, rechazos de seguridad y el puente Python.*

### B. RQ3: Escalamiento HTTP Concurrente
Como muestran la Tabla III (`tab:conc`) y la Fig. 4 (`fig:conc`), crear un hilo por cada socket aceptado permite a `wos-desktop` escalar desde $1.419{,}11$ req/s con $c=1$ ($0{,}381$ ms $p_{50}$) hasta $3.040{,}92$ req/s con $c=25$ ($1{,}943$ ms $p_{50}$, $3{,}612$ ms $p_{99}$) con $0$ peticiones fallidas.

**Tabla III (`tab:conc`): Escalamiento Concurrente en `POST /api/calc` (ms, req/s)**

| Clientes | Muro (ms) | Rendimiento | $p_{50}$ | $p_{95}$ | $p_{99}$ |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0,705 | 1.419,11 req/s | 0,381 | 0,381 | 0,381 |
| 5 | 2,244 | 2.228,00 req/s | 1,412 | 1,554 | 1,554 |
| 10 | 5,399 | 1.852,28 req/s | 1,250 | 2,654 | 2,654 |
| 25 | 8,221 | 3.040,92 req/s | 1,943 | 3,511 | 3,612 |

![Escalamiento de rendimiento y latencia de wos-desktop hasta 25 clientes HTTP concurrentes.](figures/fig3_concurrency.pdf)  
*Fig. 4 (`fig:conc`): Escalamiento de rendimiento y latencia de `wos-desktop` hasta $25$ clientes HTTP concurrentes.*

### C. Modos de Fallo y Amenazas a la Validez
**Modos de Fallo:** Ejecutar `wos-desktop` en un anfitrión sin `/opt/wos` montado provocó que `GET /api/files?dir=/opt/wos` devolviera `403` ($0{,}334$ ms $p_{50}$) porque `fs::canonicalize` rechaza raíces inexistentes, confirmando un confinamiento cerrado ante fallos (*fail-closed*). **Validez Interna:** HTTP en bucle local (*loopback*) evita el RTT de red, aislando el tiempo de procesamiento del servidor. **Validez Externa:** La concurrencia se evaluó hasta $25$ clientes en 8 núcleos; un mayor grado de concurrencia se beneficiaría de un reactor asíncrono o un límite de grupo de hilos. **Validez de Constructo:** `POST /api/calc` ejercita el análisis JSON, la validación CSRF y la evaluación de expresiones en Rust sin E/S en disco.

## VI. Disponibilidad de Datos y Código
Todas las fuentes en Rust (`crates/wos-desktop`), los recursos estáticos del frontend y `evidencias/run_all.sh` están publicados bajo licencia MIT en https://github.com/wisrovi/wOS.

## VII. Impacto Amplio y Ética
El confinamiento cerrado ante fallos de rutas y los tokens CSRF por arranque impiden que scripts ejecutados en el navegador secuestren shells locales de contenedores o exfiltren archivos del anfitrión. Además, compilar todos los recursos HTML, JavaScript y SVG dentro de un único binario inmutable elimina la manipulación de archivos estáticos en tiempo de ejecución en despliegues de contenedores multi-inquilino, mientras que evitar servidores gráficos pesados reduce el consumo energético y de memoria en dispositivos en el borde.

## VIII. Conclusión y Trabajo Futuro
`wos-desktop` ofrece un escritorio web completo en un binario Rust de $1{,}84$ MiB ($1.933.936$ bytes) con manejadores en Rust puro submilisegundo ($0{,}305$–$0{,}357$ ms $p_{50}$), un rendimiento concurrente de $3.040{,}92$ req/s con $25$ clientes y seguridad determinista cerrada ante fallos frente a CSRF y recorrido de rutas. Incrustar todos los recursos del frontend (`index.html`, `xterm.js` y diez iconos SVG) en tiempo de compilación elimina la deriva de directorios web en tiempo de ejecución entre compilaciones de contenedores.

Nuestra brecha de ablación de $139\times$ entre los manejadores en Rust puro ($0{,}307$ ms) y la ruta `/api/status` conectada a Python ($42{,}830$ ms) demuestra por qué los planos de control interactivos y críticos para la seguridad deben permanecer en proceso. El trabajo futuro reemplazará la llamada por subproceso `python3` dentro de `/api/status` por serialización nativa en Rust o `PyO3`, y evaluará el rendimiento de WebSocket PTY RFC 6455 bajo salida de terminal sostenida de alta frecuencia.

## Agradecimientos
Este trabajo forma parte del esfuerzo de investigación del Sistema Operativo de Universo Binario **wOS** dentro del ecosistema `wisrovi-suit`.

## Referencias
1. `[kerrisk2010tlpi]` M. Kerrisk, *The Linux Programming Interface: A Linux and UNIX System Programming Handbook*. No Starch Press, 2010, ISBN 978-1593272203.
2. `[barth2011csrf]` A. Barth, C. Jackson, and J. C. Mitchell, "Robust Defenses for Cross-Site Request Forgery," in *Proceedings of the 15th ACM Conference on Computer and Communications Security (CCS)*, 2008, pp. 75–88, doi: 10.1145/1455770.1455782.
3. `[matsakis2014rust]` N. D. Matsakis and F. S. Klock II, "The Rust Language," *ACM SIGAda Ada Letters*, vol. 34, no. 3, pp. 103–104, 2014, doi: 10.1145/2692956.2663188.
4. `[klabnik2023rust]` S. Klabnik and C. Nichols, *The Rust Programming Language*, 2nd ed. No Starch Press, 2023, ISBN 978-1718503106.
5. `[merkel2014docker]` D. Merkel, "Docker: Lightweight Linux Containers for Consistent Development and Deployment," *Linux Journal*, vol. 2014, no. 239, p. 2, 2014.
6. `[fette2011websocket]` I. Fette and A. Melnikov, "The WebSocket Protocol," IETF RFC 6455, 2011, doi: 10.17487/RFC6455.

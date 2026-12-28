# Subsistemas Nativos de Escritorio en Rust en wOS: Análisis Empírico de Latencia en Análisis Aritmético, Telemetría Inalámbrica y Persistencia Local

**Autor:** William Steve Rodriguez Villamizar  
**Afiliación:** wisrovi-suit, Badajoz, Extremadura, España  
**Correo electrónico:** `wisrovi.rodriguez@gmail.com`

---

## Resumen

Los entornos de escritorio interactivos integrados en sistemas operativos ligeros en contenedores delegan con frecuencia operaciones de utilidad---como la evaluación de expresiones, la inspección de interfaces inalámbricas y la persistencia de notas rápidas---a scripts interpretados o subprocesos externos, incurriendo en severas penalizaciones de latencia de cola. Este artículo investiga y evalúa empíricamente los subsistemas nativos de utilidad en Rust implementados en `wos-desktop` dentro del sistema operativo `wOS`: un analizador aritmético científico de descenso recursivo con formateo multibase (`calc.rs`), una fachada de telemetría Wi-Fi y Bluetooth Low Energy (BLE) mediante invocación directa de `argv` (`net.rs`), y un punto de enlace de persistencia directa en archivo local (`/api/notes`). A lo largo de $N=30$ iteraciones medidas por carga de trabajo en Linux `7.0.0-42-generic` (`rustc 1.88.0`), la calculadora nativa en Rust alcanza una latencia mediana de $0{,}381\,\text{ms}$ ($\text{p95} = 0{,}884\,\text{ms}$, $\text{p99} = 1{,}647\,\text{ms}$), superando a una línea base equivalente en subproceso Python ($47{,}661\,\text{ms}$ de mediana) por un factor de $125{,}1\times$. Las lecturas y escrituras locales de notas se completan en $0{,}385\,\text{ms}$ y $0{,}445\,\text{ms}$ de mediana, respectivamente, mientras que `/api/net/status` finaliza en $31{,}846\,\text{ms}$ de mediana bajo sondeo en vivo del sistema operativo. Asimismo, las pruebas de frontera confirman el rechazo determinista HTTP 400 ante división por cero y un manejo seguro sin shell mediante `argv` literal para SSID con metacaracteres.

**Palabras clave:** Rust, Programación de Sistemas, Subsistemas de Escritorio, Descenso Recursivo, Aislamiento de Argv, Latencia de Cola, wOS.

---

## I. Introducción

Los espacios de trabajo modernos para desarrolladores en contenedores exponen cada vez más entornos de escritorio accesibles vía web para inspección rápida, diagnóstico y productividad ligera. Cuando los subsistemas de utilidad dependen del lanzamiento de intérpretes (p. ej., Python) por cada petición HTTP, la creación de procesos y el arranque del intérprete dominan los tiempos de respuesta, degradando la fluidez interactiva [1]. Por el contrario, compilar estos subsistemas directamente en un único demonio HTTP en Rust elimina la sobrecarga de `fork/exec` para cómputo y persistencia, a la vez que garantiza seguridad de memoria y paso de argumentos sin shell [2].

En `wOS` [3], el paquete `wos-desktop` sirve tanto el escritorio basado en navegador como un conjunto de puntos de enlace REST locales [4]. En lugar de delegar la evaluación aritmética, el descubrimiento del estado de red o la persistencia de notas a scripts externos, `wos-desktop` implementa tres subsistemas nativos dedicados: `calc.rs`, `net.rs` y `/api/notes` en `main.rs`.

### A. Justificación de la Línea: Investigación y Desarrollo (I+D)

Este estudio califica estrictamente como **Investigación y Desarrollo (I+D)** y no como Desarrollo puro (D) porque formula y contrasta empíricamente hipótesis cuantitativas que comparan la ejecución en proceso en Rust frente a líneas base de intérpretes en subproceso a lo largo de $N=30$ ejecuciones, caracteriza distribuciones de latencia de cola p50/p95/p99 bajo sondeo real en Linux `7.0.0-42-generic` y verifica el aislamiento de `argv` sin shell y los contratos de error ante entradas malformadas. No alcanza la categoría I+D+i porque el análisis por descenso recursivo, la eliminación de subprocesos y los vectores de argumentos directos al estilo `execve` son técnicas de sistemas consolidadas aplicadas y evaluadas rigurosamente dentro de un demonio Rust unificado.

---

## II. Trabajos Relacionados

Los scripts auxiliares interpretados siguen siendo habituales en consolas web embebidas en Linux debido a su rapidez de prototipado; sin embargo, Dean y Barroso [1] demostraron que incluso picos infrecuentes de latencia en los percentiles 95 y 99 degradan gravemente la experiencia interactiva del usuario. Matsakis y Klock [2] establecieron el modelo de propiedad de Rust como una alternativa de abstracción de coste cero frente a C/C++ para componentes de sistemas. El análisis clásico por descenso recursivo [5] proporciona una evaluación predecible $O(n)$ sin sobrecarga de generadores de analizadores externos, mientras que Feldman [6] destacó la importancia de dependencias de compilación y ejecución mínimas y autocontenidas en herramientas Unix.

---

## III. Arquitectura de Subsistemas en wOS

El binario `wos-desktop` integra tres subsistemas locales de utilidad tras un enrutador HTTP unificado en `crates/wos-desktop/src/main.rs`:

1. **Motor Aritmético y de Conversión de Bases (`calc.rs`):** Expone `eval_expr(input: &str) -> Result<f64, String>` y `format_bases(val: f64) -> (String, String, String)` mediante `POST /api/calc`, devolviendo representaciones decimal, binaria, hexadecimal y octal.
2. **Telemetría y Control Inalámbrico (`net.rs`):** Expone `get_quick_status() -> NetQuickStatus` (`GET /api/net/status`) y `connect_wifi(ssid: &str, password: &str)` (`POST /api/net/wifi/connect`) protegidos por `is_valid_ssid(ssid: &str)`.
3. **Persistencia Local de Notas (`main.rs`):** Gestiona `notes_path()` (`{state_dir}/notes.txt`) a través de `GET /api/notes` y `POST /api/notes` mediante E/S directa con `fs::read_to_string` y `fs::write`, sin motores de bases de datos externos.

La Tabla I resume los puntos de enlace REST expuestos por `wos-desktop` y sus módulos Rust de respaldo.

**Tabla I:** Puntos de Enlace REST Nativos Expuestos por `wos-desktop`.

| Punto de Enlace | Módulo | Operación Principal |
| :--- | :--- | :--- |
| `POST /api/calc` | `calc.rs` | Evaluación y formato de bases |
| `GET /api/net/status` | `net.rs` | Sondeo de telemetría Wi-Fi/BLE |
| `POST /api/net/wifi/connect` | `net.rs` | Unión `nmcli` con `argv` literal |
| `GET/POST /api/notes` | `main.rs` | E/S directa en `notes.txt` |

---

## IV. Metodología y Detalles de Implementación

### A. Calculadora Científica de Descenso Recursivo

A diferencia de las calculadoras basadas en `eval()` de lenguajes interpretados que exponen riesgos de ejecución arbitraria de código, `calc.rs` implementa un analizador acotado de descenso recursivo que soporta aritmética binaria (`+`, `-`, `*`, `/`, `%`, `^`), signos unarios (`+/-`), agrupación por paréntesis, literales de base (`0x`, `0b`, `0o`), constantes matemáticas (`pi`, `e`) y funciones científicas (`sin`, `cos`, `tan`, `sqrt`, `abs`, `ln`, `log`, `exp`, `fact`). La división por cero se captura explícitamente y se traduce en un error JSON HTTP 400 (`{"ok": false, "error": "Division by zero"}`). El Listado 1 muestra el contrato público en Rust evaluado por `wos-desktop`.

**Listado 1:** Firmas públicas en Rust en `calc.rs` y `net.rs`.
```rust
pub fn eval_expr(input: &str) -> Result<f64, String>
pub fn format_bases(val: f64) -> (String, String, String)
pub fn is_valid_ssid(ssid: &str) -> bool
pub fn connect_wifi(ssid: &str, password: &str)
    -> Result<String, String>
```

### B. Validación de SSID y Ejecución de Argv sin Shell

En `net.rs`, `get_quick_status()` lee el estado del kernel en `sysfs`/`procfs` e invoca `nmcli` cuando está presente. Para la asociación Wi-Fi, `is_valid_ssid()` impone cotas estructurales (no vacío, longitud $\le 64$ y ausencia de caracteres de control mediante `!c.is_control()`). De forma crucial, `connect_wifi()` evita por completo la invocación de shell pasando el SSID como un elemento literal de `argv` a `Command::new("/usr/bin/nmcli").args(...)`. En consecuencia, cargas con metacaracteres de shell como `evil;rm -rf /` no pueden desencadenar inyección de comandos y producen de manera determinista un error HTTP 400 cuando no existe un SSID coincidente.

---

## V. Configuración Experimental

Todas las pruebas de rendimiento se ejecutaron contra el binario compilado en modo release de `wos-desktop` (commit de git `03489b3`) en un anfitrión Linux real con kernel `7.0.0-42-generic` y `rustc 1.88.0`. Cada punto de enlace y carga base se midió a lo largo de $N=30$ iteraciones secuenciales usando instrumentación de reloj de pared `time.perf_counter()` en Python frente a una instancia viva de `wos-desktop` vinculada a `localhost`. No se emplearon cifras de latencia sintéticas ni simuladas; cada métrica se conserva en `evidencias/bench_paper_id5.json`. La Tabla II resume la configuración experimental.

**Tabla II:** Entorno Experimental y Configuración de Medición.

| Parámetro | Valor |
| :--- | :--- |
| Binario Objetivo | `wos-desktop` (release, `03489b3`) |
| Sistema Operativo | Linux `7.0.0-42-generic` |
| Compilador | `rustc 1.88.0` |
| Transporte | HTTP REST en `localhost` |
| Tamaño de Muestra | $N=30$ iteraciones secuenciales/carga |
| Instrumentación | Python `time.perf_counter()` |
| Artefacto | `evidencias/bench_paper_id5.json` |

---

## VI. Resultados Empíricos

La Tabla III resume las distribuciones de latencia observadas en las cinco cargas de trabajo medidas ($N=30$ cada una).

**Tabla III:** Distribuciones de Latencia Medidas ($N=30$, ms) en `wos-desktop`.

| Carga | Mín | Media | Desv. | p50 | p99 |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `calc_rust_api` | 0,308 | 0,453 | 0,253 | 0,381 | 1,647 |
| `notes_read_api` | 0,284 | 0,479 | 0,192 | 0,385 | 0,917 |
| `notes_write_api` | 0,314 | 0,601 | 0,365 | 0,445 | 2,219 |
| `net_status_api` | 26,104 | 32,892 | 6,167 | 31,846 | 52,473 |
| `calc_py_subproc` | 40,954 | 48,646 | 5,062 | 47,661 | 61,448 |

### A. Aceleración de la Calculadora frente a Subproceso Python

Evaluar `(128*4)+255/5` mediante `POST /api/calc` devuelve `result: 563.0` con `bin: "1000110011"`, `hex: "233"` y `oct: "1063"` en $0{,}381\,\text{ms}$ de mediana ($0{,}884\,\text{ms}$ p95). Lanzar un subproceso Python 3 nuevo para evaluar la misma expresión requiere $47{,}661\,\text{ms}$ de mediana ($58{,}171\,\text{ms}$ p95), lo que arroja una aceleración mediana de $125{,}1\times$ para la ejecución nativa en Rust. La Fig. 1 ilustra esta brecha de dos órdenes de magnitud.

![Comparación de latencia mediana (p50) entre los subsistemas nativos en Rust y la línea base en subproceso Python (N=30).](figures/fig1_subsystems_p50.pdf)  
*Fig. 1. Comparación de latencia mediana (p50) entre los subsistemas nativos en Rust y la línea base en subproceso Python ($N=30$).*

### B. Latencia de Cola y Persistencia Local

Como se muestra en la Fig. 2, `notes_read_api` ($0{,}385\,\text{ms}$ p50, $0{,}876\,\text{ms}$ p95) y `notes_write_api` ($0{,}445\,\text{ms}$ p50, $1{,}091\,\text{ms}$ p95) mantienen un rendimiento mediano submilisegundo con cotas de cola estrechas junto a `calc_rust_api` ($0{,}884\,\text{ms}$ p95). En contraste, `net_status_api` presenta una mediana de $31{,}846\,\text{ms}$ ($48{,}403\,\text{ms}$ p95) porque invoca el descubrimiento inalámbrico del sistema operativo (`nmcli` y `sysfs`/`procfs`) sobre cinco claves de telemetría (`ble_adapters`, `ble_available`, `wifi_iface`, `wifi_networks`, `wifi_state`).

![Distribución de latencia de cola (p50, p95, p99) para los subsistemas en proceso en Rust (calc.rs, lectura de notas y escritura de notas, N=30).](figures/fig2_subsystems_tails.pdf)  
*Fig. 2. Distribución de latencia de cola (p50, p95, p99) para los subsistemas en proceso en Rust (`calc.rs`, lectura de notas y escritura de notas, $N=30$).*

### C. Validación de Casos Límite e Interfaz en Vivo

La Tabla IV documenta los contratos verificados de error HTTP 400 observados bajo entradas malformadas o adversarias, mientras que la Fig. 3 muestra la captura en vivo de las ventanas de Calculadora y Notas de `wos-desktop` respaldadas por los puntos de enlace del subsistema.

**Tabla IV:** Contratos de Manejo de Errores Verificados en `wos-desktop`.

| Caso de Prueba | HTTP | Carga / Comportamiento Observado |
| :--- | :--- | :--- |
| `1/0` (`/api/calc`) | 400 | `"Division by zero"` (`ok: false`) |
| `evil;rm -rf /` | 400 | `"Error: No network with SSID 'evil;rm -rf /' found."` |

![Captura en vivo de wos-desktop mostrando las ventanas de Calculadora y Notas respaldadas por /api/calc y /api/notes.](figures/fig3_calc_notes_live.pdf)  
*Fig. 3. Captura en vivo de `wos-desktop` mostrando las ventanas de Calculadora y Notas respaldadas por `/api/calc` y `/api/notes`.*

---

## VII. Discusión

La evidencia empírica confirma que integrar la lógica de utilidad en Rust elimina el arranque del intérprete como fuente dominante de latencia. Mientras que `calc.rs` y `/api/notes` permanecen estrictamente acotados por CPU y caché de páginas ($\le 2{,}219\,\text{ms}$ incluso en p99), `net.rs` está acotado por la enumeración inalámbrica externa mediante `nmcli` ($31{,}846\,\text{ms}$ de mediana). Desacoplar el sondeo de `net.rs` de los renderizados síncronos de interfaz asegura que los escaneos inalámbricos nunca bloqueen las interacciones aritméticas o de notas.

---

## VIII. Amenazas a la Validez

**Validez Interna:** Las pruebas secuenciales en `localhost` evitan la contención de bloqueos multicliente, y la caché de páginas del sistema operativo calienta `notes.txt` tras la primera iteración. **Validez Externa:** La latencia de telemetría inalámbrica (`/api/net/status`) depende del hardware Wi-Fi/BLE activo en el anfitrión y de la disponibilidad de `nmcli`; contenedores sin interfaz gráfica ni radios devolverán listas vacías más rápido. **Validez de Constructo:** Comparar HTTP en proceso frente a un subproceso Python nuevo aísla la sobrecarga de creación del intérprete en lugar del rendimiento de un demonio Python persistente.

---

## IX. Trabajo Futuro

Futuras iteraciones de `wos-desktop` pueden sustituir el sondeo externo mediante `nmcli` en `net.rs` por sockets Netlink (`nl80211`) directos para reducir la latencia mediana de `/api/net/status` por debajo de $5\,\text{ms}$, e incorporar semántica atómica de escritura y renombrado con bloqueo consultivo de archivos en `/api/notes`.

---

## X. Conclusión

Este artículo presentó y evaluó los subsistemas nativos de utilidad en Rust de `wOS` (`calc.rs`, `net.rs` y `/api/notes`). A lo largo de $N=30$ mediciones reales por carga de trabajo, la ejecución en proceso en Rust logra una evaluación aritmética mediana de $0{,}381\,\text{ms}$ ($125{,}1\times$ más rápida que un subproceso Python) y persistencia de notas submilisegundo, garantizando además una validación determinista HTTP 400 frente a división por cero y un manejo seguro sin shell mediante `argv` literal para SSID con metacaracteres.

---

## Referencias

1. J. Dean y L. A. Barroso, "The Tail at Scale," en *Communications of the ACM*, vol. 56, n.º 2, pp. 74–80, 2013. doi: `10.1145/2408776.2408794`.
2. N. D. Matsakis y F. S. Klock II, "The Rust Language," en *Proceedings of the 2014 ACM SIGAda Annual Conference on High Integrity Language Technology (HILT)*, pp. 103–104, 2014. doi: `10.1145/2663171.2663188`.
3. W. S. Rodriguez Villamizar, "wOS: Zero-Base Polyglot Container and Bare-Metal Operating System," 2026. [En línea]. Disponible: `https://github.com/wisrovi/wOS`.
4. R. T. Fielding, M. Nottingham y J. Reschke, "RFC 9110: HTTP Semantics," IETF, 2022.
5. A. V. Aho, M. S. Lam, R. Sethi y J. D. Ullman, *Compilers: Principles, Techniques, and Tools*, 2.ª ed. Addison-Wesley, 2006.
6. S. I. Feldman, "Make—A Program for Maintaining Computer Programs," en *Software: Practice and Experience*, vol. 9, n.º 4, pp. 255–265, 1979. doi: `10.1002/spe.4380090402`.

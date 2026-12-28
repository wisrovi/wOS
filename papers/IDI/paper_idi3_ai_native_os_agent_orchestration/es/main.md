# Orquestación de Sistema Operativo Nativa para IA en wOS: Herramientas MCP JSON-RPC 2.0 Deterministas, Perfiles Declarativos y Habilidades Agénticas

**Autor:** William Steve Rodriguez Villamizar  
**Afiliación:** wisrovi-suit, Badajoz, Extremadura, España  
**Correo electrónico:** `wisrovi.rodriguez@gmail.com`

## Resumen

Los sistemas operativos tradicionales tratan a los agentes de inteligencia artificial como scripts externos en espacio de usuario que extraen información de salidas de shell no estructuradas, lo que provoca un análisis frágil y un descubrimiento no determinista del entorno. Este artículo presenta y evalúa la capa de orquestación nativa para IA de `wOS`, que integra un servidor stdio JSON-RPC 2.0 del Model Context Protocol (MCP) (`wos-mcp` v0.1.0), cinco perfiles de ejecución declarativos en TOML y 21 descriptores estructurados de habilidades agénticas ($31\,126\text{ bytes}$ en total) como primitivas de primer nivel del sistema operativo. Medido a lo largo de $N=30$ invocaciones JSON-RPC 2.0 en vivo dentro del contenedor `wisrovi/wos:v0.1.0-python3.15` sobre Docker `29.1.3`, el apretón de manos del protocolo (`initialize`) y el descubrimiento de herramientas (`tools/list`) se completan con una latencia mediana en caliente de $0,086\text{ ms}$ y $0,073\text{ ms}$ (con un valor atípico p99 de arranque en frío de $307,799\text{ ms}$ en el primer `initialize`). La inspección tipada del sistema (`wos_system_status`), el escaneo de hardware (`wos_scan_hardware`) y las comprobaciones declarativas de disponibilidad de perfiles (`wos_check_project`) se ejecutan en una mediana de $2,924\text{ ms}$ a $3,539\text{ ms}$ ---ofreciendo esquemas JSON estructurados y pruebas de capacidad de hardware con solo $1,36\text{ ms}$ de diferencia respecto al raspado de shell POSIX no tipado ($1,568\text{ ms}$ de mediana)---, mientras que las llamadas inválidas devuelven de forma determinista los códigos de error JSON-RPC `-32601`, `-32602` y `-32700`.

**Palabras clave:** Sistema Operativo Nativo para IA, Model Context Protocol, JSON-RPC 2.0, Habilidades Agénticas, Perfiles Declarativos, wOS.

## 1. Introducción

Los agentes basados en Modelos de Lenguaje de Gran Escala (LLM) actúan cada vez más como ingenieros de software autónomos y diagnosticadores de hardware [yao2023react, xi2025rise]. Sin embargo, los sistemas operativos POSIX convencionales exponen el estado del sistema principalmente mediante flujos de texto orientados a humanos (`uname`, `nproc`, `ls`) cuyo formato varía entre distribuciones. En consecuencia, los agentes desperdician tokens de contexto y sufren fallos de análisis al verificar la disponibilidad del entorno, malinterpretando a menudo binarios ausentes o controladores de hardware incompatibles hasta que falla la ejecución.

`wOS` [wos_repo_2026] aborda esta brecha arquitectónica integrando la orquestación de agentes legible por máquina directamente en la distribución del sistema operativo: un servidor MCP nativo (`wos_runtime/mcp_server.py`) [anthropic2024mcp], inspección tipada de hardware y SO respaldada por Rust [matsakis2014rust], validadores declarativos de perfiles TOML (`validate_profile_hardware`) y 21 especificaciones integradas de habilidades agénticas. Al elevar el descubrimiento del entorno a una primitiva del SO regida por esquemas, `wOS` desacopla el razonamiento del agente de heurísticas frágiles de shell.

### 1.1 Justificación de la Vía: Investigación, Desarrollo e Innovación (I+D+i)

Este trabajo califica como **Investigación, Desarrollo e Innovación (I+D+i)** porque introduce un paradigma arquitectónico transferible a nivel de sistema operativo ---el *Sistema Operativo Nativo para IA*--- en el que los contratos MCP tipados en JSON-RPC 2.0, las pruebas previas de capacidad de hardware (`ready: true/false`) y los manifiestos versionados de habilidades agénticas se codiseñan como primitivas nativas del contenedor en lugar de añadirse como scripts externos de usuario. Más allá de la ingeniería (D) y la evaluación de ablación y línea base con $N=30$ (I+D), establece un modelo generalizable de descubrimiento del SO centrado en contratos que elimina el raspado frágil de shell.

## 2. Trabajos Relacionados y Comparativa con el Estado del Arte

Yao et al. [yao2023react] formalizaron los bucles intercalados de razonamiento y acción (ReAct) para el uso de herramientas en LLM, y Xi et al. [xi2025rise] revisaron las arquitecturas de orquestación multiagente. Aunque el Model Context Protocol (MCP) [anthropic2024mcp] y JSON-RPC 2.0 [jsonrpc2010] estandarizan el descubrimiento y la invocación de herramientas, los despliegues existentes suelen envolver APIs SaaS externas o repositorios individuales sobre imágenes Linux genéricas. En consecuencia, los agentes siguen dependiendo de comandos shell POSIX ad hoc cuyos formatos de salida varían entre distribuciones, obligando a mantener expresiones regulares frágiles y a consumir turnos extra de razonamiento LLM para recuperarse de errores de análisis. La Tabla 1 (`tab:sota`) contrasta `wOS` frente al raspado de shell POSIX y los envoltorios MCP externos en contratos de salida, pruebas de capacidad de hardware y disponibilidad de habilidades en imagen.

*Tabla 1: Comparativa con el Estado del Arte para Descubrimiento de Agentes en el SO (`tab:sota`).*

| Enfoque | Contrato | Prueba HW | Habilidades |
| :--- | :--- | :--- | :--- |
| Shell POSIX | Texto no estructurado | Manual | Ninguna |
| MCP Externo | JSON tipado (app) | Ninguna | Externas al SO |
| `wOS` Nativo IA | JSON-RPC 2.0 tipado | Bool `ready` | 21 ($31\,126\text{ B}$) |

## 3. Arquitectura del Sistema Operativo Nativo para IA

Como se muestra en la Fig. 1 (`fig:arch`), `wOS` organiza la orquestación de agentes en tres capas deterministas:

1. **Bus Stdio JSON-RPC 2.0 (`wos-mcp` v0.1.0):** Expone `initialize`, `tools/list` y `tools/call` sobre entrada/salida estándar sin abrir puertos de red.
2. **Herramientas Tipadas de Introspección del SO:** `wos_system_status`, `wos_scan_hardware` y `wos_check_project` devuelven cargas útiles JSON tipadas que describen la salud del SO, la topología de hardware y la disponibilidad del perfil.
3. **Perfiles Declarativos y Habilidades Agénticas:** Cinco perfiles TOML (`suite-wisrovi`, `neuralforge-mlops`, `esp32-aura-iot`, `data-fabric` y `process-audio`) y 21 archivos de habilidades ($31\,126\text{ bytes}$) codifican flujos de trabajo de dominio directamente en la imagen, permitiendo a los agentes descubrir capacidades del SO sin descargas externas.

![Arquitectura de orquestación nativa para IA en tres capas en wOS que conecta agentes LLM con herramientas MCP stdio, perfiles TOML y 21 manifiestos de habilidades.](figures/fig1_ai_native_arch.pdf)
*Figura 1: Arquitectura de orquestación nativa para IA en tres capas en `wOS` que conecta agentes LLM con herramientas MCP stdio, perfiles TOML y 21 manifiestos de habilidades (`fig:arch`).*

## 4. Contratos de Protocolo y Semántica de Errores

Cada interacción con `wos-mcp` se adhiere estrictamente a JSON-RPC 2.0 [jsonrpc2010]. Las peticiones incluyen una cadena de versión `jsonrpc` (`"2.0"`), un identificador `id` numérico o nulo, un nombre de método `method` y parámetros estructurados `params`. El Listado 1 (`lst:mcp_err`) resume los tres contratos de error verificados: `-32601` cuando un agente invoca una herramienta no registrada (`nonexistent_tool`), `-32602` cuando se proporciona un parámetro inválido o perfil desconocido (`nonexistent-profile`), y `-32700` cuando un JSON malformado provoca un error de análisis sintáctico. Las tres rutas de error devuelven diagnósticos estructurados sin interrumpir el bucle stdio persistente.

Además de los códigos de error, `wos_check_project` delega en `validate_profile_hardware` dentro de `wos_runtime/profiles.py`, cruzando los campos declarativos del TOML (`required_capabilities` y `preferred_drivers`) con `wos_sys.scan_hardware()["readiness"]` para emitir un veredicto booleano determinista `ready`.

```json
{"jsonrpc":"2.0","id":999,"error":{"code":-32601,"message":"Unknown tool: nonexistent_tool"}}
{"jsonrpc":"2.0","id":1000,"error":{"code":-32602,"message":"Unknown profile: nonexistent-profile"}}
{"jsonrpc":"2.0","id":null,"error":{"code":-32700,"message":"Expecting property name..."}}
```
*Listado 1: Contratos de error JSON-RPC 2.0 verificados en `wos-mcp` (`lst:mcp_err`).*

## 5. Configuración Experimental

Todas las mediciones se recopilaron dentro del contenedor en vivo `wisrovi/wos:v0.1.0-python3.15` sobre Docker Engine `29.1.3` (commit de git `03489b3`). Un arnés stdio persistente en el anfitrión lanzó el servidor MCP contenerizado y emitió $N=30$ peticiones JSON-RPC 2.0 secuenciales por método (`initialize`, `tools/list`, `wos_scan_hardware`, `wos_system_status`) y por perfil declarativo (`suite-wisrovi`, `neuralforge-mlops`, `esp32-aura-iot`, `data-fabric`, `process-audio`) junto con $N=30$ sondas shell POSIX no tipadas (`uname -a && nproc && ls /usr/local/bin`). Las latencias de ida y vuelta de reloj de pared se registraron mediante `time.perf_counter()`, separando la inicialización en frío de la primera llamada de las invocaciones posteriores en caliente. Todas las distribuciones en bruto y salidas de contratos están archivadas en `evidencias/bench_paper_idi3.json`.

## 6. Resultados Empíricos

### 6.1 Ciclo de Vida Frío/Caliente y Ablación con Línea Base POSIX

La Tabla 2 (`tab:mcp_ops`) y la Fig. 2 (`fig:mcp_stdio`) presentan las distribuciones de latencia ($N=30$) entre capas del protocolo. La primera llamada `initialize` incurre en un valor atípico de arranque en frío p99 de $307,799\text{ ms}$, tras el cual `initialize` en caliente ($0,086\text{ ms}$ p50) y `tools/list` ($0,073\text{ ms}$ p50) se ejecutan por debajo de $100\text{ }\mu\text{s}$. La llamada tipada `wos_scan_hardware` ($2,924\text{ ms}$ p50, $3,619\text{ ms}$ p99) solo añade $1,356\text{ ms}$ sobre el raspado de shell POSIX no tipado ($1,568\text{ ms}$ p50, $4,234\text{ ms}$ p99), eliminando el análisis por expresiones regulares y logrando menor latencia de cola. Por su parte, `wos_system_status` ($3,503\text{ ms}$ p50, $12,258\text{ ms}$ p99) agrega métricas más amplias de salud del SO en una única carga JSON tipada.

*Tabla 2: Ablación de Capas MCP Stdio frente a Línea Base POSIX ($N=30$, ms) (`tab:mcp_ops`).*

| Método / Línea Base | Mín | Media | Desv. | p50 | p99 |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `tools/list` | 0,043 | 0,074 | 0,022 | 0,073 | 0,137 |
| `initialize` | 0,052 | 10,344 | 56,180 | 0,086 | 307,799 |
| `posix_shell_scrape` | 1,434 | 1,731 | 0,540 | 1,568 | 4,234 |
| `wos_scan_hardware` | 2,434 | 2,949 | 0,315 | 2,924 | 3,619 |
| `wos_system_status` | 2,974 | 3,737 | 1,631 | 3,503 | 12,258 |

![Latencia de ida y vuelta MCP stdio frente a la línea base POSIX no tipada dentro de wisrovi/wos:v0.1.0-python3.15 (N=30).](figures/fig2_mcp_stdio.pdf)
*Figura 2: Latencia de ida y vuelta MCP stdio frente a la línea base POSIX no tipada dentro de `wisrovi/wos:v0.1.0-python3.15` ($N=30$) (`fig:mcp_stdio`).*

### 6.2 Verificación Declarativa de Disponibilidad de Perfiles

La Tabla 3 (`tab:profiles`) y la Fig. 3 (`fig:contracts`) resumen las evaluaciones de `wos_check_project` en los cinco perfiles TOML ($N=30$ cada uno). Tres perfiles (`suite-wisrovi`, `data-fabric` y `process-audio`) informan `ready=true` dentro de `v0.1.0-python3.15`, mientras que `neuralforge-mlops` y `esp32-aura-iot` informan de forma determinista `ready=false` debido a la ausencia de cadenas de herramientas de GPU/embebidos. La latencia mediana se mantiene estrechamente agrupada entre $3,411$ y $3,539\text{ ms}$.

*Tabla 3: Disponibilidad y Latencia de Perfiles Declarativos ($N=30$, ms) (`tab:profiles`).*

| Perfil | Listo | Media | Desv. | p50 | p99 |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `suite-wisrovi` | `true` | 3,540 | 0,310 | 3,539 | 4,531 |
| `neuralforge-mlops` | `false` | 3,469 | 0,186 | 3,487 | 3,886 |
| `esp32-aura-iot` | `false` | 3,594 | 0,391 | 3,521 | 4,690 |
| `data-fabric` | `true` | 3,539 | 0,325 | 3,522 | 4,667 |
| `process-audio` | `true` | 3,465 | 0,289 | 3,411 | 4,569 |

![Latencia de verificación de disponibilidad de perfiles declarativos (p50, p95, p99) en los cinco perfiles TOML (N=30).](figures/fig3_mcp_contracts.pdf)
*Figura 3: Latencia de verificación de disponibilidad de perfiles declarativos (p50, p95, p99) en los cinco perfiles TOML ($N=30$) (`fig:contracts`).*

## 7. Discusión

Integrar `wos-mcp` directamente en la imagen del contenedor transforma la validación del entorno de una tarea propensa a errores de análisis de shell en un contrato tipado JSON-RPC 2.0 de $3,5\text{ ms}$. Además, empaquetar 21 descriptores de habilidades agénticas ($31\,126\text{ bytes}$) junto con el entorno de ejecución garantiza que cualquier agente de codificación compatible descubra flujos de trabajo específicos de dominio sin peticiones de red externas. Frente al raspado de shell POSIX no tipado ($1,568\text{ ms}$ de mediana), la inspección tipada de hardware (`wos_scan_hardware`, $2,924\text{ ms}$ de mediana) introduce únicamente $1,356\text{ ms}$ de sobrecarga de serialización, garantizando conformidad determinista de esquema y eliminando el análisis por expresiones regulares dependientes de la distribución. Asimismo, las comprobaciones previas de disponibilidad de perfiles (`wos_check_project`) desacoplan la verificación de capacidades de la ejecución de la aplicación, permitiendo fallar rápido ante la falta de GPU o cadenas de herramientas embebidas antes de lanzar flujos agénticos costosos.

Desde el punto de vista operativo, la semántica determinista de errores (`-32601`, `-32602`, `-32700`) también evita fallos silenciosos y bucles de reintento ilimitados cuando un agente alucina un nombre de herramienta, pasa un identificador de perfil desconocido o emite un JSON malformado. Dado que el bucle stdio permanece activo ante peticiones inválidas, el orquestador puede inspeccionar de inmediato la carga útil de error estructurada y autocorregirse dentro de la misma sesión de contenedor sin sufrir otra penalización de arranque en frío de $307,799\text{ ms}$.

## 8. Amenazas a la Validez

- **Validez Interna:** Las pruebas de rendimiento se midieron sobre una única tubería stdio persistente tras el lanzamiento del proceso, amortizando el arranque de Python a lo largo de $N=30$ llamadas (reflejado en el valor atípico p99 de arranque en frío de $307,799\text{ ms}$ de `initialize`). El acceso concurrente multiagente sobre una tubería stdio compartida requiere un multiplexor externo.
- **Validez Externa:** La visibilidad del hardware contenerizado depende de los descriptores `/sys` montados por el entorno de ejecución anfitrión, por lo que los despliegues en *bare-metal* pueden exhibir perfiles de latencia distintos en el escaneo de hardware.
- **Validez de Constructo:** En concreto, `wos_check_project` (`validate_profile_hardware` en `wos_runtime/profiles.py`) valida `required_capabilities` y `preferred_drivers` a partir de `wos_sys.scan_hardware()["readiness"]` en lugar de ejecutar cargas de trabajo completas en espacio de usuario de extremo a extremo.

## 9. Trabajo Futuro

Las versiones futuras expondrán el bus MCP sobre un socket de dominio Unix local con limitación de tasa mediante cubo de tokens para soportar sesiones multiagente concurrentes sin multiplexación stdio externa. Adicionalmente, planeamos ampliar `wos_check_project` para emitir parches de remediación estructurados cuando un perfil informe `ready=false` y evaluar la varianza del escaneo de hardware en *bare-metal* junto a los descriptores `/sys` contenerizados.

## 10. Conclusión

Este artículo presentó la capa de orquestación nativa para IA de `wOS`, combinando un servidor MCP stdio JSON-RPC 2.0 (`wos-mcp` v0.1.0), cinco perfiles de ejecución declarativos en TOML y 21 manifiestos estructurados de habilidades agénticas ($31\,126\text{ bytes}$). Las pruebas en contenedor en vivo ($N=30$) dentro de `wisrovi/wos:v0.1.0-python3.15` confirman $0,073\text{ ms}$ en descubrimiento de herramientas en caliente, $0,086\text{ ms}$ en apretón de manos en caliente (valor atípico p99 en frío de $307,799\text{ ms}$), $2,924\text{--}3,539\text{ ms}$ en introspección tipada de SO y perfiles dentro de $1,36\text{ ms}$ del raspado shell POSIX no tipado, y contratos de error deterministas `-32601`/`-32602`/`-32700`, estableciendo una base reproducible para flujos de trabajo autónomos de agentes a nivel de sistema operativo.

## Referencias

- **[anthropic2024mcp]** Anthropic, "Model Context Protocol (MCP) Specification," https://modelcontextprotocol.io, 2024.
- **[jsonrpc2010]** JSON-RPC Working Group, "JSON-RPC 2.0 Specification," https://www.jsonrpc.org/specification, 2010.
- **[yao2023react]** S. Yao, J. Zhao, D. Yu, N. Du, I. Shafran, K. Narasimhan, and Y. Cao, "ReAct: Synergizing Reasoning and Acting in Language Models," *International Conference on Learning Representations (ICLR)*, 2023. DOI: `10.48550/arXiv.2210.03629`
- **[xi2025rise]** Z. Xi, W. Chen, X. Guo, et al., "The Rise and Potential of Large Language Model Based Agents: A Survey," *Science China Information Sciences*, vol. 68, no. 2, p. 121101, 2025. DOI: `10.1007/s11432-024-4222-0`
- **[wos_repo_2026]** W. S. Rodriguez Villamizar, "wOS: Zero-Base Polyglot Container and Bare-Metal Operating System," https://github.com/wisrovi/wOS, 2026.
- **[matsakis2014rust]** N. D. Matsakis and F. S. Klock II, "The Rust Language," in *Proceedings of the 2014 ACM SIGAda Annual Conference on High Integrity Language Technology (HILT)*, pp. 103–104, 2014. DOI: `10.1145/2663171.2663188`

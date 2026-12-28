# Verdad de Hardware Determinista para Agentes de IA Autónomos: Descubrimiento Zero-Copy en Sysfs del Kernel mediante Rust, PyO3 y Model Context Protocol

**Autor:** William Steve Rodriguez Villamizar (wisrovi rodriguez)  
**Afiliación:** AI Leader & Solutions Architect, wisrovi-suit (`https://github.com/wisrovi/w-cli`)  
**Ubicación:** Badajoz, Extremadura, España  
**Correo:** `wisrovi.rodriguez@gmail.com`

---

## Resumen

Los agentes LLM autónomos que operan en nodos Linux de borde y MLOps fallan habitualmente cuando dependen de scraping frágil de shell o de telemetría simulada en contenedores para inferir las capacidades del anfitrión. Presentamos la pila de descubrimiento determinista de hardware de **wOS**: un escáner en Rust seguro en memoria (`wos-hw`) que lee directamente `/sys` y `/proc` de Linux, expuesto en proceso a Python 3.15.3 mediante `PyO3` (`wos_sys`) y servido a los agentes sobre JSON-RPC 2.0 (`wos-mcp`). A lo largo de $N=30$ ejecuciones reales en un anfitrión Intel i7-9700F de 8 núcleos con una GPU NVIDIA, `wos_sys.scan_hardware()` alcanza una latencia mediana de $2,929\text{ ms}$ ($p_{95}=10,839\text{ ms}$) y `wos-mcp` responde en $2,939\text{ ms}$ ($p_{95}=3,802\text{ ms}$), reduciendo la latencia mediana de descubrimiento en un $88,5\%$ frente a la invocación de utilidades estándar del sistema operativo mediante `subprocess` de Python ($25,625\text{ ms}$). Bajo 25 trabajadores concurrentes, `wos-cli` sostiene $221,9\text{ req/s}$ mientras rechaza limpiamente sondas de perfil con recorrido de rutas (*path traversal*) mediante el error JSON-RPC `-32602`.

**Palabras Clave:** Rust, PyO3, Linux sysfs, Model Context Protocol, Telemetría Determinista, Agentes de IA, wOS

---

## I. Introducción

Los modelos de lenguaje aumentados con herramientas [1], [2] despachan cada vez más trabajos de entrenamiento en GPU, tuberías de DSP de audio y flasheos de firmware IoT en anfitriones Linux. En distribuciones mínimas o en contenedores, los agentes suelen sondear el hardware ejecutando `lspci`, `lsusb`, `lsblk` o `ip` en un subproceso y analizando texto no estructurado. Este patrón falla de dos maneras: (i) las imágenes mínimas `FROM scratch` omiten herramientas heredadas de espacio de usuario, y (ii) los analizadores de texto se rompen entre configuraciones regionales y versiones de controladores, provocando que los agentes alucinen disponibilidad de CUDA o puertos serie.

Para eliminar esta brecha en **wOS**, reemplazamos el scraping ad-hoc de shell por una tubería tipada y sin simulaciones (*zero-mock*) construida desde el kernel hacia arriba. Un único crate de Rust (`wos-hw`) inspecciona `/sys` [3] y `/proc` [4], [5] en ocho subsistemas, se compila en una extensión nativa `PyO3` (`wos_sys`) para Python 3.15.3 y alimenta un servidor JSON-RPC 2.0 (`wos-mcp`) que exige contratos declarativos de hardware en TOML antes de ejecutar cargas de trabajo.

**Justificación del Eje (I+D+i):** Este trabajo califica como Investigación, Desarrollo e Innovación (**I+D+i**) porque avanza más allá del desarrollo de sistemas estándar al introducir una *capa formal de contrato de hardware previo al vuelo* directamente dentro de la frontera MCP de un sistema operativo nativo para IA. Como se muestra en la Tabla I, los marcos previos de uso de herramientas y entornos de contenedores tratan la telemetría del anfitrión como un efecto secundario externo y no estructurado, en lugar de una primitiva determinista y segura en memoria del kernel al agente.

Evaluamos tres preguntas de investigación sobre hardware real del anfitrión:
- **RQ1 (Latencia y Determinismo):** ¿Cuánta latencia y varianza ahorra el escaneo directo de `sysfs` en Rust mediante `PyO3`/`wos-mcp` frente a la orquestación estándar de utilidades con `subprocess` en Python?
- **RQ2 (Escalabilidad Concurrente):** ¿Cómo escala `wos-hw` bajo $1$ a $25$ solicitudes concurrentes de descubrimiento?
- **RQ3 (Seguridad de Contratos y Casos Límite):** ¿Cómo se comporta la pila cuando falta hardware (p. ej., sin UART serie) o cuando un agente envía nombres de perfil malformados?

---

## II. Trabajos Relacionados

Linux expone la topología de dispositivos y los controladores del kernel enlazados a través de `sysfs` [3] y `procfs` [4]. Motores de contenedores como Docker [6] montan estos sistemas de archivos virtuales en espacios de nombres aislados, pero las herramientas de espacio de usuario siguen dependiendo de utilidades en C (`pciutils`, `usbutils`) que carecen de esquemas tipados.

En el ámbito de la IA, ReAct [1] y Toolformer [2] establecieron la invocación estructurada de herramientas para LLMs, mientras que Rust [7], [8] proporciona enlaces de sistemas seguros en memoria sin pausas de recolección de basura. La Tabla I contrasta nuestro enfoque frente a las líneas base existentes.

**TABLA I: Comparación Frente a Líneas Base de Telemetría del Estado del Arte**

| Enfoque | Esquema Tipado | Cero Subproc | MCP Nativo | Compuerta Pre-Vuelo |
| :--- | :---: | :---: | :---: | :---: |
| Shell (`lspci`/`lsusb`) | No | No | No | No |
| Python `psutil`/`os` | Parcial | Sí | No | No |
| Wrappers MCP Genéricos | Sí | No | Sí | No |
| **wOS (`wos-hw`+`mcp`)** | **Sí** | **Sí** | **Sí** | **Sí (TOML)** |

---

## III. Arquitectura Propuesta y Metodología

La Fig. 1 ilustra la tubería de cuatro capas implementada en **wOS**.

![Fig. 1. Pila determinista de descubrimiento de hardware en cuatro capas desde /sys de Linux hasta wos-mcp.](figures/fig1_architecture.pdf)

### A. Escáner Rust Directo al Kernel (`wos-hw`)

`wos-hw` expone `scan_sysfs(sys_root: &Path)` a través de ocho módulos: `pci`, `usb`, `serial`, `gpu`, `audio`, `net`, `block` y `sysfs`. Recopila los controladores del kernel enlazados únicos en un `BTreeSet` y calcula cuatro indicadores booleanos de disponibilidad:

$$R = \langle r_{\text{gpu}}, r_{\text{audio}}, r_{\text{iot}}, r_{\text{net}} \rangle \quad (1)$$

donde $r_{\text{gpu}}$ se cumple si y solo si al menos una GPU reporta disponibilidad CUDA, $r_{\text{audio}}$ si existen tarjetas ALSA, $r_{\text{iot}}$ si existen nodos serie USB/UART y $r_{\text{net}}$ si una interfaz de red no *loopback* tiene `operstate == "up"`.

### B. Puente Python Zero-Copy (`wos_sys`) y `wos-mcp`

`crates/wos-sys` compila `wos-hw` mediante `PyO3` y `maturin` en `wos_sys`, exponiendo `scan_hardware()` y los selectores de subsistemas directamente a Python 3.15.3. Encima, `wos_runtime/mcp_server.py` implementa JSON-RPC 2.0 sobre `stdio` (`protocolVersion: 2024-11-05`) con tres herramientas: `wos_system_status`, `wos_scan_hardware` y `wos_check_project`. Dado un perfil de carga de trabajo $P \in \mathcal{P}$ de `profiles/*.toml`, `wos_check_project` aplica el contrato previo al vuelo:

$$\text{Allow}(P, M) \iff P \in \mathcal{P} \;\land\; \forall d \in \text{Req}(P), \; d \in M.\text{drivers} \quad (2)$$

Si $P \notin \mathcal{P}$, el servidor aborta de inmediato con el código de error JSON-RPC `-32602` sin tocar el sistema de archivos.

**Listado 1: Comprobación de contrato previo al vuelo en `wos_runtime/mcp_server.py`.**

```python
if name == "wos_check_project":
    profiles = load_profiles()
    prof_name = args.get("profile", "")
    if prof_name not in profiles:
        return {"jsonrpc": "2.0", "id": req_id,
                "error": {"code": -32602,
                          "message": f"Unknown profile: {prof_name}"}}
    payload = validate_profile_hardware(
        profiles[prof_name], wos_sys.scan_hardware())
```

**Listado 2: Agregación determinista de controladores en `crates/wos-hw/src/lib.rs`.**

```rust
let mlops_gpu_ready = gpus.iter().any(|g| g.cuda_ready);
let audio_dsp_ready = !audio_devices.is_empty();
let iot_serial_ready = !serial_devices.is_empty();
let network_ready = network_interfaces
    .iter().any(|n| n.name != "lo" && n.operstate == "up");
```

### C. Perfiles de Carga de Trabajo Declarativos (`profiles/*.toml`)

**wOS** incluye cinco perfiles TOML declarativos validados por `wos_check_project`: `suite-wisrovi.toml` (pila Python y FastMCP de 23 paquetes), `neuralforge-mlops.toml` (entrenamiento de Visión con GPU/CUDA), `esp32-aura-iot.toml` (telemetría serie UART `cdc_acm`/`cp210x`), `data-fabric.toml` (mensajería distribuida y persistencia ACID) y `process-audio.toml` (verificación DSP ALSA). Vincular la admisión de cargas de trabajo a la Ec. (2) garantiza que un agente LLM no pueda programar un barrido CUDA ni un flasheo de firmware ESP32 en un nodo no equipado.

---

## IV. Configuración Experimental

Todas las mediciones se recopilaron en el entorno real del anfitrión registrado en `evidencias/environment.json`: kernel Linux `7.0.0-42-generic` (`x86_64`), Intel Core i7-9700F (8 núcleos), `rustc 1.88.0` y **wOS** commit `075d7b3`. Para **RQ1**, ejecutamos $N=30$ corridas secuenciales de: (a) `wos_sys.scan_hardware()` dentro de `wisrovi/wos:v0.1.0-python3.15` (Python 3.15.3), (b) `wos-mcp` `wos_scan_hardware` y `wos_check_project` (`neuralforge-mlops`), (c) el binario Rust de lanzamiento `wos-cli hw scan --json` y (d) una línea base en Python `subprocess` invocando `lspci`, `lsusb`, `lsblk -J`, `ip -j addr` y `uname -r`. Para **RQ2**, despachamos $c \in \{1, 5, 10, 25\}$ hilos concurrentes contra `wos-cli`.

---

## V. Resultados y Discusión

### A. RQ1: Latencia y Varianza

En el anfitrión de pruebas, `wos-hw` descubrió la topología completa de hardware resumida en la Tabla III, incluyendo $18$ controladores activos del kernel (`ahci`, `btusb`, `nvidia`, `nvme`, `r8169`, `rtw88_8822be`, `snd_hda_intel`, `xhci_hcd`, entre otros).

**TABLA III: Topología Real de Hardware Descubierta por `wos-hw`**

| Subsistema | Cant. | Disponibilidad / Estado | Valor |
| :--- | ---: | :--- | ---: |
| Dispositivos PCI | 22 | `mlops_gpu_ready` | `true` |
| Dispositivos USB | 6 | `audio_dsp_ready` | `true` |
| UART Serie | 0 | `iot_serial_ready` | `false` |
| Audio ALSA | 2 | `network_ready` | `true` |
| Interfaces Red | 30 | Controladores Activos | 18 |
| Bloques / GPUs | 2 / 1 | Versión del Kernel | `7.0.0-42` |

La Tabla II y la Fig. 2 resumen las distribuciones de latencia para $N=30$. Invocar `wos_sys.scan_hardware()` en proceso reduce la latencia mediana de $25,625\text{ ms}$ (línea base `subprocess`) a $2,929\text{ ms}$ (reducción del $88,5\%$), mientras que `wos-mcp` `wos_scan_hardware` logra $2,939\text{ ms}$ con una desviación estándar de apenas $0,322\text{ ms}$.

**TABLA II: Latencia de Descubrimiento de Hardware ($N=30$ Ejecuciones Reales, ms)**

| Método | Media | Desv. | $p_{50}$ | $p_{95}$ | $p_{99}$ |
| :--- | ---: | ---: | ---: | ---: | ---: |
| PyO3 `wos_sys` | 3,977 | 3,106 | 2,929 | 10,839 | 17,880 |
| MCP `wos_scan_hardware` | 2,985 | 0,322 | 2,939 | 3,802 | 3,810 |
| MCP `wos_check_project` | 3,867 | 1,602 | 3,517 | 4,942 | 12,178 |
| Rust CLI `wos-cli` | 19,768 | 1,291 | 19,584 | 22,280 | 22,707 |
| Base `subprocess` | 26,839 | 2,777 | 25,625 | 33,441 | 33,803 |

![Fig. 2. Latencia mediana (p50) y de cola (p95) en N=30 ejecuciones reales de descubrimiento.](figures/fig2_latency_comparison.pdf)

### B. RQ2: Escalabilidad Concurrente y Ablación

Comparar `wos-cli` ($19,584\text{ ms}$ $p_{50}$) frente a `wos_sys` ($2,929\text{ ms}$ $p_{50}$) aísla una sobrecarga de creación de proceso y CLI JSON del $85,0\%$ ($16,655\text{ ms}$), confirmando que el enlace en proceso con `PyO3` es la principal ganancia de latencia. Bajo concurrencia (Tabla IV y Fig. 3), `wos-cli` escala de $46,60\text{ req/s}$ con $c=1$ a $221,90\text{ req/s}$ con $c=25$.

**TABLA IV: Escalabilidad Concurrente de `wos-cli hw scan --json` (ms, req/s)**

| Hilos | Muro (ms) | Rendimiento | $p_{50}$ | $p_{95}$ | $p_{99}$ |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 21,458 | 46,60 req/s | 20,556 | 20,556 | 20,556 |
| 5 | 26,239 | 190,56 req/s | 22,093 | 24,984 | 24,984 |
| 10 | 45,978 | 217,50 req/s | 38,311 | 42,311 | 42,311 |
| 25 | 112,662 | 221,90 req/s | 79,519 | 99,754 | 103,050 |

![Fig. 3. Rendimiento y latencia de cola de wos-cli de 1 a 25 trabajadores concurrentes.](figures/fig3_concurrency_scaling.pdf)

### C. RQ3: Modos de Fallo y Casos Límite

Observamos dos casos límite reales durante la evaluación:
1. **Hardware Ausente:** Dado que el anfitrión tenía $0$ dispositivos UART serie conectados, `wos-hw` reportó de forma determinista `serial_devices: []` e `iot_serial_ready: false` sin lanzar excepciones, permitiendo que un agente aborte limpiamente el flasheo IoT.
2. **Sonda de Perfil con Recorrido de Rutas:** Pasar `"../../etc/passwd"` a `wos_check_project` activó un rechazo inmediato (`code: -32602`, `"Unknown profile: ../../etc/passwd"`).

### D. Amenazas a la Validez

**Validez Interna:** La tibieza de la caché de páginas del anfitrión a lo largo de $N=30$ ejecuciones reduce la varianza para lecturas de `sysfs`; reportamos colas completas $p_{95}$/$p_{99}$ y desviaciones estándar para exponer valores atípicos (p. ej., calentamiento de primera llamada de $17,880\text{ ms}$ en `wos_sys`). **Validez Externa:** Los benchmarks se registraron en Linux `x86_64` con una GPU NVIDIA; las placas SBC ARM64 con buses eMMC/sysfs más lentos exhibirán latencias absolutas distintas. **Validez de Constructo:** La línea base `subprocess` invoca cinco utilidades estándar de Linux de forma secuencial, coincidiendo con el conjunto mínimo de comandos necesarios para cubrir PCI, USB, bloques, red y metadatos del kernel.

---

## VI. Disponibilidad de Datos y Código

Todos los crates de Rust, módulos Python, perfiles TOML y el arnés de reproducibilidad de 1 comando (`evidencias/run_all.sh`, `bench_paper_idi1.json`, `environment.json`) son de código abierto bajo licencia MIT en `https://github.com/wisrovi/wOS`.

---

## VII. Impacto Social y Ética

La verdad de hardware determinista evita que los agentes autónomos despachen trabajos incompatibles de GPU o IoT, reduciendo el desperdicio energético en clústeres y los dispositivos embebidos inutilizados. Exponer únicamente metadatos de solo lectura de `/sys` y rechazar nombres de perfil no incluidos en la lista blanca minimiza las superficies de escalada de privilegios.

---

## VIII. Conclusión y Trabajo Futuro

Demostramos que combinar un escáner `sysfs` en Rust (`wos-hw`), un puente zero-copy en `PyO3` (`wos_sys`) y un servidor JSON-RPC que exige contratos (`wos-mcp`) reduce la latencia mediana de descubrimiento de hardware en un $88,5\%$, manteniendo un determinismo y una seguridad estrictos. El trabajo futuro extenderá `wos-hw` hacia telemetría DRM/KMS de Wayland en *bare-metal* y descubrimiento de NPUs ARM64.

---

## Agradecimientos

Este trabajo forma parte de la iniciativa de investigación del sistema operativo **wOS** Binary Universe Operating System dentro del ecosistema `wisrovi-suit`.

---

## Referencias

1. S. Yao, J. Zhao, D. Yu, N. Du, I. Shafran, K. Narasimhan, and Y. Cao, "ReAct: Synergizing reasoning and acting in language models," in *International Conference on Learning Representations (ICLR)*, 2023.
2. T. Schick, J. Dwivedi-Yu, R. Dessì, R. Raileanu, M. Lomeli, L. Zettlemoyer, N. Cancedda, and T. Scialom, "Toolformer: Language models can teach themselves to use tools," in *Advances in Neural Information Processing Systems (NeurIPS)*, 2023.
3. P. Mochel, "The sysfs filesystem," in *Proceedings of the Linux Symposium*, vol. 1, pp. 313–326, 2005.
4. R. Love, *Linux Kernel Development*, 3rd ed. Addison-Wesley Professional, 2010.
5. D. P. Bovet and M. Cesati, *Understanding the Linux Kernel*, 3rd ed. O'Reilly Media, 2005.
6. D. Merkel, "Docker: Lightweight Linux containers for consistent development and deployment," *Linux Journal*, vol. 2014, no. 239, p. 2, 2014.
7. N. D. Matsakis and F. S. Klock II, "The Rust language," *ACM SIGAda Ada Letters*, vol. 34, no. 3, pp. 103–104, 2014.
8. S. Klabnik and C. Nichols, *The Rust Programming Language*, 2nd ed. No Starch Press, 2023.

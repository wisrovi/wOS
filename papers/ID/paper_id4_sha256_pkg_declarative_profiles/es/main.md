# Gestión de Paquetes Verificada por SHA-256 y Perfiles Declarativos TOML de Carga de Trabajo para Distribuciones Linux Modulares

**Autor:** William Steve Rodriguez Villamizar (wisrovi rodriguez)  
*AI Leader & Solutions Architect, wisrovi-suit* (https://github.com/wisrovi/w-cli)  
Badajoz, Extremadura, España  
wisrovi.rodriguez@gmail.com

---

## Resumen

Las distribuciones Linux de base cero `FROM scratch` excluyen `apt`, `dpkg` y `apk` para minimizar el tamaño de la imagen, dejando a los operadores sin instalación de software bajo demanda ni validación de hardware a nivel de carga de trabajo. Presentamos la capa de aprovisionamiento modular de **wOS**: un gestor de paquetes nativo en Rust de $710,2$ KiB ($727\,272$ bytes) (`wos-pkg`) que exige verificación de resúmenes SHA-256 FIPS 180-4 antes de confirmar binarios en `/opt/wos/apps` o `/usr/local/bin`, emparejado con perfiles declarativos de carga de trabajo en TOML (`profiles/*.toml`) validados frente a telemetría en vivo del kernel. En $N=30$ mediciones reales en el commit `1159b3f`, `wos-pkg list` se ejecuta con una latencia mediana de $0,952$ ms, la verificación SHA-256 escala linealmente de $1,579$ ms (`wos-pkg`, $710,2$ KiB) a $4,236$ ms (`wos-desktop`, $1,84$ MiB), y las compuertas de hardware TOML evalúan los cinco perfiles del ecosistema en $1$ $\mu$s de latencia mediana dentro de `wOS Python 3.15`.

**Palabras clave:** Gestión de Paquetes, SHA-256, Rust, Perfiles TOML, Compuertas de Hardware, wOS

---

## I. Introducción

Los contenedores inmutables `FROM scratch` [1] eliminan los gestores de paquetes heredados para suprimir el exceso de tamaño de la distribución y la deriva de la cadena de suministro. Sin embargo, los desarrolladores y equipos de MLOps siguen requiriendo herramientas opcionales bajo demanda (como `wpokemon-kids`, `wagents-toolkit`, `brave-full` o `libreoffice-full`) y un mecanismo reproducible para verificar si un host cumple los requisitos de GPU, audio o puerto serie IoT de una carga de trabajo antes de iniciarla.

En **wOS**, `crates/wos-pkg` y `profiles/*.toml` cubren esta brecha sin reintroducir `apt` ni `dpkg`. Escrito en Rust con seguridad de memoria [2], [3], `wos-pkg` registra el estado instalado en `/var/lib/wos-pkg/installed.json` y exige verificación criptográfica SHA-256 [4] sobre las cargas binarias [5], mientras que `wos_runtime/profiles.py` valida cinco perfiles TOML frente a telemetría en vivo de `wos_sys`.

**Justificación de Pista (I+D — Investigación y Desarrollo):** Este artículo califica como Investigación y Desarrollo (**I+D**) porque formula y evalúa empíricamente un modelo de doble capa de integridad y control de capacidades para distribuciones Linux de base cero, cuantificando el escalado lineal de verificación SHA-256 sobre binarios reales y la evaluación de contratos de hardware a nivel de microsegundos dentro de contenedores aislados.

Investigamos tres preguntas de investigación:
- **RQ1 (Latencia de Catálogo y Resúmenes):** ¿Cuál es la latencia con $N=30$ de `wos-pkg list` y de la verificación SHA-256 en binarios reales de lanzamiento de **wOS** ($710$ KiB a $1,84$ MiB)?
- **RQ2 (Compuertas de Perfiles Declarativos):** ¿Con qué rapidez y precisión evalúa `validate_profile_hardware` los cinco manifiestos `profiles/*.toml` dentro de un contenedor sin interfaz gráfica y sin paso directo de GPU o puerto serie?
- **RQ3 (Huella e Integración de Escritorio):** ¿Cómo se integra `wos-pkg` con **wOS Store** (`:8899`) manteniendo un binario CLI compacto?

---

## II. Trabajo Relacionado

Cappos et al. [5] demostraron que los gestores de paquetes que carecen de verificación criptográfica estricta exponen a los hosts a ataques de repetición y de binarios arbitrarios. Los gestores tradicionales de Linux (`apt`, `dnf`) incorporan grandes resolutores de dependencias y entornos de ejecución de Python/C++ inadecuados para imágenes estáticas `musl` de $75,40$ MB. Además, la resolución de dependencias basada en SAT introduce deriva de estado no determinista entre nodos de borde cuando los repositorios espejo se actualizan a mitad de un despliegue. FIPS 180-4 [4] estandariza los resúmenes SHA-256 para comprobaciones de integridad. **wos-pkg** combina un binario mínimo en Rust con contratos declarativos de carga de trabajo en TOML en lugar de grafos completos de dependencias SAT.

---

## III. Arquitectura Propuesta

### A. Ciclo de Vida de Paquetes SHA-256 (`wos-pkg`)

Cada `PackageSpec` en `crates/wos-pkg` vincula un identificador de paquete con su resumen SHA-256 esperado. Antes de confirmar cualquier artefacto descargado en `/opt/wos/apps` o `/usr/local/bin`, `wos-pkg` calcula el resumen y aborta si no coincide. El estado se persiste de forma atómica en `/var/lib/wos-pkg/installed.json`, alimentando tanto la CLI como la interfaz visual **wOS Store** (Fig. 1). La Tabla I resume los cuatro paquetes bajo demanda integrados.

**Tabla I: Paquetes Bajo Demanda Gestionados por `wos-pkg`**

| ID de Paquete | Destino de Instalación | Verificación / Estado |
| :--- | :--- | :--- |
| `wpokemon-kids` | `/opt/wos/apps` | SHA-256 + `installed.json` |
| `wagents-toolkit` | `/usr/local/bin` | SHA-256 + `installed.json` |
| `brave-full` | `/opt/wos/apps` | SHA-256 + `installed.json` |
| `libreoffice-full` | `/opt/wos/apps` | SHA-256 + `installed.json` |

![Interfaz visual wOS Store (wos-pkg) dentro de wOS Desktop (:8899).](figures/fig3_pkg_store_live.pdf)
*Fig. 1: Interfaz visual **wOS Store** (`wos-pkg`) dentro de **wOS Desktop** (`:8899`).*

### B. Perfiles Declarativos de Carga de Trabajo (`profiles/*.toml`)

La Tabla II enumera los cinco perfiles TOML oficiales de **wOS** evaluados por `wos_runtime/profiles.py`:

$$\text{Ready}(P, H) \iff \text{missing\_drivers}(P, H) = \emptyset \;\land\; \text{hw\_ok}(P, H) \qquad (1)$$

**Tabla II: Perfiles Declarativos Oficiales de Carga de Trabajo en `profiles/*.toml`**

| Perfil | Dominio | Compuerta de Hardware / Controlador |
| :--- | :--- | :--- |
| `suite-wisrovi` | 23 PyPI + FastMCP | Red del host / Python 3.15 |
| `neuralforge-mlops` | Visión / YOLO MLOps | GPU NVIDIA + controlador CUDA |
| `esp32-aura-iot` | ESP32-C6 / AURA IoT | USB UART (`cdc_acm`/`cp210x`) |
| `data-fabric` | Kafka/Redis/Postgres | Interfaces de red activas |
| `process-audio` | Audio DSP / Mel | Controlador de tarjeta de sonido ALSA |

**Listado 1: Manifiesto real de carga de trabajo `profiles/neuralforge-mlops.toml`.**

```toml
[project]
name = "neuralforge-mlops"
category = "mlops-gpu"
[hardware]
required_capabilities = ["mlops_gpu_ready"]
preferred_drivers = ["nvidia", "nvidia-modeset"]
[runtime]
python_min = "3.15"
packages = ["wyolo", "wcontainer", "wpipe", "wredis", "wpostgresql"]
```

**Listado 2: Compuerta de capacidad hardware en `python/wos_runtime/profiles.py`.**

```python
def validate_profile_hardware(profile: ProjectProfile, manifest: dict) -> dict:
    readiness = manifest.get("readiness", {})
    active_drivers = set(readiness.get("active_drivers", []))
    missing_caps = [c for c in profile.required_capabilities if not readiness.get(c, False)]
    matched = [d for d in profile.preferred_drivers if d in active_drivers]
    return {"profile": profile.name, "ready": len(missing_caps) == 0,
            "missing_capabilities": missing_caps, "matched_drivers": matched}
```

Los flujos de trabajo de los operadores invocan `wos-pkg` ya sea directamente desde SSH (`wos-pkg list`, `install`, `remove`) o mediante endpoints protegidos contra CSRF en `wos-desktop` (`GET /api/packages`, `POST /api/packages/install` y `POST /api/packages/remove`).

---

## IV. Configuración Experimental

Todas las mediciones se recopilaron mediante `evidencias/bench_paper_id4.py` en Linux `7.0.0-42-generic` (`x86_64`), `rustc 1.88.0`, en el commit `1159b3f` de **wOS**. Para **RQ1**, ejecutamos $N=30$ corridas de `wos-pkg list` (binario de lanzamiento de $727\,272$ bytes) y $N=30$ verificaciones SHA-256 sobre cuatro ejecutables de lanzamiento: `wos-pkg` ($727\,272$ B), `wos-cli` ($841\,816$ B), `wos-tui` ($1\,384\,336$ B) y `wos-desktop` ($1\,933\,936$ B). Para **RQ2**, montamos `profiles/` en `wisrovi/wos:v0.1.0-python3.15` (con `/sys:ro` y sin paso directo de GPU ni puerto serie) y ejecutamos $N=30$ evaluaciones de `validate_profile_hardware` por perfil.

---

## V. Resultados y Discusión

### A. RQ1: Latencia de Catálogo y Escalado SHA-256

`wos-pkg list` finaliza en $0,952$ ms de mediana ($0,788$ ms mín., $1,107$ ms media, $0,536$ ms desv. est., $2,607$ ms $p_{95}$, $2,902$ ms $p_{99}$). Como se muestra en la Tabla III y la Fig. 2, la verificación SHA-256 escala linealmente con el tamaño del binario a $\approx 2,2$ ms por MiB: desde $1,579$ ms ($p_{50}$) en `wos-pkg` ($710,2$ KiB) hasta $4,236$ ms ($p_{50}$) en `wos-desktop` ($1,84$ MiB).

**Tabla III: Latencia de Verificación SHA-256 en Binarios de wOS ($N=30$, ms)**

| Binario | Bytes | Media | Desv. | $p_{50}$ | $p_{95}$ | $p_{99}$ |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `wos-pkg` | 727\,272 | 1,675 | 0,358 | 1,579 | 2,044 | 3,418 |
| `wos-cli` | 841\,816 | 1,898 | 0,262 | 1,838 | 2,144 | 3,218 |
| `wos-tui` | 1\,384\,336 | 3,296 | 0,643 | 3,112 | 4,170 | 6,304 |
| `wos-desktop` | 1\,933\,936 | 4,739 | 2,947 | 4,236 | 4,689 | 20,289 |

![Escalado lineal de verificación de resúmenes SHA-256 en cuatro binarios de wOS (N=30).](figures/fig1_sha256_scaling.pdf)
*Fig. 2: Escalado lineal de verificación de resúmenes SHA-256 en cuatro binarios de **wOS** ($N=30$).*

### B. RQ2 y RQ3: Compuertas de Hardware de Perfiles y Modos de Fallo

La Fig. 3 reporta la evaluación de compuertas TOML del lado del contenedor: los cinco perfiles se evalúan en $0,001$ ms ($1$ $\mu$s) de latencia mediana ($0,001$–$0,007$ ms $p_{95}$). De forma crucial, `data-fabric`, `process-audio` y `suite-wisrovi` reportaron `ready: true`, mientras que `esp32-aura-iot` y `neuralforge-mlops` reportaron `ready: false` dentro del contenedor sin privilegios solo con CPU porque no se expuso ni un UART físico ESP32 ni un entorno de ejecución GPU NVIDIA.

**Ablación en Dos Etapas:** Separar la verificación criptográfica de artefactos (`wos-pkg`, $1,579$–$4,236$ ms en los prefijos `552afdaf33007102` hasta `16f9a3d19c4f6722`) de la compuerta de hardware TOML en memoria ($0,001$ ms) garantiza que las cargas de trabajo incompatibles fallen en $1$ $\mu$s antes de iniciar cualquier instalación de paquete o descarga de contenedor.

![Latencia de compuertas de hardware TOML y disponibilidad real en contenedor en cinco perfiles (N=30).](figures/fig2_profile_gates.pdf)
*Fig. 3: Latencia de compuertas de hardware TOML y disponibilidad real en contenedor en cinco perfiles ($N=30$).*

**Modos de Fallo y Amenazas a la Validez:** **Modos de Fallo:** En un host sin paso directo de ESP32 ni GPU, `wos run` bloquea de forma determinista el inicio de la carga de trabajo en lugar de fallar a mitad del entrenamiento. **Validez Interna:** Todas las $N=30$ ejecuciones comparten la caché de páginas del SO; el valor atípico de $20,289$ ms en $p_{99}$ de `wos-desktop` refleja varianza de lectura en frío. **Validez Externa:** Las mediciones reflejan el rendimiento hardware de SHA-256 en `x86_64`; las extensiones criptográficas ARMv8 presentan pendientes distintas. **Validez de Constructo:** Las comprobaciones SHA-256 binarias miden la verificación local del resumen sin tiempo de descarga de red.

---

## VI. Disponibilidad de Datos y Código

Todas las fuentes en Rust (`crates/wos-pkg`), manifiestos TOML (`profiles/`) y `evidencias/run_all.sh` son de código abierto bajo licencia MIT en https://github.com/wisrovi/wOS.

---

## VII. Impacto Amplio y Ética

Exigir verificación SHA-256 y compuertas de hardware previas a la ejecución evita binarios corruptos y trabajos de IA/IoT mal configurados en nodos de borde mínimos.

---

## VIII. Conclusión y Trabajo Futuro

**wos-pkg** y `profiles/*.toml` ofrecen listado de catálogo por debajo del milisegundo ($0,952$ ms), verificación SHA-256 lineal ($1,579$–$4,236$ ms en binarios de $710,2$ KiB–$1,84$ MiB) y compuertas de hardware de $1$ $\mu$s en un binario Rust de $710,2$ KiB. La integración directa de `wos-pkg` con **wOS Store** (`:8899`) y `wos-tui` mantiene el aprovisionamiento de paquetes coherente entre dispositivos `musl` sin interfaz gráfica y escritorios web completos. El trabajo futuro añadirá verificación de firmas Ed25519 junto con los resúmenes SHA-256 y evaluará la descarga remota de paquetes HTTPS bajo enlaces de borde con ancho de banda limitado.

---

## Agradecimientos

Este trabajo forma parte de la iniciativa de investigación del Sistema Operativo del Universo Binario **wOS** dentro del ecosistema `wisrovi-suit`.

---

## Referencias

[1] D. Merkel, "Docker: Lightweight Linux Containers for Consistent Development and Deployment," *Linux Journal*, vol. 2014, no. 239, p. 2, 2014.  
[2] N. D. Matsakis and F. S. Klock II, "The Rust Language," *ACM SIGAda Ada Letters*, vol. 34, no. 3, pp. 103–104, 2014, doi: 10.1145/2692956.2663188.  
[3] S. Klabnik and C. Nichols, *The Rust Programming Language*, 2nd ed. No Starch Press, 2023, ISBN: 978-1718503106.  
[4] National Institute of Standards and Technology, "Secure Hash Standard (SHS)," FIPS PUB 180-4, 2015, doi: 10.6028/NIST.FIPS.180-4.  
[5] J. Cappos, J. Samuel, S. Baker, and J. H. Hartman, "A Look in the Mirror: Attacks on Package Managers," in *Proceedings of the 15th ACM Conference on Computer and Communications Security (CCS)*, 2008, pp. 565–574, doi: 10.1145/1455770.1455841.

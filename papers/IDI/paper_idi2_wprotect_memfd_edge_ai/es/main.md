# Confidencialidad en Memoria para Microservicios de IA en el Borde sobre Linux Minimalista: Descifrado Autenticado AES-256-GCM mediante `memfd_create` en wOS

**Autor:** William Steve Rodriguez Villamizar  
**Afiliación:** wisrovi-suit, Badajoz, Extremadura, España  
**Correo:** `wisrovi.rodriguez@gmail.com`

## Resumen

El despliegue de modelos propietarios de IA en el borde dentro de espacios de trabajo Linux contenerizados expone los pesos en texto plano (`.onnx`, `.pt`, `.safetensors`) siempre que los artefactos se descifran en archivos temporales bajo `/tmp`. Este artículo presenta y evalúa la arquitectura de confidencialidad sin disco especificada para `wOS Python 3.15` (integración `wprotect`), combinando verificación de firma Ed25519, descifrado autenticado AES-256-GCM (`WENC\x02`), endurecimiento frente a volcados de núcleo (`RLIMIT_CORE=(0,0)`, `PR_SET_DUMPABLE=0`) y carga anónima en RAM mediante `memfd_create(2)`. Las pruebas en contenedor vivo confirman la disponibilidad nativa de `os.memfd_create` en `wisrovi/wos:v0.1.0-python3.15` (Python 3.15.3). A lo largo de $N=30$ mediciones reales para cargas de 1 MB, 8 MB y 32 MB sobre Linux `7.0.0-42-generic`, la carga autenticada en memoria se completa en $2{,}688\,\text{ms}$, $23{,}214\,\text{ms}$ y $89{,}217\,\text{ms}$ de mediana, respectivamente. De forma destacada, a 32 MB, la ruta cifrada con `memfd_create` supera a la E/S en texto plano sobre `/tmp` en los percentiles 95 ($91{,}847\,\text{ms}$ frente a $103{,}452\,\text{ms}$) y 99 ($94{,}638\,\text{ms}$ frente a $124{,}509\,\text{ms}$) con una fluctuación $11{,}9\times$ menor ($\sigma = 1{,}576\,\text{ms}$ frente a $18{,}744\,\text{ms}$).

**Palabras clave:** Confidencialidad en IA en el Borde, memfd_create, AES-256-GCM, Ed25519, Endurecimiento de Procesos, wOS, wprotect.

## I. Introducción

Los microservicios de IA en el borde (*Edge AI*) distribuyen habitualmente los pesos de redes neuronales junto con código de inferencia en Python dentro de contenedores OCI. Descifrar dichos pesos sobre almacenamiento efímero (`/tmp`) antes de cargarlos en el motor de inferencia abre una ventana forense en la que los pesos en texto plano persisten en disco, en capas de superposición del contenedor o quedan accesibles mediante volcados de núcleo (*core dumps*) y `/proc/<pid>/mem`. Incluso cuando los archivos temporales se desenlazan de inmediato, el volcado diferido de caché de páginas y los metadatos del sistema de archivos pueden retener bloques recuperables en almacenamiento no volátil.

En `wOS` [1], la arquitectura `wos-wprotect-integration` [5] combina `wOS Python 3.15` con tres salvaguardas impuestas por el núcleo: (i) verificación de firma Ed25519 [3] y descifrado autenticado AES-256-GCM [2] vinculado a la cabecera de dominio `WENC\x02`, (ii) descriptores de archivo anónimos respaldados por RAM mediante `memfd_create(2)` [4] expuestos a través de `/proc/self/fd/<fd>` sin tocar disco, y (iii) supresión de volcados de proceso mediante `RLIMIT_CORE=(0,0)` y `prctl(PR_SET_DUMPABLE, 0)`.

### A. Justificación de la Línea: Investigación, Desarrollo e Innovación (I+D+i)

Este trabajo califica como **Investigación, Desarrollo e Innovación (I+D+i)** porque integra criptografía autenticada, descriptores anónimos de memoria del núcleo y endurecimiento contra volcados en una primitiva de carga sin disco para IA en el borde que logra un determinismo de latencia de cola superior a la E/S en texto plano a 32 MB ($\sigma = 1{,}576\,\text{ms}$ frente a $18{,}744\,\text{ms}$). La Tabla I contrasta este enfoque con los patrones de despliegue convencionales.

**Tabla I: Comparativa del Estado del Arte para Carga de Pesos de IA.**

| Enfoque | Exposición en Disco | Autenticación | Volcado |
| :--- | :--- | :--- | :--- |
| Capa en texto plano | Total (en reposo) | Ninguna | Expuesto |
| Descifrado a `/tmp` | Ventana en disco | Opcional | Expuesto |
| `wOS WENC+memfd` | Cero bytes | Ed25519+GCM | Bloqueado (`0,0`) |

## II. Trabajos Relacionados

Dworkin [2] estandarizó AES-GCM para cifrado autenticado con datos asociados (AEAD), proporcionando confidencialidad e integridad en una sola pasada. Bernstein et al. [3] introdujeron Ed25519 para la verificación rápida y en tiempo constante de firmas de clave pública resistente a ataques de temporización por canal lateral.

La llamada al sistema `memfd_create(2)` de Linux [4] asigna un descriptor de archivo anónimo respaldado por RAM que se comporta como un archivo regular para `mmap`, `dlopen` o lecturas estándar de descriptor, permaneciendo invisible para el espacio de nombres del sistema de archivos. `wprotect` [5] combina estas primitivas criptográficas y del núcleo con compilación selectiva mediante Nuitka para microservicios de IA en Python desplegados sobre imágenes minimalistas `wOS` [1].

## III. Arquitectura Sin Disco y Modelo de Amenazas

La tubería de confidencialidad de `wOS` protege los artefactos de modelos propietarios frente a tres vectores de amenaza principales en despliegues de IA en el borde: (1) extracción estática desde capas de imagen OCI o sistemas de archivos del anfitrión, (2) recuperación transitoria de texto plano desde `/tmp` durante la ejecución del contenedor, y (3) exfiltración de memoria en tiempo de ejecución mediante volcados de núcleo o adjunción `ptrace` no privilegiada.

### A. Envoltorio Criptográfico (`WENC\x02`)

Cada artefacto protegido se cifra con una clave AES-GCM de 256 bits y un *nonce* de 12 bytes (96 bits), empleando la cabecera mágica de 5 bytes `b"WENC\x02"` como Datos Autenticados Adicionales (AAD). AES-256-GCM añade una etiqueta de autenticación de 16 bytes, lo que produce tamaños de texto cifrado de $1\,048\,592\,\text{B}$ (1 MB), $8\,388\,624\,\text{B}$ (8 MB) y $33\,554\,448\,\text{B}$ (32 MB). Una firma Ed25519 sobre el texto cifrado se verifica antes del descifrado para rechazar cargas manipuladas antes de alcanzar el cifrador simétrico.

### B. Carga Anónima en RAM y Endurecimiento del Núcleo

El Listado 1 resume el ciclo exacto de verificación, descifrado y descriptor anónimo evaluado en nuestro banco de pruebas. En Linux `x86_64`, `memfd_create` corresponde a la llamada al sistema `319` con `MFD_CLOEXEC=1`, mientras que `Python 3.15.3` dentro de `wisrovi/wos:v0.1.0-python3.15` expone `os.memfd_create` de forma nativa. Antes de manipular bytes en texto plano, el proceso impone `RLIMIT_CORE=(0,0)` y `prctl(PR_SET_DUMPABLE, 0)`, deshabilitando la generación de archivos *core* y restringiendo el acceso a `/proc/<pid>/mem`.

```python
# Listado 1: Ciclo de verificación, descifrado y memfd_create sin disco.
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
libc.prctl(PR_SET_DUMPABLE, 0, 0, 0, 0)

pub.verify(sig, ct)
pt = aesgcm.decrypt(nonce, ct, b"WENC\x02")
fd = memfd_create_linux(f"wenc_{mb}mb")
try:
    os.write(fd, pt)
    os.lseek(fd, 0, os.SEEK_SET)
    buf = os.read(fd, len(pt))
finally:
    os.close(fd)
```

## IV. Configuración Experimental y Verificación de Endurecimiento

Todas las pruebas se ejecutaron en el entorno anfitrión documentado en la Tabla II (las métricas brutas y metadatos del entorno residen en `evidencias/bench_paper_idi2.json` y `evidencias/environment.json`). Como resume la Tabla III, las comprobaciones de endurecimiento del núcleo confirmaron `RLIMIT_CORE=[0, 0]` mediante `getrlimit` y `PR_GET_DUMPABLE=0` inmediatamente después de `PR_SET_DUMPABLE(0)`. Las pruebas en contenedor vivo mediante `docker run --rm --entrypoint python3 wisrovi/wos:v0.1.0-python3.15` confirmaron la ejecución nativa de `os.memfd_create('wos_wenc')` dentro de `Python 3.15.3`, escribiendo `b'WENC\x02'` y devolviendo el descriptor de archivo `3`.

**Tabla II: Entorno Experimental Verificado (`environment.json`).**

| Parámetro | Valor Medido |
| :--- | :--- |
| Sistema Operativo | `Linux-7.0.0-42-generic-x86_64-with-glibc2.39` |
| Núcleo / Arq. | `7.0.0-42-generic` / `x86_64` |
| Python Anfitrión | `Python 3.13.5` |
| Contenedor wOS | `wisrovi/wos:v0.1.0-python3.15` (`3.15.3`) |
| Commit Git | `03489b3` |
| Iteraciones ($N$) | $30$ por tamaño de carga |

**Tabla III: Verificación de Endurecimiento del Núcleo y Sonda en Contenedor.**

| Comprobación | Salida Observada |
| :--- | :--- |
| `getrlimit(RLIMIT_CORE)` | `[0, 0]` |
| `prctl(PR_GET_DUMPABLE)` | `0` (tras `PR_SET_DUMPABLE=0`) |
| `wos:v0.1.0-python3.15` | `Python 3.15.3`, `fd = 3` |
| Llamada `memfd_create` | `SYS_memfd_create=319`, `MFD_CLOEXEC=1` |

Para cargas aleatorias de pesos de 1 MB ($1\,048\,576\,\text{B}$), 8 MB ($8\,388\,608\,\text{B}$) y 32 MB ($33\,554\,432\,\text{B}$) ($N=30$ iteraciones cada una), medimos la latencia de reloj de pared con `time.perf_counter()` comparando: (a) `WENC+memfd` (verificación Ed25519 + descifrado AES-256-GCM + escritura, `lseek`, relectura y cierre de `memfd_create`), y (b) `Disk /tmp` (escritura en texto plano `write_bytes` en un directorio temporal, `read_bytes` y `unlink`).

## V. Resultados Empíricos

### A. Escalado de Latencia en Cargas de 1 MB, 8 MB y 32 MB

La Tabla IV y la Fig. 1 resumen las distribuciones de latencia para $N=30$. Para cargas de 1 MB y 8 MB, la verificación criptográfica y el descifrado añaden $1{,}951\,\text{ms}$ y $15{,}093\,\text{ms}$ de sobrecarga mediana frente a escrituras en `/tmp` cacheadas en página. Sin embargo, a 32 MB, la fluctuación por volcado de caché de páginas infla los percentiles p95 ($103{,}452\,\text{ms}$) y p99 ($124{,}509\,\text{ms}$) del disco en texto plano, con un pico máximo observado de $124{,}509\,\text{ms}$ frente a un mínimo de $34{,}596\,\text{ms}$ (una amplitud de $89{,}913\,\text{ms}$).

Por el contrario, `WENC+memfd` a 32 MB se completa en $89{,}217\,\text{ms}$ de mediana, $91{,}847\,\text{ms}$ (p95) y $94{,}638\,\text{ms}$ (p99), abarcando únicamente $7{,}491\,\text{ms}$ entre su mínimo ($87{,}147\,\text{ms}$) y su máximo ($94{,}638\,\text{ms}$). Esto arroja una desviación estándar $11{,}9\times$ más estrecha ($\sigma = 1{,}576\,\text{ms}$ frente a $18{,}744\,\text{ms}$), como ilustra la Fig. 2.

**Tabla IV: `memfd_create` Cifrado frente a Disco `/tmp` ($N=30$, ms).**

| Tam. | Ruta | Mín. | Media | Desv. | p50 | p95 | p99 | Máx. |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 MB | `WENC+memfd` | 2,489 | 2,915 | 0,785 | 2,688 | 5,686 | 5,841 | 5,841 |
| 1 MB | `Disk /tmp` | 0,668 | 0,829 | 0,498 | 0,737 | 0,827 | 3,457 | 3,457 |
| 8 MB | `WENC+memfd` | 20,484 | 23,487 | 2,132 | 23,214 | 26,924 | 29,066 | 29,066 |
| 8 MB | `Disk /tmp` | 6,527 | 9,276 | 3,966 | 8,121 | 11,688 | 28,931 | 28,931 |
| 32 MB | `WENC+memfd` | 87,147 | 89,502 | 1,576 | 89,217 | 91,847 | 94,638 | 94,638 |
| 32 MB | `Disk /tmp` | 34,596 | 63,415 | 18,744 | 61,081 | 103,452 | 124,509 | 124,509 |

- **Figura 1** (`figures/fig1_memfd_vs_disk_p50.pdf`): Latencia mediana (p50) de carga para Ed25519 + AES-256-GCM + `memfd_create` frente a E/S en disco `/tmp` ($N=30$).
- **Figura 2** (`figures/fig2_32mb_tails.pdf`): Comparativa de latencia de cola a 32 MB (p50, p95, p99) mostrando una varianza $11{,}9\times$ menor para `memfd_create` ($N=30$).

### B. Escalado de Rendimiento

Como se muestra en la Fig. 3 y la Tabla V, `WENC+memfd` sostiene un rendimiento mediano de $358{,}7\,\text{MB/s}$ a 32 MB ($32 / 0{,}089217\,\text{s}$), escalando de forma consistente desde 1 MB ($372{,}0\,\text{MB/s}$) y 8 MB ($344{,}6\,\text{MB/s}$) hasta 32 MB sin picos de escritura diferida en el sistema de archivos. Incluso en el percentil 99 a 32 MB, `WENC+memfd` mantiene $338{,}1\,\text{MB/s}$ mientras que `/tmp` en texto plano se degrada a $257{,}0\,\text{MB/s}$.

**Tabla V: Rendimiento Efectivo de Carga (MB/s) Derivado de $N=30$.**

| Tamaño | Ruta | p50 (MB/s) | p99 (MB/s) |
| :--- | :--- | ---: | ---: |
| 1 MB | `WENC+memfd` | 372,0 | 171,2 |
| 1 MB | `Disk /tmp` | 1356,9 | 289,3 |
| 8 MB | `WENC+memfd` | 344,6 | 275,2 |
| 8 MB | `Disk /tmp` | 985,1 | 276,5 |
| 32 MB | `WENC+memfd` | 358,7 | 338,1 |
| 32 MB | `Disk /tmp` | 523,9 | 257,0 |

- **Figura 3** (`figures/fig3_throughput_scaling.pdf`): Escalado de rendimiento (MB/s) en cargas de modelo de 1 MB, 8 MB y 32 MB ($N=30$).

## VI. Discusión, Análisis de Seguridad y Amenazas a la Validez

La carga sin disco mediante `memfd_create` elimina la exposición de pesos en texto plano sobre el almacenamiento del contenedor, ofreciendo un rendimiento de descifrado autenticado predecible de $\approx 359\,\text{MB/s}$. Dado que los descriptores anónimos en memoria omiten el registro de transacciones del sistema de archivos y la contención por volcado de caché de páginas, la latencia de cola permanece estrechamente acotada conforme los modelos escalan hacia puntos de control típicos de IA en el borde (32 MB).

### A. Propiedades de Seguridad frente a Vectores de Amenaza

Las primitivas evaluadas mitigan los tres vectores de amenaza identificados en la Sección III:
- **Extracción de Imágenes en Reposo:** Los artefactos distribuidos permanecen cifrados con AES-256-GCM y vinculados a la cabecera AAD `WENC\x02`; sin la clave de descifrado en tiempo de ejecución, la inspección de capas del contenedor solo revela texto cifrado autenticado.
- **Análisis Forense Transitorio en `/tmp`:** Dado que los pesos descifrados se escriben exclusivamente en un descriptor anónimo `memfd_create` con `MFD_CLOEXEC=1` y nunca tocan `/tmp`, cero bytes en texto plano quedan expuestos a recuperación en disco o fugas de descriptor en procesos hijos tras `execve`.
- **Volcados de Núcleo y Adjunción de Memoria:** Imponer `RLIMIT_CORE=(0,0)` impide la generación de archivos *core* ante terminación anómala, mientras que `prctl(PR_SET_DUMPABLE, 0)` restringe `ptrace` e inspecciones de `/proc/<pid>/mem` sin privilegios.

### B. Amenazas a la Validez

**Validez Interna:** Las pruebas emplearon cargas aleatorias acordes con tamaños habituales de pesos en IA en el borde; la aceleración por hardware AES-NI estuvo activa en el anfitrión `x86_64`, lo que beneficia el rendimiento simétrico de AES-256-GCM. **Validez Externa:** La compilación `--module` de Nuitka para envoltorios de inferencia en Python no se ejecutó en esta serie porque `nuitka` no viene preinstalado en `wisrovi/wos:v0.1.0-python3.15`. **Validez de Constructo:** La medición cubrió la verificación Ed25519, el descifrado AES-256-GCM y la escritura/relectura completa en `memfd`, en lugar de la deserialización específica de tensores en ONNX Runtime o PyTorch.

## VII. Conclusión

Este artículo evaluó las primitivas de confidencialidad sin disco para IA en el borde de `wOS`. Las pruebas en vivo confirman soporte nativo de `memfd_create` en Python 3.15.3, endurecimiento aplicado mediante `RLIMIT_CORE=(0,0)` y `PR_SET_DUMPABLE=0`, y una carga autenticada p99 de $94{,}638\,\text{ms}$ para cargas de 32 MB, superando a la E/S en texto plano sobre `/tmp` ($124{,}509\,\text{ms}$ p99) con una fluctuación $11{,}9\times$ menor.

## Referencias

1. William Steve Rodriguez Villamizar, "wOS: Zero-Base Polyglot Container and Bare-Metal Operating System," https://github.com/wisrovi/wOS, 2026.
2. Morris Dworkin, "Recommendation for Block Cipher Modes of Operation: Galois/Counter Mode (GCM) and GMAC," NIST Special Publication 800-38D, 2007, doi: 10.6028/NIST.SP.800-38D.
3. Daniel J. Bernstein, Niels Duif, Tanja Lange, Peter Schwabe, and Bo-Yin Yang, "High-speed high-security signatures," *Journal of Cryptographic Engineering*, vol. 2, no. 2, pp. 77–89, 2012, doi: 10.1007/s13389-012-0027-1.
4. Linux Programmer's Manual, "`memfd_create(2)` — create an anonymous file," https://man7.org/linux/man-pages/man2/memfd_create.2.html, 2024.
5. William Steve Rodriguez Villamizar, "wprotect: Selective Nuitka Compilation and AES-256-GCM memfd_create Runtime Protection," https://github.com/wisrovi/wprotect, 2026.

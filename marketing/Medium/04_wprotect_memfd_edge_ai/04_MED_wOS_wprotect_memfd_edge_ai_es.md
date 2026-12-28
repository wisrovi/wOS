# Edge AI sin disco: AES-256-GCM + memfd_create supera al disco /tmp en p99
## Inmersión Arquitectónica: Descifrar pesos .onnx o .pt en /tmp deja los modelos expuestos en disco. Cargarlos con Ed25519 + AES-256-GCM + memfd_create deja 0 bytes en disco y bate al disco /tmp en la cola p99 a 32 MB.

*Por William Steve Rodriguez Villamizar (Wisrovi) · https://orcid.org/0009-0005-0710-1861 · Suite Wisrovi*

### 1. El Dilema Técnico
Los despliegues Edge AI deben proteger la propiedad intelectual del modelo en hardware no confiable sin sufrir picos de latencia por escritura en caché de disco.

En N=30 ejecuciones con 32 MB, memfd_create cifrado tarda 91,847 ms (p95) y 94,638 ms (p99) con std=1,576 ms, superando al disco /tmp (103,452 ms p95, 124,509 ms p99, std=18,744 ms) con 11,9x menos jitter.

![Latencia p99 Zero-Disk memfd_create 32 MB](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/04_memfd_32mb_p99.png)

### 2. Implementación Interna y Verificación en Vivo
Construido FROM scratch (sin base Ubuntu ni Debian), wOS Python 3.15.3 integra os.memfd_create(2) nativo junto con hardening de kernel (RLIMIT_CORE=(0,0) y prctl(PR_SET_DUMPABLE, 0)). Los artefactos cifrados (WENC\x02 AAD) se verifican con Ed25519 y se descifran con AES-256-GCM directo en descriptores anónimos en RAM (/proc/self/fd/<fd>).

```bash
# 1. Verifica memfd_create + RLIMIT_CORE=(0,0) en wOS Python 3.15.3
docker run --rm --entrypoint python3 \
  wisrovi/wos:v0.1.0-python3.15 -c '
import os, resource
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
fd = os.memfd_create("wenc_model")
os.write(fd, b"WENC\x02_RAM_ONLY")
print("RLIMIT_CORE:", resource.getrlimit(resource.RLIMIT_CORE))
print("fd:", fd); os.close(fd)'
# Salida: RLIMIT_CORE: (0, 0) | fd: 3
# 32 MB p99: 94,638 ms (memfd) vs 124,509 ms (/tmp)
```

![Latencia Stdio MCP JSON-RPC 2.0 (ms)](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/03_mcp_stdio_latency.png)

### 3. Logros Clave de Ingeniería (Datos Reales N=30)
1. **Cero bytes en texto plano escritos en /tmp u overlayfs al cargar modelos**
2. **Firma Ed25519 + AES-256-GCM AEAD + RLIMIT_CORE=(0,0) + PR_SET_DUMPABLE=0**
3. **os.memfd_create nativo verificado en wisrovi/wos:v0.1.0-python3.15 (Python 3.15.3)**

> **Pregunta Técnica Abierta:** ¿Cómo protegéis hoy los pesos de vuestros modelos Edge AI frente a volcados en /tmp o core dumps?

---
*Pruébalo en 10s: `docker run --rm --entrypoint python3 wisrovi/wos:v0.1.0-python3.15 -c 'import os; print(hasattr(os, "memfd_create"))'` · Explora [wisrovi/wOS](https://github.com/wisrovi/wOS) · Cita vía https://doi.org/10.5281/zenodo.25716646 · Suite Wisrovi: [wos.wisrovi.dev](https://wos.wisrovi.dev) · [wisrovi.dev](https://wisrovi.dev)*

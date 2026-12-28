# SO AI-Nativo: Reemplazando el scraping bash por MCP JSON-RPC 2.0 en 0,073 ms
## Inmersión Arquitectónica: Los agentes LLM pierden tokens parseando texto suelto de shell (uname -a, nproc, ls). wOS integra un bus stdio MCP JSON-RPC 2.0 nativo que responde tools/list warm en 0,073 ms y certifica 5 perfiles TOML en 3,5 ms.

*Por William Steve Rodriguez Villamizar (Wisrovi) · https://orcid.org/0009-0005-0710-1861 · Suite Wisrovi*

### 1. El Dilema Técnico
Los sistemas POSIX clásicos exponen el estado para lectura humana, obligando a los agentes autónomos a usar regex frágiles sobre salidas de shell.

La inspección tipada wos_scan_hardware (2,924 ms p50) añade solo 1,356 ms frente al scraping POSIX sin esquema (uname -a && nproc && ls, 1,568 ms p50, N=30), eliminando ambigüedades junto a 21 manifiestos de skills (31.126 B en .agents/skills/ en SHA 03489b3).

![Latencia Stdio MCP JSON-RPC 2.0 (ms)](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/03_mcp_stdio_latency.png)

### 2. Implementación Interna y Verificación en Vivo
Construido FROM scratch (sin base Ubuntu ni Debian), wos-mcp v0.1.0 expone initialize, tools/list y tools/call por stdio apoyado en Rust/PyO3 wos_sys.scan_hardware(). Cinco perfiles TOML declarativos (suite-wisrovi, neuralforge-mlops, esp32-aura-iot, data-fabric, process-audio) devuelven contratos tipados ready=true/false y códigos JSON-RPC estrictos (-32601/-32602/-32700).

```bash
# 1. Sesión stdio warm tools/list: 0,073 ms p50 (tras 307,8 ms init en frío p99)
docker run --rm --entrypoint python3 \
  wisrovi/wos:v0.1.0-python3.15 -c '
import json, subprocess
p = subprocess.Popen(["python3","-m","wos_runtime.mcp_server"],
  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
req = {"jsonrpc":"2.0","id":1,"method":"tools/list"}
p.stdin.write(json.dumps(req)+"\n"); p.stdin.flush()
print(p.stdout.readline()); p.terminate()'

# 2. Lista los 5 perfiles declarativos TOML de hardware
docker run --rm wisrovi/wos:v0.1.0-python3.15 wos projects
# wos_scan_hardware: 2,924 ms p50 | suite-wisrovi: ready=true (3,539 ms)
```

![Tamaños de Imagen OCI wOS (MB)](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/01_lite_footprints.png)

### 3. Logros Clave de Ingeniería (Datos Reales N=30)
1. **Servidor stdio wos-mcp v0.1.0 JSON-RPC 2.0: tools/list warm en 0,073 ms p50 (N=30)**
2. **5 perfiles TOML declarativos validados en 3,411-3,539 ms vía PyO3 wos_sys**
3. **Contratos estrictos -32601 (herramienta), -32602 (perfil) y -32700 (JSON inválido)**

> **Pregunta Técnica Abierta:** ¿Deberían los sistemas operativos exponer buses JSON-RPC/MCP nativos para que los agentes IA dejen de parsear texto humano de bash?

---
*Pruébalo en 10s: `docker run --rm wisrovi/wos:v0.1.0-python3.15 wos projects` · Explora [wisrovi/wOS](https://github.com/wisrovi/wOS) · Cita vía https://doi.org/10.5281/zenodo.25716905 · Suite Wisrovi: [wos.wisrovi.dev](https://wos.wisrovi.dev) · [wisrovi.dev](https://wisrovi.dev)*

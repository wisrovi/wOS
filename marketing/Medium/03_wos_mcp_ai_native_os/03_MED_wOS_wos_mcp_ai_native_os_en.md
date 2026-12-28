# AI-Native OS: Replacing Shell Scraping with JSON-RPC 2.0 MCP in 0.073 ms
## Architectural Deep Dive: LLM agents waste tokens parsing unstructured shell output (uname -a, nproc, ls). wOS embeds a native JSON-RPC 2.0 MCP stdio bus that answers warm tools/list in 0.073 ms and certifies 5 TOML hardware profiles in 3.5 ms.

*By William Steve Rodriguez Villamizar (Wisrovi) · https://orcid.org/0009-0005-0710-1861 · Wisrovi Suite*

### 1. The Technical Dilemma
Conventional POSIX systems expose state for human eyes, forcing autonomous agents to run brittle regexes over shell streams that break across distributions.

Typed wos_scan_hardware (2.924 ms p50) adds only 1.356 ms over untyped POSIX shell scraping (uname -a && nproc && ls, 1.568 ms p50, N=30) while eliminating parsing ambiguity alongside 21 agentic skill manifests (31,126 B in .agents/skills/ at bench SHA 03489b3).

![wos-mcp JSON-RPC 2.0 Stdio Latency (ms)](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/03_mcp_stdio_latency.png)

### 2. Internal Implementation & Live Verification
Built FROM scratch (no Ubuntu/Debian base), wos-mcp v0.1.0 exposes initialize, tools/list, and tools/call over stdio backed by PyO3/Rust wos_sys.scan_hardware(). Five declarative TOML profiles (suite-wisrovi, neuralforge-mlops, esp32-aura-iot, data-fabric, process-audio) return typed ready=true/false contracts and strict -32601/-32602/-32700 JSON-RPC error codes.

```bash
# 1. Warm stdio tools/list: 0.073 ms p50 (after 307.8 ms cold init p99)
docker run --rm --entrypoint python3 \
  wisrovi/wos:v0.1.0-python3.15 -c '
import json, subprocess
p = subprocess.Popen(["python3","-m","wos_runtime.mcp_server"],
  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
req = {"jsonrpc":"2.0","id":1,"method":"tools/list"}
p.stdin.write(json.dumps(req)+"\n"); p.stdin.flush()
print(p.stdout.readline()); p.terminate()'

# 2. List all 5 declarative TOML hardware profiles
docker run --rm wisrovi/wos:v0.1.0-python3.15 wos projects
# wos_scan_hardware: 2.924 ms p50 | suite-wisrovi: ready=true (3.539 ms)
```

![wOS OCI Image Footprints (MB)](https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/01_lite_footprints.png)

### 3. Key Engineering Achievements (N=30 Real Data)
1. **wos-mcp v0.1.0 JSON-RPC 2.0 stdio server: warm tools/list in 0.073 ms p50 (N=30)**
2. **5 declarative TOML profiles validated in 3.411-3.539 ms median via PyO3 wos_sys**
3. **Strict -32601 (unknown tool), -32602 (unknown profile), -32700 (parse) contracts**

> **Open Technical Question:** Should operating systems expose native JSON-RPC/MCP introspection buses so AI agents stop scraping human shell text?

---
*Run it in 10s: `docker run --rm wisrovi/wos:v0.1.0-python3.15 wos projects` · Explore [wisrovi/wOS](https://github.com/wisrovi/wOS) · Cite via https://doi.org/10.5281/zenodo.25716905 · Wisrovi Suite: [wos.wisrovi.dev](https://wos.wisrovi.dev) · [wisrovi.dev](https://wisrovi.dev)*

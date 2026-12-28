#!/usr/bin/env python3
"""Generate critic-approved 6-platform marketing assets (LinkedIn + A6 7-page PDFs with SVG diagrams,
Medium deep-dives, Dev.to 4-bullet guides, Reddit, X 3-tweet threads, Indie Hackers) with embedded
real benchmark PNG charts, 100% EN/ES localization, and conversion funnels.
"""
import csv
import subprocess
import tempfile
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MKT = ROOT / "marketing"
CHROME = "/usr/bin/google-chrome"
AUTHOR_EN = "William Steve Rodriguez Villamizar (Wisrovi) · https://orcid.org/0009-0005-0710-1861"
AUTHOR_ES = "William Steve Rodriguez Villamizar (Wisrovi) · https://orcid.org/0009-0005-0710-1861"

CHART_LABELS = {
    "01_lite_footprints.png": ("wOS OCI Image Footprints (MB)", "Tamaños de Imagen OCI wOS (MB)"),
    "02_cold_boot_parity.png": ("Cold Container Boot Latency p50 (ms, N=30)", "Latencia de Arranque en Frío p50 (ms, N=30)"),
    "03_mcp_stdio_latency.png": ("wos-mcp JSON-RPC 2.0 Stdio Latency (ms)", "Latencia Stdio MCP JSON-RPC 2.0 (ms)"),
    "04_memfd_32mb_p99.png": ("Zero-Disk memfd_create 32 MB p99 Latency", "Latencia p99 Zero-Disk memfd_create 32 MB"),
    "05_rust_125x_calc.png": ("Rust vs Python Subsystem Speedup (125.1x)", "Aceleración Rust vs Python (125,1x)"),
    "06_14_papers_metrics.png": ("14 IEEE Papers & Empirical Benchmarks", "14 Papers IEEE y Benchmarks Empíricos"),
}

TOPICS = [
    {
        "nn": "01",
        "slug": "wos_lite_musl_172mb",
        "title_en": "Why I Built a 2-Layer FROM scratch Linux OS in 172.32 MB (Zero glibc, Zero Python)",
        "title_es": "Por qué construí un SO Linux FROM scratch en 2 capas y 172,32 MB (cero glibc, cero Python)",
        "hook_en": "Most containers ship 400-900 MB of glibc/Python bloat and shell PID 1 scripts. wOS Lite packs 116 userland binaries/commands + Rust PID 1 (544 KB VmRSS) into 2 FROM scratch layers (172.32 MB)—matching Alpine cold boot at 279.366 ms vs 275.139 ms.",
        "hook_es": "La mayoría de contenedores arrastran 400-900 MB de glibc/Python y scripts PID 1 en shell. wOS Lite empaqueta 116 binarios/comandos + PID 1 en Rust (544 KB VmRSS) en 2 capas FROM scratch (172,32 MB) e iguala a Alpine en 279,366 ms vs 275,139 ms.",
        "dilemma_en": "Standard Debian/Ubuntu bases introduce dynamic-linker ABI drift and opaque CVEs, while bare Alpine (7.43 MB) ships only minimal BusyBox ash. Engineers need a self-contained static userspace with modern Rust/Go tooling (Zsh 5.9, bat, rg, eza, wos-tui, Dropbear SSH) without sacrificing Alpine's sub-300 ms cold-boot speed.",
        "dilemma_es": "Las bases Debian/Ubuntu introducen deriva de ABI en glibc y CVEs opacos, mientras que Alpine puro (7,43 MB) solo trae BusyBox ash mínimo. En producción hace falta un espacio de usuario estático completo con herramientas Rust/Go (Zsh 5.9, bat, rg, eza, wos-tui, Dropbear SSH) sin perder el arranque en frío sub-300 ms de Alpine.",
        "arch_en": "Stage 1 (rust:1.85-bookworm) compiles BusyBox 1.37.0, Dropbear 2024.86 (key-only SSH), Zsh 5.9, ncursesw 6.5, and Nano 8.3 with musl-gcc -Os -static, plus Rust crates for x86_64-unknown-linux-musl (opt-level=z, lto=fat, panic=abort) and 15 static Rust/Go tools. Stage 2 copies /rootfs into FROM scratch without any Alpine or Debian base (2 OCI layers, 0 libc.so*, 75.40 MB gzip -9 rootfs). At boot, wos-init (546.0 KB stripped static musl binary, 544 KB runtime VmRSS) scans /sys, /proc, and /dev via wos_hw::scan_all() to write /run/wos/hardware.json (12.35 KB) before running workloads.",
        "arch_es": "La Etapa 1 (rust:1.85-bookworm) compila BusyBox 1.37.0, Dropbear 2024.86 (SSH solo con clave), Zsh 5.9, ncursesw 6.5 y Nano 8.3 con musl-gcc -Os -static, además de los crates Rust para x86_64-unknown-linux-musl (opt-level=z, lto=fat, panic=abort) y 15 herramientas estáticas Rust/Go. La Etapa 2 copia /rootfs sobre FROM scratch sin ninguna base Alpine ni Debian (2 capas OCI, 0 libc.so*, rootfs de 75,40 MB en gzip -9). Al arrancar, wos-init (binario musl estático de 546,0 KB, 544 KB VmRSS en ejecución) escanea /sys, /proc y /dev mediante wos_hw::scan_all() y escribe /run/wos/hardware.json (12,35 KB).",
        "tradeoff_en": "Why 172.32 MB vs Alpine's 7.43 MB? Alpine is bare BusyBox ash; wOS Lite bundles 116 userland binaries/commands in /bin & /usr/local/bin (Zsh 5.9 + 15 Rust/Go CLI tools + wos-tui + Dropbear + Rust PID 1) yet matches alpine:3.21 cold boot within 1.6% (279.366 ms vs 275.139 ms median, N=30) thanks to 2 overlayfs layers and zero ld.so resolution.",
        "tradeoff_es": "¿Por qué 172,32 MB frente a 7,43 MB de Alpine? Alpine es BusyBox ash desnudo; wOS Lite incluye 116 binarios/comandos en /bin y /usr/local/bin (Zsh 5.9 + 15 herramientas Rust/Go + wos-tui + Dropbear + PID 1 en Rust) pero iguala el arranque en frío de alpine:3.21 en un 1,6% (279,366 ms vs 275,139 ms mediana, N=30) gracias a 2 capas overlayfs y cero resolución dinámica ld.so.",
        "bullets_en": [
            "2-layer FROM scratch OCI image: 172.32 MB (75.40 MB gzip -9 rootfs, 0 libc.so* files)",
            "116 userland binaries/commands in /bin & /usr/local/bin: Zsh 5.9, BusyBox 1.37.0, Dropbear SSH, 15 Rust/Go CLI tools, wos-tui",
            "Rust PID 1 (wos-init, 544 KB VmRSS) emitting /run/wos/hardware.json via /sys before services start",
            "N=30 cold-boot parity: 279.366 ms median vs 275.139 ms on alpine:3.21 (within 1.6%)",
        ],
        "bullets_es": [
            "Imagen OCI FROM scratch de 2 capas: 172,32 MB (75,40 MB en gzip -9, 0 archivos libc.so*)",
            "116 binarios/comandos en /bin y /usr/local/bin: Zsh 5.9, BusyBox 1.37.0, Dropbear SSH, 15 CLI Rust/Go, wos-tui",
            "PID 1 en Rust (wos-init, 544 KB VmRSS) generando /run/wos/hardware.json vía /sys antes de los servicios",
            "Paridad de arranque N=30: 279,366 ms mediana vs 275,139 ms en alpine:3.21 (margen del 1,6%)",
        ],
        "snippet_12": (
            "# 1. Boot Rust PID 1 (wos-init), emit /run/wos/hardware.json, and verify 0 glibc\n"
            "docker run --rm wisrovi/wos:v0.1.0-lite sh -c \\\n"
            "  'head -n 8 /run/wos/hardware.json && find / -name \"libc.so*\" 2>/dev/null | wc -l'\n"
            "# PID 1 boot log: 18 active drivers, 1 GPUs, 0 serial, 2 audio | libc.so* count: 0\n\n"
            "# 2. Launch interactive Zsh 5.9 and run native Rust telemetry\n"
            "docker run --rm -it wisrovi/wos:v0.1.0-lite zsh -lc \"wos fetch && wos hw scan\"\n"
            "# Image: 172.32 MB (2 layers) | Cold boot p50: 279.366 ms (N=30)\n"
            "# /bin + /usr/local/bin entries: 116 | VmRSS wos-init: 544 KB"
        ),
        "snippet_12_es": (
            "# 1. Arranca PID 1 en Rust (wos-init), genera /run/wos/hardware.json y verifica 0 glibc\n"
            "docker run --rm wisrovi/wos:v0.1.0-lite sh -c \\\n"
            "  'head -n 8 /run/wos/hardware.json && find / -name \"libc.so*\" 2>/dev/null | wc -l'\n"
            "# Log PID 1: 18 active drivers, 1 GPUs, 0 serial, 2 audio | libc.so*: 0\n\n"
            "# 2. Inicia Zsh 5.9 interactivo y ejecuta telemetría nativa en Rust\n"
            "docker run --rm -it wisrovi/wos:v0.1.0-lite zsh -lc \"wos fetch && wos hw scan\"\n"
            "# Imagen: 172,32 MB (2 capas) | Arranque en frío p50: 279,366 ms (N=30)\n"
            "# Entradas en /bin + /usr/local/bin: 116 | VmRSS wos-init: 544 KB"
        ),
        "x_t1_en": "🧵 1/3 Most containers drag 400-900 MB of glibc/Python bloat. wOS Lite packs 116 userland tools (Zsh 5.9, 15 Rust/Go CLIs, wos-tui, Dropbear) into 2 FROM scratch musl layers—no Alpine/Debian base: 172.32 MB, 0 libc.so*.",
        "x_t1_es": "🧵 1/3 Muchos contenedores arrastran 400-900 MB de glibc/Python. wOS Lite empaqueta 116 herramientas (Zsh 5.9, 15 CLIs Rust/Go, wos-tui, Dropbear) en 2 capas musl FROM scratch sin base Alpine/Debian: 172,32 MB, 0 libc.so*.",
        "x_t2_en": "2/3 Rust PID 1 (wos-init, 544 KB VmRSS) scans /sys into /run/wos/hardware.json. 2 overlayfs layers + zero ld.so = 279.366 ms boot (vs 275.139 ms Alpine, N=30). Bare Alpine or pre-bundled static musl CLIs? Try: docker run --rm -it wisrovi/wos:v0.1.0-lite",
        "x_t2_es": "2/3 PID 1 Rust (wos-init, 544 KB VmRSS) escanea /sys en /run/wos/hardware.json. 2 capas overlayfs + cero ld.so = 279,366 ms (vs 275,139 ms Alpine, N=30). ¿Alpine puro o CLIs musl estáticas? Prueba: docker run --rm -it wisrovi/wos:v0.1.0-lite",
        "install_cmd": "docker run --rm -it wisrovi/wos:v0.1.0-lite zsh -lc \"wos fetch && wos hw scan\"",
        "chart": "01_lite_footprints.png",
        "chart2": "02_cold_boot_parity.png",
        "doi": "https://doi.org/10.5281/zenodo.25715573",
        "tags_en": "rust, linux, containers, opensource",
        "tags_es": "rust, linux, opensource, spanish",
        "hashtags_en": "#Rust #Linux #Containers #musl #WisroviSuite",
        "hashtags_es": "#Rust #Linux #Contenedores #musl #SuiteWisrovi",
        "question_en": "In your production containers, do you trade bare Alpine minimalism for pre-bundled static CLI tooling, or keep multi-stage musl builds strictly single-binary?",
        "question_es": "En vuestros contenedores de producción, ¿preferís la ligereza mínima de Alpine puro o empaquetar herramientas CLI estáticas musl listas para depurar sin glibc?",
    },
    {
        "nn": "02",
        "slug": "wos_init_pid1_rust",
        "title_en": "Memory-Safe PID 1 in Rust: 544 KB VmRSS & Deterministic Hardware Truth at Boot",
        "title_es": "PID 1 seguro en memoria con Rust: 544 KB VmRSS y telemetría hardware al arrancar",
        "hook_en": "Shell-script container entrypoints (tini/bash) leak zombie processes and know nothing about host GPUs or serial ports. wos-init is a 546.0 KB stripped static musl Rust PID 1 (544 KB VmRSS) that maps /sys before any service starts.",
        "hook_es": "Los entrypoints en shell (tini/bash) dejan procesos zombis y desconocen las GPUs o puertos serie del host. wos-init es un PID 1 en Rust musl estático de 546,0 KB (544 KB VmRSS) que mapea /sys antes de arrancar servicios.",
        "dilemma_en": "Running tini or bash as PID 1 solves basic signal forwarding but leaves hardware discovery and SSH key enforcement to ad-hoc scripts that fail silently under minimal musl environments without an Alpine/Debian base.",
        "dilemma_es": "Usar tini o bash como PID 1 resuelve señales básicas, pero delega el inventario hardware y el control SSH a scripts frágiles en entornos musl mínimos sin base Alpine ni Debian.",
        "arch_en": "Replacing tini/bash directly FROM scratch without any Alpine or Debian base, wos-init (546.0 KB stripped static musl binary; 707.7 KB unstripped host release) executes Phase-1 discovery via wos_hw::scan_all() across Linux /sys, /proc, and /dev, persisting a 12,350 B /run/wos/hardware.json snapshot. In serve mode, it enforces key-only Dropbear SSH (:2224, -s) via WOS_SSH_PUBKEY, supervises child daemons, reaps zombies, and refreshes hardware snapshots every 30s to detect hotplugged USB/ESP32 devices.",
        "arch_es": "Sustituyendo tini/bash directamente FROM scratch sin ninguna base Alpine ni Debian, wos-init (binario musl estático de 546,0 KB; 707,7 KB release sin strip) realiza descubrimiento Fase 1 con wos_hw::scan_all() sobre /sys, /proc y /dev, guardando /run/wos/hardware.json (12.350 B). En modo serve impone Dropbear SSH solo con clave (:2224, -s) vía WOS_SSH_PUBKEY, supervisa daemons, cosecha zombis y refresca el snapshot cada 30 s para detectar dispositivos USB/ESP32 hotplug.",
        "tradeoff_en": "Replacing tini/bash shell init with compiled Rust keeps resident memory at 544 KB VmRSS, executes wos-init + true in 35.532 ms median (N=30), and brings Dropbear SSH online in 263.126 ms median (194.706 ms min, N=10).",
        "tradeoff_es": "Sustituir tini/bash por Rust compilado mantiene la memoria residente en 544 KB VmRSS, ejecuta wos-init + true en 35,532 ms de mediana (N=30) y levanta Dropbear SSH en 263,126 ms de mediana (194,706 ms mín., N=10).",
        "bullets_en": [
            "546.0 KB stripped static musl binary consuming 544 KB VmRSS in wOS Lite",
            "Phase-1 wos_hw::scan_all() writes 12,350 B /run/wos/hardware.json (30s hotplug refresh)",
            "Reaps zombies & enforces key-only Dropbear SSH (:2224, -s via WOS_SSH_PUBKEY)",
            "SSH ready in 263.126 ms median (194.706 ms min, N=10); init+true 35.532 ms (N=30)",
        ],
        "bullets_es": [
            "Binario musl estático de 546,0 KB con solo 544 KB VmRSS en wOS Lite",
            "Phase-1 wos_hw::scan_all() escribe /run/wos/hardware.json (12.350 B, refresco hotplug 30 s)",
            "Cosecha zombis e impone Dropbear SSH solo con clave (:2224, -s vía WOS_SSH_PUBKEY)",
            "SSH operativo en 263,126 ms mediana (194,706 ms mín., N=10); init+true 35,532 ms (N=30)",
        ],
        "snippet_12": (
            "# 1. Boot Rust PID 1 (wos-init) and inspect deterministic /run/wos/hardware.json\n"
            "docker run --rm wisrovi/wos:v0.1.0-lite sh -c \\\n"
            "  'head -n 12 /run/wos/hardware.json && ps aux | head -n 5'\n"
            "# [wos-init] booting wOS v0.1.0 (PID=1, arch=x86_64)\n"
            "# [wos-init] hardware snapshot written to /run/wos/hardware.json\n\n"
            "# 2. Verify stripped static musl binary size & live hardware scan\n"
            "docker run --rm wisrovi/wos:v0.1.0-lite sh -c \\\n"
            "  'wc -c /usr/local/bin/wos-init && wos hw scan | head -n 6'\n"
            "# 559096 /usr/local/bin/wos-init (546.0 KB) | VmRSS: 544 KB | SSH p50: 263.126 ms (N=10)"
        ),
        "snippet_12_es": (
            "# 1. Arranca PID 1 en Rust (wos-init) e inspecciona /run/wos/hardware.json\n"
            "docker run --rm wisrovi/wos:v0.1.0-lite sh -c \\\n"
            "  'head -n 12 /run/wos/hardware.json && ps aux | head -n 5'\n"
            "# [wos-init] booting wOS v0.1.0 (PID=1, arch=x86_64)\n"
            "# [wos-init] hardware snapshot written to /run/wos/hardware.json\n\n"
            "# 2. Verifica el tamaño del binario musl estático y el escaneo hardware en vivo\n"
            "docker run --rm wisrovi/wos:v0.1.0-lite sh -c \\\n"
            "  'wc -c /usr/local/bin/wos-init && wos hw scan | head -n 6'\n"
            "# 559096 /usr/local/bin/wos-init (546,0 KB) | VmRSS: 544 KB | SSH p50: 263,126 ms (N=10)"
        ),
        "x_t1_en": "🧵 1/3 Replacing tini/bash FROM scratch (no Alpine/Debian base), wos-init is a 546.0 KB musl Rust PID 1 (544 KB VmRSS). Phase-1 wos_hw::scan_all() maps /sys into /run/wos/hardware.json (12,350 B) with 30s hotplug refresh.",
        "x_t1_es": "🧵 1/3 Sustituyendo tini/bash FROM scratch (sin base Alpine/Debian), wos-init es un PID 1 Rust musl de 546,0 KB (544 KB VmRSS). Phase-1 wos_hw::scan_all() mapea /sys en /run/wos/hardware.json (12.350 B) con refresco hotplug 30s.",
        "x_t2_en": "2/3 Reaps zombies & starts key-only Dropbear SSH (:2224, -s via WOS_SSH_PUBKEY) in 263.126 ms p50 (N=10). How do you handle pre-flight hardware checks? Try: docker run --rm wisrovi/wos:v0.1.0-lite",
        "x_t2_es": "2/3 Cosecha zombis y lanza Dropbear SSH solo con clave (:2224, -s vía WOS_SSH_PUBKEY) en 263,126 ms p50 (N=10). ¿Cómo validáis hardware al arrancar? Prueba: docker run --rm wisrovi/wos:v0.1.0-lite",
        "install_cmd": "docker run --rm wisrovi/wos:v0.1.0-lite sh -c 'cat /run/wos/hardware.json'",
        "chart": "02_cold_boot_parity.png",
        "chart2": "01_lite_footprints.png",
        "doi": "https://doi.org/10.5281/zenodo.25715119",
        "tags_en": "rust, linux, systems, opensource",
        "tags_es": "rust, linux, opensource, spanish",
        "hashtags_en": "#Rust #Linux #PID1 #Containers #WisroviSuite",
        "hashtags_es": "#Rust #Linux #PID1 #Contenedores #SuiteWisrovi",
        "question_en": "How do your container entrypoints handle zombie reaping and pre-flight hardware checks before starting application workers?",
        "question_es": "¿Cómo gestionáis la cosecha de procesos zombis y la detección hardware previa en vuestros entrypoints de contenedores?",
    },
    {
        "nn": "03",
        "slug": "wos_mcp_ai_native_os",
        "title_en": "AI-Native OS: Replacing Shell Scraping with JSON-RPC 2.0 MCP in 0.073 ms",
        "title_es": "SO AI-Nativo: Reemplazando el scraping bash por MCP JSON-RPC 2.0 en 0,073 ms",
        "hook_en": "LLM agents waste tokens parsing unstructured shell output (uname -a, nproc, ls). wOS embeds a native JSON-RPC 2.0 MCP stdio bus that answers warm tools/list in 0.073 ms and certifies 5 TOML hardware profiles in 3.5 ms.",
        "hook_es": "Los agentes LLM pierden tokens parseando texto suelto de shell (uname -a, nproc, ls). wOS integra un bus stdio MCP JSON-RPC 2.0 nativo que responde tools/list warm en 0,073 ms y certifica 5 perfiles TOML en 3,5 ms.",
        "dilemma_en": "Conventional POSIX systems expose state for human eyes, forcing autonomous agents to run brittle regexes over shell streams that break across distributions.",
        "dilemma_es": "Los sistemas POSIX clásicos exponen el estado para lectura humana, obligando a los agentes autónomos a usar regex frágiles sobre salidas de shell.",
        "arch_en": "Built FROM scratch (no Ubuntu/Debian base), wos-mcp v0.1.0 exposes initialize, tools/list, and tools/call over stdio backed by PyO3/Rust wos_sys.scan_hardware(). Five declarative TOML profiles (suite-wisrovi, neuralforge-mlops, esp32-aura-iot, data-fabric, process-audio) return typed ready=true/false contracts and strict -32601/-32602/-32700 JSON-RPC error codes.",
        "arch_es": "Construido FROM scratch (sin base Ubuntu ni Debian), wos-mcp v0.1.0 expone initialize, tools/list y tools/call por stdio apoyado en Rust/PyO3 wos_sys.scan_hardware(). Cinco perfiles TOML declarativos (suite-wisrovi, neuralforge-mlops, esp32-aura-iot, data-fabric, process-audio) devuelven contratos tipados ready=true/false y códigos JSON-RPC estrictos (-32601/-32602/-32700).",
        "tradeoff_en": "Typed wos_scan_hardware (2.924 ms p50) adds only 1.356 ms over untyped POSIX shell scraping (uname -a && nproc && ls, 1.568 ms p50, N=30) while eliminating parsing ambiguity alongside 21 agentic skill manifests (31,126 B in .agents/skills/ at bench SHA 03489b3).",
        "tradeoff_es": "La inspección tipada wos_scan_hardware (2,924 ms p50) añade solo 1,356 ms frente al scraping POSIX sin esquema (uname -a && nproc && ls, 1,568 ms p50, N=30), eliminando ambigüedades junto a 21 manifiestos de skills (31.126 B en .agents/skills/ en SHA 03489b3).",
        "bullets_en": [
            "wos-mcp v0.1.0 JSON-RPC 2.0 stdio server: warm tools/list in 0.073 ms p50 (N=30)",
            "5 declarative TOML profiles validated in 3.411-3.539 ms median via PyO3 wos_sys",
            "Strict -32601 (unknown tool), -32602 (unknown profile), -32700 (parse) contracts",
            "21 repo skill manifests (31,126 B in .agents/skills/ at bench SHA 03489b3)",
        ],
        "bullets_es": [
            "Servidor stdio wos-mcp v0.1.0 JSON-RPC 2.0: tools/list warm en 0,073 ms p50 (N=30)",
            "5 perfiles TOML declarativos validados en 3,411-3,539 ms vía PyO3 wos_sys",
            "Contratos estrictos -32601 (herramienta), -32602 (perfil) y -32700 (JSON inválido)",
            "21 manifiestos de skills en repo (31.126 B en .agents/skills/ en SHA 03489b3)",
        ],
        "snippet_12": (
            "# 1. Warm stdio tools/list: 0.073 ms p50 (after 307.8 ms cold init p99)\n"
            "docker run --rm --entrypoint python3 \\\n"
            "  wisrovi/wos:v0.1.0-python3.15 -c '\n"
            "import json, subprocess\n"
            "p = subprocess.Popen([\"python3\",\"-m\",\"wos_runtime.mcp_server\"],\n"
            "  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)\n"
            "req = {\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/list\"}\n"
            "p.stdin.write(json.dumps(req)+\"\\n\"); p.stdin.flush()\n"
            "print(p.stdout.readline()); p.terminate()'\n\n"
            "# 2. List all 5 declarative TOML hardware profiles\n"
            "docker run --rm wisrovi/wos:v0.1.0-python3.15 wos projects\n"
            "# wos_scan_hardware: 2.924 ms p50 | suite-wisrovi: ready=true (3.539 ms)"
        ),
        "snippet_12_es": (
            "# 1. Sesión stdio warm tools/list: 0,073 ms p50 (tras 307,8 ms init en frío p99)\n"
            "docker run --rm --entrypoint python3 \\\n"
            "  wisrovi/wos:v0.1.0-python3.15 -c '\n"
            "import json, subprocess\n"
            "p = subprocess.Popen([\"python3\",\"-m\",\"wos_runtime.mcp_server\"],\n"
            "  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)\n"
            "req = {\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/list\"}\n"
            "p.stdin.write(json.dumps(req)+\"\\n\"); p.stdin.flush()\n"
            "print(p.stdout.readline()); p.terminate()'\n\n"
            "# 2. Lista los 5 perfiles declarativos TOML de hardware\n"
            "docker run --rm wisrovi/wos:v0.1.0-python3.15 wos projects\n"
            "# wos_scan_hardware: 2,924 ms p50 | suite-wisrovi: ready=true (3,539 ms)"
        ),
        "sub1_en": "3-Layer AI-Native Architecture · N=30 Real Benchmarks · Open Science",
        "sub1_es": "Arquitectura AI-Nativa en 3 Capas · Benchmarks N=30 · Ciencia Abierta",
        "svg_en": (
            '<svg viewBox="0 0 280 120" width="100%" style="background:#020617;border-radius:8px;border:1px solid #334155;">'
            '<rect x="10" y="14" width="115" height="38" rx="6" fill="#0f172a" stroke="#38bdf8" stroke-width="1.5"/>'
            '<text x="67" y="31" fill="#38bdf8" font-size="8" font-weight="bold" text-anchor="middle">Stage 1: Bookworm</text>'
            '<text x="67" y="43" fill="#cbd5e1" font-size="6.8" text-anchor="middle">CPython 3.15.3 + PyO3 wos_sys</text>'
            '<line x1="125" y1="33" x2="152" y2="33" stroke="#10b981" stroke-width="2"/>'
            '<rect x="155" y="14" width="115" height="38" rx="6" fill="#0f172a" stroke="#10b981" stroke-width="1.5"/>'
            '<text x="212" y="31" fill="#10b981" font-size="8" font-weight="bold" text-anchor="middle">Stage 2: FROM scratch</text>'
            '<text x="212" y="43" fill="#cbd5e1" font-size="6.8" text-anchor="middle">wos:v0.1.0-python3.15 (glibc)</text>'
            '<rect x="20" y="68" width="240" height="38" rx="6" fill="#0f172a" stroke="#6366f1" stroke-width="1.5"/>'
            '<text x="140" y="85" fill="#a5b4fc" font-size="8" font-weight="bold" text-anchor="middle">JSON-RPC 2.0 MCP Stdio + PyO3 wos_sys.scan_hardware()</text>'
            '<text x="140" y="97" fill="#e2e8f0" font-size="6.4" text-anchor="middle">5 TOML Profiles (OCI) + 21 Repo Skills (.agents/skills/, SHA 03489b3)</text>'
            '</svg>'
        ),
        "svg_es": (
            '<svg viewBox="0 0 280 120" width="100%" style="background:#020617;border-radius:8px;border:1px solid #334155;">'
            '<rect x="10" y="14" width="115" height="38" rx="6" fill="#0f172a" stroke="#38bdf8" stroke-width="1.5"/>'
            '<text x="67" y="31" fill="#38bdf8" font-size="8" font-weight="bold" text-anchor="middle">Etapa 1: Bookworm</text>'
            '<text x="67" y="43" fill="#cbd5e1" font-size="6.8" text-anchor="middle">CPython 3.15.3 + PyO3 wos_sys</text>'
            '<line x1="125" y1="33" x2="152" y2="33" stroke="#10b981" stroke-width="2"/>'
            '<rect x="155" y="14" width="115" height="38" rx="6" fill="#0f172a" stroke="#10b981" stroke-width="1.5"/>'
            '<text x="212" y="31" fill="#10b981" font-size="8" font-weight="bold" text-anchor="middle">Etapa 2: FROM scratch</text>'
            '<text x="212" y="43" fill="#cbd5e1" font-size="6.8" text-anchor="middle">wos:v0.1.0-python3.15 (glibc)</text>'
            '<rect x="20" y="68" width="240" height="38" rx="6" fill="#0f172a" stroke="#6366f1" stroke-width="1.5"/>'
            '<text x="140" y="85" fill="#a5b4fc" font-size="7.2" font-weight="bold" text-anchor="middle">Bus Stdio MCP JSON-RPC 2.0 + PyO3 wos_sys.scan_hardware()</text>'
            '<text x="140" y="97" fill="#e2e8f0" font-size="6.2" text-anchor="middle">5 Perfiles TOML (OCI) + 21 Skills Repo (.agents/skills/, SHA 03489b3)</text>'
            '</svg>'
        ),
        "x_t1_en": "🧵 1/3 Agents waste tokens parsing uname/nproc/ls. Built FROM scratch (no Ubuntu/Debian base), wos-mcp v0.1.0 embeds JSON-RPC 2.0 stdio via PyO3/Rust wos_sys.scan_hardware(): warm tools/list 0.073 ms + 21 repo skills (.agents/skills/, SHA 03489b3).",
        "x_t1_es": "🧵 1/3 Agentes pierden tokens parseando uname/nproc/ls. FROM scratch (sin base Ubuntu/Debian), wos-mcp v0.1.0 integra stdio JSON-RPC 2.0 vía PyO3/Rust wos_sys.scan_hardware(): tools/list warm 0,073 ms + 21 skills repo (.agents/skills/, SHA 03489b3).",
        "x_t2_en": "2/3 Certifies 5 declarative TOML profiles (3.411-3.539 ms) with typed ready=true/false & -32601/-32602/-32700 contracts (2.924 vs 1.568 ms bash, N=30). Native MCP buses in OSes? Try: docker run --rm wisrovi/wos:v0.1.0-python3.15 wos projects",
        "x_t2_es": "2/3 Certifica 5 perfiles TOML declarativos (3,411-3,539 ms) con contratos tipados ready=true/false y -32601/-32602/-32700 (2,924 frente a 1,568 ms bash, N=30). ¿MCP nativo en SO? Prueba: docker run --rm wisrovi/wos:v0.1.0-python3.15 wos projects",
        "install_cmd": "docker run --rm wisrovi/wos:v0.1.0-python3.15 wos projects",
        "chart": "03_mcp_stdio_latency.png",
        "chart2": "01_lite_footprints.png",
        "doi": "https://doi.org/10.5281/zenodo.25716905",
        "tags_en": "ai, mcp, rust, python",
        "tags_es": "ai, mcp, opensource, spanish",
        "hashtags_en": "#MCP #AINativeOS #Rust #Python #WisroviSuite",
        "hashtags_es": "#MCP #SOAINativo #Rust #Python #SuiteWisrovi",
        "question_en": "Should operating systems expose native JSON-RPC/MCP introspection buses so AI agents stop scraping human shell text?",
        "question_es": "¿Deberían los sistemas operativos exponer buses JSON-RPC/MCP nativos para que los agentes IA dejen de parsear texto humano de bash?",
    },
    {
        "nn": "04",
        "slug": "wprotect_memfd_edge_ai",
        "title_en": "Zero-Disk Edge AI: AES-256-GCM + memfd_create Beats Plaintext /tmp Disk I/O at p99",
        "title_es": "Edge AI sin disco: AES-256-GCM + memfd_create supera al disco /tmp en p99",
        "hook_en": "Decrypting .onnx or .pt weights into /tmp leaves plaintext models exposed on disk. Loading via Ed25519 + AES-256-GCM + memfd_create keeps 0 bytes on disk—and beats /tmp p99 tail latency at 32 MB.",
        "hook_es": "Descifrar pesos .onnx o .pt en /tmp deja los modelos expuestos en disco. Cargarlos con Ed25519 + AES-256-GCM + memfd_create deja 0 bytes en disco y bate al disco /tmp en la cola p99 a 32 MB.",
        "dilemma_en": "Edge AI deployments must protect proprietary model IP on untrusted hardware without triggering unpredictable page-cache flush jitter during cold inference startup.",
        "dilemma_es": "Los despliegues Edge AI deben proteger la propiedad intelectual del modelo en hardware no confiable sin sufrir picos de latencia por escritura en caché de disco.",
        "arch_en": "Built FROM scratch (no Ubuntu/Debian base), wOS Python 3.15.3 includes native os.memfd_create(2) alongside kernel process hardening (RLIMIT_CORE=(0,0) and prctl(PR_SET_DUMPABLE, 0)). Encrypted payloads (WENC\\x02 AAD) are Ed25519-verified and AES-256-GCM decrypted directly into anonymous RAM file descriptors (/proc/self/fd/<fd>).",
        "arch_es": "Construido FROM scratch (sin base Ubuntu ni Debian), wOS Python 3.15.3 integra os.memfd_create(2) nativo junto con hardening de kernel (RLIMIT_CORE=(0,0) y prctl(PR_SET_DUMPABLE, 0)). Los artefactos cifrados (WENC\\x02 AAD) se verifican con Ed25519 y se descifran con AES-256-GCM directo en descriptores anónimos en RAM (/proc/self/fd/<fd>).",
        "tradeoff_en": "Across N=30 runs on 32 MB payloads, encrypted memfd_create completes in 91.847 ms (p95) and 94.638 ms (p99) with std=1.576 ms, outperforming plaintext /tmp disk I/O (103.452 ms p95, 124.509 ms p99, std=18.744 ms) with 11.9x lower jitter.",
        "tradeoff_es": "En N=30 ejecuciones con 32 MB, memfd_create cifrado tarda 91,847 ms (p95) y 94,638 ms (p99) con std=1,576 ms, superando al disco /tmp (103,452 ms p95, 124,509 ms p99, std=18,744 ms) con 11,9x menos jitter.",
        "bullets_en": [
            "Zero plaintext bytes written to /tmp or overlayfs during model load",
            "Ed25519 signature + AES-256-GCM AEAD + RLIMIT_CORE=(0,0) + PR_SET_DUMPABLE=0",
            "Native os.memfd_create verified in wisrovi/wos:v0.1.0-python3.15 (Python 3.15.3)",
            "32 MB p99: 94.638 ms (memfd) vs 124.509 ms (/tmp disk) with 11.9x lower variance",
        ],
        "bullets_es": [
            "Cero bytes en texto plano escritos en /tmp u overlayfs al cargar modelos",
            "Firma Ed25519 + AES-256-GCM AEAD + RLIMIT_CORE=(0,0) + PR_SET_DUMPABLE=0",
            "os.memfd_create nativo verificado en wisrovi/wos:v0.1.0-python3.15 (Python 3.15.3)",
            "32 MB p99: 94,638 ms (memfd) vs 124,509 ms (disco /tmp) con 11,9x menos varianza",
        ],
        "snippet_12": (
            "# 1. Verify memfd_create + RLIMIT_CORE=(0,0) in wOS Python 3.15.3\n"
            "docker run --rm --entrypoint python3 \\\n"
            "  wisrovi/wos:v0.1.0-python3.15 -c '\n"
            "import os, resource\n"
            "resource.setrlimit(resource.RLIMIT_CORE, (0, 0))\n"
            "fd = os.memfd_create(\"wenc_model\")\n"
            "os.write(fd, b\"WENC\\x02_RAM_ONLY\")\n"
            "print(\"RLIMIT_CORE:\", resource.getrlimit(resource.RLIMIT_CORE))\n"
            "print(\"fd:\", fd); os.close(fd)'\n"
            "# Output: RLIMIT_CORE: (0, 0) | fd: 3\n"
            "# 32 MB p99: 94.638 ms (memfd) vs 124.509 ms (/tmp)"
        ),
        "snippet_12_es": (
            "# 1. Verifica memfd_create + RLIMIT_CORE=(0,0) en wOS Python 3.15.3\n"
            "docker run --rm --entrypoint python3 \\\n"
            "  wisrovi/wos:v0.1.0-python3.15 -c '\n"
            "import os, resource\n"
            "resource.setrlimit(resource.RLIMIT_CORE, (0, 0))\n"
            "fd = os.memfd_create(\"wenc_model\")\n"
            "os.write(fd, b\"WENC\\x02_RAM_ONLY\")\n"
            "print(\"RLIMIT_CORE:\", resource.getrlimit(resource.RLIMIT_CORE))\n"
            "print(\"fd:\", fd); os.close(fd)'\n"
            "# Salida: RLIMIT_CORE: (0, 0) | fd: 3\n"
            "# 32 MB p99: 94,638 ms (memfd) vs 124,509 ms (/tmp)"
        ),
        "sub1_en": "Zero-Disk Edge AI · N=30 Real Benchmarks · Open Science",
        "sub1_es": "Edge AI sin Disco · Benchmarks N=30 · Ciencia Abierta",
        "svg_en": (
            '<svg viewBox="0 0 280 120" width="100%" style="background:#020617;border-radius:8px;border:1px solid #334155;">'
            '<rect x="10" y="14" width="115" height="38" rx="6" fill="#0f172a" stroke="#38bdf8" stroke-width="1.5"/>'
            '<text x="67" y="31" fill="#38bdf8" font-size="8" font-weight="bold" text-anchor="middle">Stage 1: WENC\\x02</text>'
            '<text x="67" y="43" fill="#cbd5e1" font-size="6.8" text-anchor="middle">Ed25519 + AES-256-GCM</text>'
            '<line x1="125" y1="33" x2="152" y2="33" stroke="#10b981" stroke-width="2"/>'
            '<rect x="155" y="14" width="115" height="38" rx="6" fill="#0f172a" stroke="#10b981" stroke-width="1.5"/>'
            '<text x="212" y="31" fill="#10b981" font-size="8" font-weight="bold" text-anchor="middle">Stage 2: RAM FD</text>'
            '<text x="212" y="43" fill="#cbd5e1" font-size="6.8" text-anchor="middle">os.memfd_create(2) 0B disk</text>'
            '<rect x="20" y="68" width="240" height="38" rx="6" fill="#0f172a" stroke="#6366f1" stroke-width="1.5"/>'
            '<text x="140" y="85" fill="#a5b4fc" font-size="7.5" font-weight="bold" text-anchor="middle">Kernel Hardening (wos:v0.1.0-python3.15, glibc)</text>'
            '<text x="140" y="97" fill="#e2e8f0" font-size="6.5" text-anchor="middle">RLIMIT_CORE=(0,0) + PR_SET_DUMPABLE=0 · 11.9x less jitter</text>'
            '</svg>'
        ),
        "svg_es": (
            '<svg viewBox="0 0 280 120" width="100%" style="background:#020617;border-radius:8px;border:1px solid #334155;">'
            '<rect x="10" y="14" width="115" height="38" rx="6" fill="#0f172a" stroke="#38bdf8" stroke-width="1.5"/>'
            '<text x="67" y="31" fill="#38bdf8" font-size="8" font-weight="bold" text-anchor="middle">Etapa 1: WENC\\x02</text>'
            '<text x="67" y="43" fill="#cbd5e1" font-size="6.8" text-anchor="middle">Ed25519 + AES-256-GCM</text>'
            '<line x1="125" y1="33" x2="152" y2="33" stroke="#10b981" stroke-width="2"/>'
            '<rect x="155" y="14" width="115" height="38" rx="6" fill="#0f172a" stroke="#10b981" stroke-width="1.5"/>'
            '<text x="212" y="31" fill="#10b981" font-size="8" font-weight="bold" text-anchor="middle">Etapa 2: FD RAM</text>'
            '<text x="212" y="43" fill="#cbd5e1" font-size="6.8" text-anchor="middle">os.memfd_create(2) 0B disco</text>'
            '<rect x="20" y="68" width="240" height="38" rx="6" fill="#0f172a" stroke="#6366f1" stroke-width="1.5"/>'
            '<text x="140" y="85" fill="#a5b4fc" font-size="7.3" font-weight="bold" text-anchor="middle">Hardening Kernel (wos:v0.1.0-python3.15, glibc)</text>'
            '<text x="140" y="97" fill="#e2e8f0" font-size="6.4" text-anchor="middle">RLIMIT_CORE=(0,0) + PR_SET_DUMPABLE=0 · 11,9x menos jitter</text>'
            '</svg>'
        ),
        "x_t1_en": "🧵 1/3 Decrypting .onnx/.pt into /tmp leaks IP on disk. Built FROM scratch (no Ubuntu/Debian base), wOS Python 3.15.3 verifies Ed25519 + AES-256-GCM (WENC\\x02) directly into os.memfd_create(2) RAM (/proc/self/fd): 0B on disk.",
        "x_t1_es": "🧵 1/3 Descifrar .onnx/.pt en /tmp expone modelos en disco. FROM scratch (sin base Ubuntu/Debian), wOS Python 3.15.3 verifica Ed25519 + AES-256-GCM (WENC\\x02) en os.memfd_create(2) RAM (/proc/self/fd): 0B en disco.",
        "x_t2_en": "2/3 With RLIMIT_CORE=(0,0) & PR_SET_DUMPABLE=0, 32 MB memfd finishes in 94.638 ms p99 vs 124.509 ms /tmp disk (11.9x less jitter, N=30). How do you block /tmp extraction? Try: docker run --rm wisrovi/wos:v0.1.0-python3.15 wos hw scan",
        "x_t2_es": "2/3 Con RLIMIT_CORE=(0,0) y PR_SET_DUMPABLE=0, memfd 32 MB acaba en 94,638 ms p99 vs 124,509 ms en /tmp (11,9x menos jitter, N=30). ¿Cómo evitáis volcados /tmp? Prueba: docker run --rm wisrovi/wos:v0.1.0-python3.15 wos hw scan",
        "short_cmd": "docker run --rm wisrovi/wos:v0.1.0-python3.15 wos -h",
        "install_cmd": "docker run --rm --entrypoint python3 wisrovi/wos:v0.1.0-python3.15 -c 'import os; print(hasattr(os, \"memfd_create\"))'",
        "chart": "04_memfd_32mb_p99.png",
        "chart2": "03_mcp_stdio_latency.png",
        "doi": "https://doi.org/10.5281/zenodo.25716646",
        "tags_en": "security, edgeai, linux, python",
        "tags_es": "security, edgeai, opensource, spanish",
        "hashtags_en": "#EdgeAI #CyberSecurity #Linux #memfd #WisroviSuite",
        "hashtags_es": "#EdgeAI #Ciberseguridad #Linux #memfd #SuiteWisrovi",
        "question_en": "How are you preventing /tmp and core-dump weight extraction on edge AI devices today?",
        "question_es": "¿Cómo protegéis hoy los pesos de vuestros modelos Edge AI frente a volcados en /tmp o core dumps?",
    },
    {
        "nn": "05",
        "slug": "wos_desktop_rust_125x",
        "title_en": "Zero-Framework Web Desktop in Rust: 10 Apps in 141 KB & 125.1x Faster Calc API",
        "title_es": "Escritorio Web en Rust sin Frameworks: 10 Apps en 141 KB y Calc 125,1x más rápido",
        "hook_en": "Web desktops don't need 80 MB of React/Electron or slow Python subprocesses. wos-desktop embeds 10 interactive apps in 141,816 B of vanilla HTML5/JS inside a 1,888.6 KB Rust binary—serving /api/calc 125.1x faster than Python.",
        "hook_es": "Un escritorio web no necesita 80 MB de React/Electron ni subprocesos Python lentos. wos-desktop embebe 10 apps en 141.816 B de HTML5/JS puro dentro de un binario Rust de 1.888,6 KB y responde 125,1x más rápido que Python.",
        "dilemma_en": "Shipping SPA toolchains inside containerised workspaces breaks offline reproducibility and inflates cold load times, while spawning Python per utility call introduces 47+ ms fork/exec latency.",
        "dilemma_es": "Meter toolchains SPA dentro de contenedores rompe la reproducibilidad offline e infla la carga inicial, mientras lanzar Python por petición añade >47 ms de latencia fork/exec.",
        "arch_en": "Built FROM scratch (no Ubuntu/Debian base), wos-desktop (1,933,936 B / 1,888.6 KB unstripped release; 1,722,872 B stripped in OCI) embeds static/index.html (141,816 B, 10 windows: win-term, win-files, win-browser, win-calc, win-notes, win-hw, win-pkg, win-office, win-apps, win-about) via include_str! and SVG/media assets via include_bytes!. calc.rs runs a recursive-descent scientific parser in 0.381 ms p50, and net.rs enforces literal argv isolation via Command::new('/usr/bin/nmcli').args(...).",
        "arch_es": "Construido FROM scratch (sin base Ubuntu ni Debian), wos-desktop (1.933.936 B / 1.888,6 KB release; 1.722.872 B stripped en OCI) embebe static/index.html (141.816 B, 10 ventanas) vía include_str! y los iconos SVG/media vía include_bytes!. calc.rs ejecuta un parser científico por descenso recursivo en 0,381 ms p50, y net.rs impone aislamiento literal argv con Command::new('/usr/bin/nmcli').args(...).",
        "tradeoff_en": "Zero external CDN/SPA dependencies (0 React/Vue/Angular hits) plus sub-millisecond HTML (0.724 ms p50), notes I/O (0.385-0.445 ms), and arithmetic (0.381 ms vs 47.661 ms Python subprocess, N=30).",
        "tradeoff_es": "Cero dependencias CDN/SPA externas (0 hits de React/Vue/Angular) con entrega submilisegundo de HTML (0,724 ms p50), notas (0,385-0,445 ms) y aritmética (0,381 ms frente a 47,661 ms en subproceso Python, N=30).",
        "bullets_en": [
            "10 interactive desktop apps in 141,816 B vanilla HTML5/CSS/JS (0 React/CDN)",
            "calc.rs recursive-descent parser: 0.381 ms p50 vs 47.661 ms Python (125.1x speedup)",
            "Literal argv isolation in net.rs rejects metacharacter SSIDs safely (HTTP 400)",
            "Live HTTP serving: index.html in 0.724 ms p50, SVG icons in 0.383 ms p50 (N=30)",
        ],
        "bullets_es": [
            "10 apps de escritorio en 141.816 B de HTML5/CSS/JS puro (0 React/CDN)",
            "Parser calc.rs por descenso recursivo: 0,381 ms p50 vs 47,661 ms Python (125,1x)",
            "Aislamiento literal argv en net.rs rechaza SSIDs maliciosos de forma segura (HTTP 400)",
            "Entrega HTTP en vivo: index.html en 0,724 ms p50 e iconos SVG en 0,383 ms p50 (N=30)",
        ],
        "snippet_12": (
            "# 1. Launch wOS Desktop (:8899) with CSRF token & test /api/calc\n"
            "docker run -d --rm -p 8899:8899 --name wos_ui \\\n"
            "  -e WOS_SESSION_TOKEN=wos-demo wisrovi/wos:v0.1.0-desktop\n"
            "sleep 1 && curl -s -X POST 127.0.0.1:8899/api/calc \\\n"
            "  -H 'X-WOS-Token: wos-demo' \\\n"
            "  -H 'Content-Type: application/json' \\\n"
            "  -d '{\"expr\":\"(128*4)+255/5\"}'\n"
            "# {\"bin\":\"1000110011\",\"hex\":\"233\",\"oct\":\"1063\",\"ok\":true,\"result\":563.0}\n\n"
            "# 2. Verify zero-framework binary size & clean up\n"
            "docker exec wos_ui wc -c /usr/local/bin/wos-desktop\n"
            "docker rm -f wos_ui\n"
            "# 1722872 B stripped | calc.rs: 0.381 ms p50 (125.1x vs Python)"
        ),
        "snippet_12_es": (
            "# 1. Inicia wOS Desktop (:8899) con token CSRF y prueba /api/calc\n"
            "docker run -d --rm -p 8899:8899 --name wos_ui \\\n"
            "  -e WOS_SESSION_TOKEN=wos-demo wisrovi/wos:v0.1.0-desktop\n"
            "sleep 1 && curl -s -X POST 127.0.0.1:8899/api/calc \\\n"
            "  -H 'X-WOS-Token: wos-demo' \\\n"
            "  -H 'Content-Type: application/json' \\\n"
            "  -d '{\"expr\":\"(128*4)+255/5\"}'\n"
            "# {\"bin\":\"1000110011\",\"hex\":\"233\",\"oct\":\"1063\",\"ok\":true,\"result\":563.0}\n\n"
            "# 2. Verifica el binario sin frameworks y limpia el contenedor\n"
            "docker exec wos_ui wc -c /usr/local/bin/wos-desktop\n"
            "docker rm -f wos_ui\n"
            "# 1722872 B stripped | calc.rs: 0,381 ms p50 (125,1x frente a Python)"
        ),
        "sub1_en": "Zero-Framework Rust Desktop · N=30 Real Benchmarks · Open Science",
        "sub1_es": "Escritorio Rust sin Frameworks · Benchmarks N=30 · Ciencia Abierta",
        "svg_en": (
            '<svg viewBox="0 0 280 120" width="100%" style="background:#020617;border-radius:8px;border:1px solid #334155;">'
            '<rect x="10" y="14" width="115" height="38" rx="6" fill="#0f172a" stroke="#38bdf8" stroke-width="1.5"/>'
            '<text x="67" y="31" fill="#38bdf8" font-size="7.2" font-weight="bold" text-anchor="middle">UI: include_str! / bytes!</text>'
            '<text x="67" y="43" fill="#cbd5e1" font-size="6.8" text-anchor="middle">10 Apps in 141,816 B HTML/JS</text>'
            '<line x1="125" y1="33" x2="152" y2="33" stroke="#10b981" stroke-width="2"/>'
            '<rect x="155" y="14" width="115" height="38" rx="6" fill="#0f172a" stroke="#10b981" stroke-width="1.5"/>'
            '<text x="212" y="31" fill="#10b981" font-size="8" font-weight="bold" text-anchor="middle">OCI: FROM scratch</text>'
            '<text x="212" y="43" fill="#cbd5e1" font-size="6.6" text-anchor="middle">wos-desktop (1,722,872 B)</text>'
            '<rect x="20" y="68" width="240" height="38" rx="6" fill="#0f172a" stroke="#6366f1" stroke-width="1.5"/>'
            '<text x="140" y="85" fill="#a5b4fc" font-size="7.5" font-weight="bold" text-anchor="middle">calc.rs 0.381 ms p50 (125.1x vs Python) + net.rs argv</text>'
            '<text x="140" y="97" fill="#e2e8f0" font-size="6.5" text-anchor="middle">0 React/CDN hits · index.html 0.724 ms p50 (:8899)</text>'
            '</svg>'
        ),
        "svg_es": (
            '<svg viewBox="0 0 280 120" width="100%" style="background:#020617;border-radius:8px;border:1px solid #334155;">'
            '<rect x="10" y="14" width="115" height="38" rx="6" fill="#0f172a" stroke="#38bdf8" stroke-width="1.5"/>'
            '<text x="67" y="31" fill="#38bdf8" font-size="7.2" font-weight="bold" text-anchor="middle">UI: include_str! / bytes!</text>'
            '<text x="67" y="43" fill="#cbd5e1" font-size="6.8" text-anchor="middle">10 Apps en 141.816 B HTML/JS</text>'
            '<line x1="125" y1="33" x2="152" y2="33" stroke="#10b981" stroke-width="2"/>'
            '<rect x="155" y="14" width="115" height="38" rx="6" fill="#0f172a" stroke="#10b981" stroke-width="1.5"/>'
            '<text x="212" y="31" fill="#10b981" font-size="8" font-weight="bold" text-anchor="middle">OCI: FROM scratch</text>'
            '<text x="212" y="43" fill="#cbd5e1" font-size="6.6" text-anchor="middle">wos-desktop (1.722.872 B)</text>'
            '<rect x="20" y="68" width="240" height="38" rx="6" fill="#0f172a" stroke="#6366f1" stroke-width="1.5"/>'
            '<text x="140" y="85" fill="#a5b4fc" font-size="7.3" font-weight="bold" text-anchor="middle">calc.rs 0,381 ms p50 (125,1x vs Python) + net.rs argv</text>'
            '<text x="140" y="97" fill="#e2e8f0" font-size="6.4" text-anchor="middle">0 hits React/CDN · index.html 0,724 ms p50 (:8899)</text>'
            '</svg>'
        ),
        "x_t1_en": "🧵 1/3 Web desktops don't need 80 MB React/Electron. Built FROM scratch (no Ubuntu/Debian base), wos-desktop embeds 10 apps in 141,816 B vanilla HTML5/JS (0 React/CDN) via include_str!/include_bytes! in 1,888.6 KB Rust.",
        "x_t1_es": "🧵 1/3 Un escritorio web no necesita 80 MB React/Electron. FROM scratch (sin base Ubuntu/Debian), wos-desktop embebe 10 apps en 141.816 B HTML5/JS puro (0 React/CDN) vía include_str!/include_bytes! en 1.888,6 KB Rust.",
        "x_t2_en": "2/3 calc.rs recursive-descent parser runs in 0.381 ms p50 (125.1x vs Python, N=30) & net.rs uses literal argv isolation (HTTP 400 on malicious SSIDs). Still defaulting to React/Vite? Try: docker run --rm wisrovi/wos:v0.1.0-desktop wos hw scan",
        "x_t2_es": "2/3 El parser de descenso recursivo calc.rs tarda 0,381 ms p50 (125,1x vs Python, N=30) y net.rs usa aislamiento literal argv (HTTP 400 en SSIDs maliciosos). ¿React/Vite por defecto? Prueba: docker run --rm wisrovi/wos:v0.1.0-desktop wos hw scan",
        "short_cmd": "docker run --rm wisrovi/wos:v0.1.0-desktop wos -h",
        "install_cmd": "docker run --rm -p 8899:8899 wisrovi/wos:v0.1.0-desktop",
        "chart": "05_rust_125x_calc.png",
        "chart2": "01_lite_footprints.png",
        "doi": "https://doi.org/10.5281/zenodo.25716387",
        "tags_en": "rust, webdev, performance, opensource",
        "tags_es": "rust, webdev, opensource, spanish",
        "hashtags_en": "#Rust #ZeroFramework #Performance #WisroviSuite",
        "hashtags_es": "#Rust #SinFrameworks #Rendimiento #SuiteWisrovi",
        "question_en": "When building internal or container admin UIs, do you still default to React/Vite, or is zero-framework HTML + Rust HTTP underrated?",
        "question_es": "Al construir consolas administrativas o escritorios embebidos, ¿seguís usando React/Vite por defecto o creéis que HTML puro + HTTP en Rust está infravalorado?",
    },
    {
        "nn": "06",
        "slug": "wos_14_ieee_papers_zenodo",
        "title_en": "14 Bilingual IEEE Papers & 53 Zenodo DOIs: Zero Synthetic Data in Systems R&D",
        "title_es": "14 Papers IEEE Bilingües y 53 DOIs en Zenodo: Cero Datos Sintéticos en I+D+i",
        "hook_en": "Most open-source projects publish claims without reproducible proof. Every subsystem of wOS is backed by 14 bilingual (EN/ES) 4-page IEEE papers, N=30 real benchmarks, and 53 Zenodo DOIs on ORCID.",
        "hook_es": "La mayoría de proyectos publican cifras sin pruebas reproducibles. Cada subsistema de wOS cuenta con 14 papers IEEE bilingües (EN/ES) de 4 páginas, benchmarks reales N=30 y 53 DOIs en Zenodo y ORCID.",
        "dilemma_en": "Bridging production systems engineering and doctoral-level scientific rigor requires eliminating synthetic benchmarks and separating pure Development (D) from empirical R&D (I+D) and original innovation (I+D+i).",
        "dilemma_es": "Unir ingeniería de sistemas en producción con rigor científico doctoral exige eliminar datos sintéticos y distinguir claramente entre Desarrollo (D), I+D e I+D+i.",
        "arch_en": "Separating pure Development (D=5) from empirical R&D (I+D=5) and original Innovation (I+D+i=4), each of the 14 papers in wOS/papers/ ships an automated evidencias/bench_*.py harness with zero synthetic data, environment.json, N=30 measurements, and 4-page IEEEtran LaTeX PDFs in EN & ES (0 Overfull hbox) audited before minting CERN/Zenodo DOIs linked to ORCID 0009-0005-0710-1861.",
        "arch_es": "Separando Desarrollo puro (D=5) de I+D empírica (5) e Innovación original (I+D+i=4), cada uno de los 14 papers en wOS/papers/ incluye su harness evidencias/bench_*.py con cero datos sintéticos, environment.json, mediciones N=30 y PDFs LaTeX IEEEtran de 4 páginas en EN y ES (0 Overfull hbox) auditados antes de emitir su DOI CERN/Zenodo vinculado a ORCID 0009-0005-0710-1861.",
        "tradeoff_en": "Combining 14 wOS systems papers with 13 IDE/HCI papers and 26 Causal/Explainable AI preprints creates a unified 53-work reproducible portfolio plus a 1-page PhD Research Statement (wisrovi.dev).",
        "tradeoff_es": "Sumar los 14 papers de sistemas wOS a los 13 de IDE/HCI y 26 preprints de IA Causal/XAI consolida un portfolio reproducible de 53 trabajos junto con un PhD Research Statement de 1 página (wisrovi.dev).",
        "bullets_en": [
            "14 IEEEtran papers separating D (5), I+D (5), and I+D+i (4) in EN & ES, 4 pp, 0 Overfull hbox",
            "Zero synthetic data: every metric comes from N=30 real host/container runs (evidencias/bench_*.py)",
            "All 53 works indexed with CERN/Zenodo DOIs & ORCID (0009-0005-0710-1861)",
            "CITATION.cff in repo + open 1-page PhD Research Statement PDF (wisrovi.dev)",
        ],
        "bullets_es": [
            "14 papers IEEEtran separando D (5), I+D (5) e I+D+i (4) en EN y ES, 4 pp, 0 Overfull hbox",
            "Cero datos sintéticos: cada métrica sale de N=30 ejecuciones reales (evidencias/bench_*.py)",
            "53 trabajos indexados con DOIs de CERN/Zenodo y ORCID (0009-0005-0710-1861)",
            "CITATION.cff en repo y PhD Research Statement PDF de 1 página (wisrovi.dev)",
        ],
        "snippet_12": (
            "# 1. Clone wOS and verify 14/14 approved bilingual IEEE papers\n"
            "gh repo clone wisrovi/wOS && cd wOS\n"
            "cat papers/PAPERS_STATUS.csv\n"
            "cat CITATION.cff | head -n 10\n\n"
            "# 2. Re-run real N=30 evidence harness (e.g., Paper IDI-3)\n"
            "bash papers/IDI/paper_idi3_ai_native_os_agent_orchestration/\\\n"
            "evidencias/run_all.sh\n"
            "# [bench_paper_idi3] Done -> bench_paper_idi3.json (N=30, zero synthetic data)\n"
            "# [generate_figures_idi3] Generated EN and ES PDF figures."
        ),
        "snippet_12_es": (
            "# 1. Clona wOS y verifica los 14/14 papers IEEE bilingües aprobados\n"
            "gh repo clone wisrovi/wOS && cd wOS\n"
            "cat papers/PAPERS_STATUS.csv\n"
            "cat CITATION.cff | head -n 10\n\n"
            "# 2. Re-ejecuta el harness real N=30 (p. ej., Paper IDI-3)\n"
            "bash papers/IDI/paper_idi3_ai_native_os_agent_orchestration/\\\n"
            "evidencias/run_all.sh\n"
            "# [bench_paper_idi3] Done -> bench_paper_idi3.json (N=30, cero datos sintéticos)\n"
            "# [generate_figures_idi3] Generated EN and ES PDF figures."
        ),
        "sub1_en": "14 IEEE Papers · 53 Zenodo DOIs · N=30 Real Benchmarks · Open Science",
        "sub1_es": "14 Papers IEEE · 53 DOIs Zenodo · Benchmarks N=30 · Ciencia Abierta",
        "svg_en": (
            '<svg viewBox="0 0 280 120" width="100%" style="background:#020617;border-radius:8px;border:1px solid #334155;">'
            '<rect x="10" y="14" width="115" height="38" rx="6" fill="#0f172a" stroke="#38bdf8" stroke-width="1.5"/>'
            '<text x="67" y="31" fill="#38bdf8" font-size="8" font-weight="bold" text-anchor="middle">14 IEEEtran Papers</text>'
            '<text x="67" y="43" fill="#cbd5e1" font-size="6.8" text-anchor="middle">5 D · 5 I+D · 4 I+D+i (EN/ES)</text>'
            '<line x1="125" y1="33" x2="152" y2="33" stroke="#10b981" stroke-width="2"/>'
            '<rect x="155" y="14" width="115" height="38" rx="6" fill="#0f172a" stroke="#10b981" stroke-width="1.5"/>'
            '<text x="212" y="31" fill="#10b981" font-size="8" font-weight="bold" text-anchor="middle">N=30 Real Evidence</text>'
            '<text x="212" y="43" fill="#cbd5e1" font-size="6.8" text-anchor="middle">bench_*.py + 0 Overfull hbox</text>'
            '<rect x="20" y="68" width="240" height="38" rx="6" fill="#0f172a" stroke="#6366f1" stroke-width="1.5"/>'
            '<text x="140" y="85" fill="#a5b4fc" font-size="7.5" font-weight="bold" text-anchor="middle">53 CERN/Zenodo DOIs + ORCID (0009-0005-0710-1861)</text>'
            '<text x="140" y="97" fill="#e2e8f0" font-size="6.5" text-anchor="middle">14 wOS + 13 IDE/HCI + 26 Causal/XAI + PhD Statement</text>'
            '</svg>'
        ),
        "svg_es": (
            '<svg viewBox="0 0 280 120" width="100%" style="background:#020617;border-radius:8px;border:1px solid #334155;">'
            '<rect x="10" y="14" width="115" height="38" rx="6" fill="#0f172a" stroke="#38bdf8" stroke-width="1.5"/>'
            '<text x="67" y="31" fill="#38bdf8" font-size="8" font-weight="bold" text-anchor="middle">14 Papers IEEEtran</text>'
            '<text x="67" y="43" fill="#cbd5e1" font-size="6.8" text-anchor="middle">5 D · 5 I+D · 4 I+D+i (EN/ES)</text>'
            '<line x1="125" y1="33" x2="152" y2="33" stroke="#10b981" stroke-width="2"/>'
            '<rect x="155" y="14" width="115" height="38" rx="6" fill="#0f172a" stroke="#10b981" stroke-width="1.5"/>'
            '<text x="212" y="31" fill="#10b981" font-size="8" font-weight="bold" text-anchor="middle">Evidencia Real N=30</text>'
            '<text x="212" y="43" fill="#cbd5e1" font-size="6.8" text-anchor="middle">bench_*.py + 0 Overfull hbox</text>'
            '<rect x="20" y="68" width="240" height="38" rx="6" fill="#0f172a" stroke="#6366f1" stroke-width="1.5"/>'
            '<text x="140" y="85" fill="#a5b4fc" font-size="7.3" font-weight="bold" text-anchor="middle">53 DOIs CERN/Zenodo + ORCID (0009-0005-0710-1861)</text>'
            '<text x="140" y="97" fill="#e2e8f0" font-size="6.4" text-anchor="middle">14 wOS + 13 IDE/HCI + 26 IA Causal/XAI + PhD Statement</text>'
            '</svg>'
        ),
        "x_t1_en": "🧵 1/3 Most OSS ships claims without proof. wOS separates Development (D=5) vs R&D (I+D=5) vs Innovation (I+D+i=4) across 14 bilingual 4-page IEEEtran papers (0 Overfull hbox) using N=30 bench_*.py runs with zero synthetic data.",
        "x_t1_es": "🧵 1/3 Mucho OSS publica sin pruebas. wOS separa Desarrollo (D=5) vs I+D (5) vs I+D+i (4) en 14 papers IEEEtran bilingües de 4 pp (0 Overfull hbox) con benchmarks reales N=30 (bench_*.py) y cero datos sintéticos.",
        "x_t2_en": "2/3 14 wOS + 13 IDE/HCI + 26 Causal/XAI = 53 CERN/Zenodo DOIs on ORCID + CITATION.cff & PhD Research Statement. Should OSS adopt N=30 paper harnesses? Run: gh repo clone wisrovi/wOS && cat wOS/papers/PAPERS_STATUS.csv",
        "x_t2_es": "2/3 14 wOS + 13 IDE/HCI + 26 IA Causal/XAI = 53 DOIs CERN/Zenodo en ORCID + CITATION.cff y PhD Research Statement. ¿Debería el OSS usar harnesses N=30? Ejecuta: gh repo clone wisrovi/wOS && cat wOS/papers/PAPERS_STATUS.csv",
        "short_cmd": "gh repo clone wisrovi/wOS",
        "install_cmd": "gh repo clone wisrovi/wOS && cat wOS/papers/PAPERS_STATUS.csv",
        "chart": "06_14_papers_metrics.png",
        "chart2": "03_mcp_stdio_latency.png",
        "doi": "https://doi.org/10.5281/zenodo.25716978",
        "tags_en": "research, openscience, rust, ai",
        "tags_es": "investigacion, cienciaabierta, opensource, spanish",
        "hashtags_en": "#OpenScience #IEEE #Zenodo #ORCID #WisroviSuite",
        "hashtags_es": "#CienciaAbierta #IEEE #Zenodo #ORCID #SuiteWisrovi",
        "question_en": "Should open-source infrastructure projects adopt reproducible N=30 paper harnesses as standard engineering documentation?",
        "question_es": "¿Deberían los proyectos open-source de infraestructura adoptar benchmarks reproducibles N=30 y papers técnicos como documentación estándar?",
    },
]


def render_a6_pdf(topic: dict, lang: str, out_pdf: Path) -> None:
    title = topic["title_en"] if lang == "en" else topic["title_es"]
    prob = topic["dilemma_en"] if lang == "en" else topic["dilemma_es"]
    bullets = topic["bullets_en"] if lang == "en" else topic["bullets_es"]
    tradeoff = topic["tradeoff_en"] if lang == "en" else topic["tradeoff_es"]
    question = topic["question_en"] if lang == "en" else topic["question_es"]
    snippet = topic["snippet_12"] if lang == "en" else topic.get("snippet_12_es", topic["snippet_12"])
    chart_uri = (MKT / "assets" / "charts" / topic["chart"]).resolve().as_uri()
    chart2_uri = (MKT / "assets" / "charts" / topic["chart2"]).resolve().as_uri()

    if lang == "en":
        sub1 = topic.get("sub1_en", "2-Layer Architecture · N=30 Real Benchmarks · Open Science")
        f2 = "Zero-hype systems analysis · Wisrovi Suite"
        s3_title = "03 · Verified Architecture Flow"
        default_svg_en = (
            '<svg viewBox="0 0 280 120" width="100%" style="background:#020617;border-radius:8px;border:1px solid #334155;">'
            '<rect x="10" y="14" width="115" height="38" rx="6" fill="#0f172a" stroke="#38bdf8" stroke-width="1.5"/>'
            '<text x="67" y="31" fill="#38bdf8" font-size="8.5" font-weight="bold" text-anchor="middle">Stage 1: Builder</text>'
            '<text x="67" y="43" fill="#cbd5e1" font-size="7" text-anchor="middle">musl-gcc + Rust static</text>'
            '<line x1="125" y1="33" x2="152" y2="33" stroke="#10b981" stroke-width="2"/>'
            '<rect x="155" y="14" width="115" height="38" rx="6" fill="#0f172a" stroke="#10b981" stroke-width="1.5"/>'
            '<text x="212" y="31" fill="#10b981" font-size="8.5" font-weight="bold" text-anchor="middle">Stage 2: FROM scratch</text>'
            '<text x="212" y="43" fill="#cbd5e1" font-size="7" text-anchor="middle">2 OCI Layers · 0 glibc</text>'
            '<rect x="35" y="68" width="210" height="38" rx="6" fill="#0f172a" stroke="#6366f1" stroke-width="1.5"/>'
            '<text x="140" y="85" fill="#a5b4fc" font-size="8.5" font-weight="bold" text-anchor="middle">Runtime Boot &amp; Verification</text>'
            '<text x="140" y="97" fill="#e2e8f0" font-size="7" text-anchor="middle">wos-init PID 1 + N=30 Real Telemetry</text>'
            '</svg>'
        )
        s3_body = (
            topic.get("svg_en", default_svg_en)
            + f'<ul style="font-size:8pt;padding-left:14px;margin:8px 0 0;color:#cbd5e1;line-height:1.35;"><li>{bullets[0]}</li><li>{bullets[2]}</li></ul>'
        )
        f3 = "Reproducible OCI & Rust pipeline · Wisrovi Suite"
        s4_title = "04 · Try in 10 Seconds"
        f4 = "Copy, execute, and verify live output"
        s5_title = "05 · Empirical Evidence (N=30)"
        s6_title = "06 · Production Contract"
        s6_body = f'<ul style="font-size:8.5pt;padding-left:14px;margin:0;color:#e2e8f0;line-height:1.4;"><li>{bullets[1]}</li><li>{bullets[3]}</li><li>Zero synthetic data (reproducible papers/ JSON benchmarks)</li></ul>'
        f6 = question
        s7_title = "07 · Cite, Run & Explore Wisrovi Suite"
        s7_body = (
            f'<div style="font-size:7.6pt;line-height:1.38;">'
            f'<b>Command:</b><br/><code>{topic["install_cmd"]}</code><br/><br/>'
            f'<b>GitHub:</b> <a href="https://github.com/wisrovi/wOS" style="color:#38bdf8;">https://github.com/wisrovi/wOS</a><br/>'
            f'<b>DOI:</b> <a href="{topic["doi"]}" style="color:#38bdf8;">{topic["doi"]}</a><br/>'
            f'<b>ORCID:</b> <a href="https://orcid.org/0009-0005-0710-1861" style="color:#38bdf8;">https://orcid.org/0009-0005-0710-1861</a><br/>'
            f'<b>Suite:</b> Wisrovi Suite (<a href="https://wisrovi.dev" style="color:#38bdf8;">https://wisrovi.dev</a>)'
            f'</div>'
        )
        f7 = 'Portal: <a href="https://wos.wisrovi.dev" style="color:#38bdf8;">https://wos.wisrovi.dev</a> · <a href="https://wisrovi.dev" style="color:#38bdf8;">https://wisrovi.dev</a>'
    else:
        sub1 = topic.get("sub1_es", "Arquitectura en 2 Capas · Benchmarks Reales N=30 · Ciencia Abierta")
        f2 = "Análisis de sistemas sin humo · Suite Wisrovi"
        s3_title = "03 · Flujo de Arquitectura Verificada"
        default_svg_es = (
            '<svg viewBox="0 0 280 120" width="100%" style="background:#020617;border-radius:8px;border:1px solid #334155;">'
            '<rect x="10" y="14" width="115" height="38" rx="6" fill="#0f172a" stroke="#38bdf8" stroke-width="1.5"/>'
            '<text x="67" y="31" fill="#38bdf8" font-size="8.5" font-weight="bold" text-anchor="middle">Etapa 1: Builder</text>'
            '<text x="67" y="43" fill="#cbd5e1" font-size="7" text-anchor="middle">musl-gcc + Rust estático</text>'
            '<line x1="125" y1="33" x2="152" y2="33" stroke="#10b981" stroke-width="2"/>'
            '<rect x="155" y="14" width="115" height="38" rx="6" fill="#0f172a" stroke="#10b981" stroke-width="1.5"/>'
            '<text x="212" y="31" fill="#10b981" font-size="8.5" font-weight="bold" text-anchor="middle">Etapa 2: FROM scratch</text>'
            '<text x="212" y="43" fill="#cbd5e1" font-size="7" text-anchor="middle">2 Capas OCI · 0 glibc</text>'
            '<rect x="35" y="68" width="210" height="38" rx="6" fill="#0f172a" stroke="#6366f1" stroke-width="1.5"/>'
            '<text x="140" y="85" fill="#a5b4fc" font-size="8.5" font-weight="bold" text-anchor="middle">Arranque y Verificación</text>'
            '<text x="140" y="97" fill="#e2e8f0" font-size="7" text-anchor="middle">wos-init PID 1 + Telemetría N=30</text>'
            '</svg>'
        )
        s3_body = (
            topic.get("svg_es", default_svg_es)
            + f'<ul style="font-size:8pt;padding-left:14px;margin:8px 0 0;color:#cbd5e1;line-height:1.35;"><li>{bullets[0]}</li><li>{bullets[2]}</li></ul>'
        )
        f3 = "Pipeline reproducible OCI y Rust · Suite Wisrovi"
        s4_title = "04 · Pruébalo en 10 Segundos"
        f4 = "Copia, ejecuta y verifica la salida en vivo"
        s5_title = "05 · Evidencia Empírica (N=30)"
        s6_title = "06 · Contrato de Producción"
        s6_body = f'<ul style="font-size:8.5pt;padding-left:14px;margin:0;color:#e2e8f0;line-height:1.4;"><li>{bullets[1]}</li><li>{bullets[3]}</li><li>Cero datos sintéticos (benchmarks JSON reproducibles en papers/)</li></ul>'
        f6 = question
        s7_title = "07 · Cita, Ejecuta y Explora Suite Wisrovi"
        s7_body = (
            f'<div style="font-size:7.6pt;line-height:1.38;">'
            f'<b>Comando:</b><br/><code>{topic["install_cmd"]}</code><br/><br/>'
            f'<b>GitHub:</b> <a href="https://github.com/wisrovi/wOS" style="color:#38bdf8;">https://github.com/wisrovi/wOS</a><br/>'
            f'<b>DOI:</b> <a href="{topic["doi"]}" style="color:#38bdf8;">{topic["doi"]}</a><br/>'
            f'<b>ORCID:</b> <a href="https://orcid.org/0009-0005-0710-1861" style="color:#38bdf8;">https://orcid.org/0009-0005-0710-1861</a><br/>'
            f'<b>Ecosistema:</b> Suite Wisrovi (<a href="https://wisrovi.dev" style="color:#38bdf8;">https://wisrovi.dev</a>)'
            f'</div>'
        )
        f7 = 'Portal: <a href="https://wos.wisrovi.dev" style="color:#38bdf8;">https://wos.wisrovi.dev</a> · <a href="https://wisrovi.dev" style="color:#38bdf8;">https://wisrovi.dev</a>'

    s5_charts = (
        f'<div style="display:flex;gap:4px;align-items:center;">'
        f'<img src="{chart_uri}" style="width:49%;height:34mm;object-fit:contain;border-radius:4px;border:1px solid #334155;background:#020617;"/>'
        f'<img src="{chart2_uri}" style="width:49%;height:34mm;object-fit:contain;border-radius:4px;border:1px solid #334155;background:#020617;"/>'
        f'</div><p style="font-size:7.2pt;color:#cbd5e1;margin:6px 0 0;line-height:1.3;">{tradeoff}</p>'
    )

    slides = [
        (f"wOS · {topic['nn']}", f"{title}<br/><span style='font-size:9pt;color:#38bdf8;font-weight:500;'>{sub1}</span>", AUTHOR_EN if lang == "en" else AUTHOR_ES),
        ("02 · The Bottleneck" if lang == "en" else "02 · El Problema", f"<span style='font-size:10pt;line-height:1.38;'>{prob}</span>", f2),
        (s3_title, s3_body, f3),
        (s4_title, f"<pre>{snippet}</pre>", f4),
        (s5_title, s5_charts, bullets[0]),
        (s6_title, s6_body, f6),
        (s7_title, s7_body, f7),
    ]
    slide_html = "\n".join(
        f'<div class="slide"><div class="tag">{h}</div><div class="mid">{body}</div><p class="foot">{ft}</p></div>'
        for h, body, ft in slides
    )
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
    @page {{ size: 105mm 148mm; margin: 0; }}
    body {{ margin: 0; font-family: system-ui, -apple-system, sans-serif; background: #0b1120; color: #f8fafc; }}
    .slide {{ width: 105mm; height: 148mm; box-sizing: border-box; padding: 9mm 8mm; page-break-after: always; display: flex; flex-direction: column; justify-content: space-between; background: linear-gradient(155deg, #0b1120 0%, #131c33 100%); border-left: 3px solid #38bdf8; }}
    .tag {{ font-size: 8.5pt; font-weight: 700; color: #38bdf8; letter-spacing: 0.06em; text-transform: uppercase; }}
    .mid {{ font-size: 11pt; line-height: 1.35; color: #f8fafc; font-weight: 600; }}
    pre {{ font-family: monospace; font-size: 5.8pt; line-height: 1.32; background: #020617; border: 1px solid #334155; padding: 5px; border-radius: 6px; white-space: pre-wrap; word-break: break-word; color: #34d399; margin: 0; }}
    code {{ font-family: monospace; font-size: 6pt; line-height: 1.35; color: #34d399; background: #020617; padding: 2px 4px; border-radius: 4px; white-space: pre-wrap; word-break: normal; overflow-wrap: normal; display: inline-block; max-width: 100%; }}
    .foot {{ font-size: 6.8pt; color: #94a3b8; border-top: 1px solid #1e293b; padding-top: 4px; margin: 0; line-height: 1.28; }}
    </style></head><body>{slide_html}</body></html>"""

    with tempfile.TemporaryDirectory() as tmp:
        hp = Path(tmp) / "slides.html"
        hp.write_text(html, encoding="utf-8")
        subprocess.run(
            [CHROME, "--headless", "--disable-gpu", "--no-sandbox", f"--print-to-pdf={out_pdf}", str(hp)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )


def main() -> None:
    new_rows = []
    start = date(2026, 12, 29)
    days_es = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]

    for i, tp in enumerate(TOPICS):
        nn = tp["nn"]
        slug = tp["slug"]
        folder = f"{nn}_{slug}"
        d = start + timedelta(days=i)
        chart_url = f"https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/{tp['chart']}"
        chart2_url = f"https://raw.githubusercontent.com/wisrovi/wOS/main/marketing/assets/charts/{tp['chart2']}"
        c1_en, c1_es = CHART_LABELS[tp["chart"]]
        c2_en, c2_es = CHART_LABELS[tp["chart2"]]
        snip_en = tp["snippet_12"]
        snip_es = tp.get("snippet_12_es", tp["snippet_12"])

        # 1. LinkedIn (Plain text, NO # headings, NO ``` fences, NO links in body, 3 bullets, 10+ line snippet, companion PDF)
        li_dir = MKT / "LinkedIn" / folder
        li_dir.mkdir(parents=True, exist_ok=True)
        (li_dir / "title.txt").write_text(tp["title_en"] + "\n", encoding="utf-8")
        (li_dir / "title_es.txt").write_text(tp["title_es"] + "\n", encoding="utf-8")

        li_en = (
            f"{tp['hook_en']}\n\n"
            f"{tp['arch_en']}\n\n"
            f"{tp['tradeoff_en']}\n\n"
            + "\n".join(f"▸ {b}" for b in tp["bullets_en"][:3])
            + f"\n\nTry & verify in 10 seconds:\n{snip_en}\n\n"
            + "Swipe through the attached 7-slide A6 engineering guide (companion_en.pdf) for the architecture diagram, both N=30 benchmark charts, and full Wisrovi Suite references.\n\n"
            + f"❓ {tp['question_en']}\n\n"
            + "Author: William Steve Rodriguez Villamizar (Wisrovi)\n"
            + "🔗 GitHub repo, Zenodo DOI, Wisrovi Suite portal & ORCID in the first comment and Slide 7 of the attached PDF.\n\n"
            + f"{tp['hashtags_en']}\n"
        )
        li_es = (
            f"{tp['hook_es']}\n\n"
            f"{tp['arch_es']}\n\n"
            f"{tp['tradeoff_es']}\n\n"
            + "\n".join(f"▸ {b}" for b in tp["bullets_es"][:3])
            + f"\n\nPruébalo y verifícalo en 10 segundos:\n{snip_es}\n\n"
            + "Desliza la guía técnica A6 de 7 diapositivas adjunta (companion_es.pdf) para ver el diagrama de arquitectura, ambos gráficos N=30 y las referencias de Suite Wisrovi.\n\n"
            + f"❓ {tp['question_es']}\n\n"
            + "Autor: William Steve Rodriguez Villamizar (Wisrovi)\n"
            + "🔗 Repositorio GitHub, DOI Zenodo, portal Suite Wisrovi y ORCID en el primer comentario y en la Diapositiva 7 del PDF adjunto.\n\n"
            + f"{tp['hashtags_es']}\n"
        )
        (li_dir / f"{nn}_LI_wOS_{slug}_en.md").write_text(li_en, encoding="utf-8")
        (li_dir / f"{nn}_LI_wOS_{slug}_es.md").write_text(li_es, encoding="utf-8")
        render_a6_pdf(tp, "en", li_dir / "companion_en.pdf")
        render_a6_pdf(tp, "es", li_dir / "companion_es.pdf")

        # 2. Medium (3 ### sections + 3 numbered achievements + --- footer, 100% localized)
        med_dir = MKT / "Medium" / folder
        med_dir.mkdir(parents=True, exist_ok=True)
        med_en = (
            f"# {tp['title_en']}\n"
            f"## Architectural Deep Dive: {tp['hook_en']}\n\n"
            f"*By {AUTHOR_EN} · Wisrovi Suite*\n\n"
            f"### 1. The Technical Dilemma\n{tp['dilemma_en']}\n\n{tp['tradeoff_en']}\n\n"
            f"![{c1_en}]({chart_url})\n\n"
            f"### 2. Internal Implementation & Live Verification\n{tp['arch_en']}\n\n"
            f"```bash\n{snip_en}\n```\n\n"
            f"![{c2_en}]({chart2_url})\n\n"
            f"### 3. Key Engineering Achievements (N=30 Real Data)\n"
            + "\n".join(f"{k}. **{b}**" for k, b in enumerate(tp["bullets_en"][:3], 1))
            + f"\n\n> **Open Technical Question:** {tp['question_en']}\n\n"
            + f"---\n*Run it in 10s: `{tp['install_cmd']}` · Explore [wisrovi/wOS](https://github.com/wisrovi/wOS) · Cite via {tp['doi']} · Wisrovi Suite: [wos.wisrovi.dev](https://wos.wisrovi.dev) · [wisrovi.dev](https://wisrovi.dev)*\n"
        )
        med_es = (
            f"# {tp['title_es']}\n"
            f"## Inmersión Arquitectónica: {tp['hook_es']}\n\n"
            f"*Por {AUTHOR_ES} · Suite Wisrovi*\n\n"
            f"### 1. El Dilema Técnico\n{tp['dilemma_es']}\n\n{tp['tradeoff_es']}\n\n"
            f"![{c1_es}]({chart_url})\n\n"
            f"### 2. Implementación Interna y Verificación en Vivo\n{tp['arch_es']}\n\n"
            f"```bash\n{snip_es}\n```\n\n"
            f"![{c2_es}]({chart2_url})\n\n"
            f"### 3. Logros Clave de Ingeniería (Datos Reales N=30)\n"
            + "\n".join(f"{k}. **{b}**" for k, b in enumerate(tp["bullets_es"][:3], 1))
            + f"\n\n> **Pregunta Técnica Abierta:** {tp['question_es']}\n\n"
            + f"---\n*Pruébalo en 10s: `{tp['install_cmd']}` · Explora [wisrovi/wOS](https://github.com/wisrovi/wOS) · Cita vía {tp['doi']} · Suite Wisrovi: [wos.wisrovi.dev](https://wos.wisrovi.dev) · [wisrovi.dev](https://wisrovi.dev)*\n"
        )
        (med_dir / f"{nn}_MED_wOS_{slug}_en.md").write_text(med_en, encoding="utf-8")
        (med_dir / f"{nn}_MED_wOS_{slug}_es.md").write_text(med_es, encoding="utf-8")

        # 3. Dev.to (YAML published: false, H1 title, 4 differentiators, both charts, Wisrovi Suite + all links)
        dev_dir = MKT / "Dev.to" / folder
        dev_dir.mkdir(parents=True, exist_ok=True)
        dev_en = (
            f"---\ntitle: \"{tp['title_en']}\"\npublished: false\ntags: {tp['tags_en']}\n---\n\n"
            f"# {tp['title_en']}\n\n"
            f"{tp['hook_en']}\n\n*By {AUTHOR_EN} · Wisrovi Suite*\n\n"
            f"![{c1_en}]({chart_url})\n\n"
            f"## Architecture & Trade-off\n{tp['arch_en']}\n\n{tp['tradeoff_en']}\n\n"
            f"![{c2_en}]({chart2_url})\n\n"
            f"```bash\n{snip_en}\n```\n\n"
            f"## Why This Architecture Matters\n"
            + "\n".join(f"- **{b}**" for b in tp["bullets_en"])
            + f"\n\n**Question for the community:** {tp['question_en']}\n\n"
            + f"- GitHub: https://github.com/wisrovi/wOS\n- Wisrovi Suite Portal: https://wos.wisrovi.dev & https://wisrovi.dev\n- Zenodo DOI: {tp['doi']}\n"
        )
        dev_es = (
            f"---\ntitle: \"{tp['title_es']}\"\npublished: false\ntags: {tp['tags_es']}\n---\n\n"
            f"# {tp['title_es']}\n\n"
            f"{tp['hook_es']}\n\n*Por {AUTHOR_ES} · Suite Wisrovi*\n\n"
            f"![{c1_es}]({chart_url})\n\n"
            f"## Arquitectura y Compromiso de Diseño\n{tp['arch_es']}\n\n{tp['tradeoff_es']}\n\n"
            f"![{c2_es}]({chart2_url})\n\n"
            f"```bash\n{snip_es}\n```\n\n"
            f"## Por qué esta arquitectura marca la diferencia\n"
            + "\n".join(f"- **{b}**" for b in tp["bullets_es"])
            + f"\n\n**Pregunta para la comunidad:** {tp['question_es']}\n\n"
            + f"- GitHub: https://github.com/wisrovi/wOS\n- Portal Suite Wisrovi: https://wos.wisrovi.dev y https://wisrovi.dev\n- DOI Zenodo: {tp['doi']}\n"
        )
        (dev_dir / f"{nn}_DEV_wOS_{slug}_en.md").write_text(dev_en, encoding="utf-8")
        (dev_dir / f"{nn}_DEV_wOS_{slug}_es.md").write_text(dev_es, encoding="utf-8")

        # 4. Reddit ([Showcase], 3 numbered points, both charts, Wisrovi Suite + wisrovi.dev + runnable command)
        red_dir = MKT / "Reddit" / folder
        red_dir.mkdir(parents=True, exist_ok=True)
        red_en = (
            f"[Showcase] {tp['title_en']}\n\n"
            f"{tp['hook_en']}\n\n"
            f"**Architecture & Design Trade-off:**\n{tp['arch_en']}\n\n{tp['tradeoff_en']}\n\n"
            f"**Verified N=30 Highlights:**\n"
            + "\n".join(f"{k}. {b}" for k, b in enumerate(tp["bullets_en"][:3], 1))
            + f"\n\n**Reproduce in 10 seconds:**\n```bash\n{snip_en}\n```\n\n"
            f"Benchmark charts: {chart_url} | {chart2_url}\n\n"
            f"Feedback welcome — {tp['question_en']}\n\n"
            f"Author: {AUTHOR_EN} | Wisrovi Suite | Repo: https://github.com/wisrovi/wOS | Portal: https://wos.wisrovi.dev | Suite: https://wisrovi.dev | DOI: {tp['doi']}\n"
        )
        red_es = (
            f"Versión en español — {tp['title_es']}\n\n"
            f"{tp['hook_es']}\n\n**Arquitectura y compromiso de diseño:**\n{tp['arch_es']}\n\n{tp['tradeoff_es']}\n\n"
            + "\n".join(f"{k}. {b}" for k, b in enumerate(tp["bullets_es"][:3], 1))
            + f"\n\n**Pruébalo en 10 segundos:**\n```bash\n{snip_es}\n```\n\n"
            f"Gráficos de benchmark: {chart_url} | {chart2_url}\n\n"
            f"{tp['question_es']}\n\n"
            f"Autor: {AUTHOR_ES} | Suite Wisrovi | Repo: https://github.com/wisrovi/wOS | Portal: https://wos.wisrovi.dev | Suite: https://wisrovi.dev | DOI: {tp['doi']}\n"
        )
        (red_dir / f"{nn}_RED_wOS_{slug}_en.md").write_text(red_en, encoding="utf-8")
        (red_dir / f"{nn}_RED_wOS_{slug}_es_comment.md").write_text(red_es, encoding="utf-8")

        # 5. X (3-tweet thread, EACH tweet <= 280 chars, both charts, Suite Wisrovi + 📦 + <=5 hashtags)
        x_dir = MKT / "X" / folder
        x_dir.mkdir(parents=True, exist_ok=True)
        t1_en = tp.get("x_t1_en") or tp["hook_en"][:275]
        t2_en = tp.get("x_t2_en") or f"2/3 {tp['bullets_en'][2]}\n{tp['bullets_en'][3]}"[:275]
        short_pkg = tp.get("short_cmd") or tp["install_cmd"].split(" zsh ")[0].split(" sh ")[0]
        t3_en = (
            f"3/3 MIT · wOS · Suite Wisrovi (Wisrovi)\n"
            f"📦 {short_pkg}\n"
            f"⭐ https://github.com/wisrovi/wOS\n"
            f"🌐 https://wos.wisrovi.dev https://wisrovi.dev\n"
            f"📄 {tp['doi']}\n"
            f"🆔 https://orcid.org/0009-0005-0710-1861\n"
            f"{tp['hashtags_en']}"
        )
        t1_es = tp.get("x_t1_es") or tp["hook_es"][:275]
        t2_es = tp.get("x_t2_es") or f"2/3 {tp['bullets_es'][2]}\n{tp['bullets_es'][3]}"[:275]
        t3_es = (
            f"3/3 MIT · wOS · Suite Wisrovi (Wisrovi)\n"
            f"📦 {short_pkg}\n"
            f"⭐ https://github.com/wisrovi/wOS\n"
            f"🌐 https://wos.wisrovi.dev https://wisrovi.dev\n"
            f"📄 {tp['doi']}\n"
            f"🆔 https://orcid.org/0009-0005-0710-1861\n"
            f"{tp['hashtags_es']}"
        )
        x_en = (
            f"{t1_en}\n\n"
            f"[Attach chart: marketing/assets/charts/{tp['chart']}]\n\n"
            f"{t2_en}\n\n"
            f"[Attach chart: marketing/assets/charts/{tp['chart2']}]\n\n"
            f"{t3_en}\n"
        )
        x_es = (
            f"{t1_es}\n\n"
            f"[Adjuntar gráfico: marketing/assets/charts/{tp['chart']}]\n\n"
            f"{t2_es}\n\n"
            f"[Adjuntar gráfico: marketing/assets/charts/{tp['chart2']}]\n\n"
            f"{t3_es}\n"
        )
        (x_dir / f"{nn}_X_wOS_{slug}_en.md").write_text(x_en, encoding="utf-8")
        (x_dir / f"{nn}_X_wOS_{slug}_es.md").write_text(x_es, encoding="utf-8")

        # 6. Indie Hackers (Builder hook, arch, both charts, runnable command, Wisrovi Suite + wisrovi.dev)
        ih_dir = MKT / "Indie_Hackers" / folder
        ih_dir.mkdir(parents=True, exist_ok=True)
        ih_en = (
            f"Hey builders! 👋\n\n**{tp['title_en']}**\n\n"
            f"{tp['hook_en']}\n\n{tp['arch_en']}\n\n{tp['tradeoff_en']}\n\n"
            f"![{c1_en}]({chart_url})\n![{c2_en}]({chart2_url})\n\n"
            f"```bash\n{snip_en}\n```\n\n"
            + "\n".join(f"- {b}" for b in tp["bullets_en"])
            + f"\n\n{tp['question_en']}\n\n"
            + f"Author: {AUTHOR_EN} | Wisrovi Suite | Repo: https://github.com/wisrovi/wOS | Portal: https://wos.wisrovi.dev | Suite: https://wisrovi.dev | DOI: {tp['doi']}\n"
        )
        ih_es = (
            f"¡Hola builders! 👋\n\n**{tp['title_es']}**\n\n"
            f"{tp['hook_es']}\n\n{tp['arch_es']}\n\n{tp['tradeoff_es']}\n\n"
            f"![{c1_es}]({chart_url})\n![{c2_es}]({chart2_url})\n\n"
            f"```bash\n{snip_es}\n```\n\n"
            + "\n".join(f"- {b}" for b in tp["bullets_es"])
            + f"\n\n{tp['question_es']}\n\n"
            + f"Autor: {AUTHOR_ES} | Suite Wisrovi | Repo: https://github.com/wisrovi/wOS | Portal: https://wos.wisrovi.dev | Suite: https://wisrovi.dev | DOI: {tp['doi']}\n"
        )
        (ih_dir / f"{nn}_IH_wOS_{slug}_en.md").write_text(ih_en, encoding="utf-8")
        (ih_dir / f"{nn}_IH_wOS_{slug}_es.md").write_text(ih_es, encoding="utf-8")

        for plat, rel_en, rel_es, pdf_en, pdf_es in [
            ("LinkedIn", f"marketing/LinkedIn/{folder}/{nn}_LI_wOS_{slug}_en.md", f"marketing/LinkedIn/{folder}/{nn}_LI_wOS_{slug}_es.md", f"marketing/LinkedIn/{folder}/companion_en.pdf", f"marketing/LinkedIn/{folder}/companion_es.pdf"),
            ("Medium", f"marketing/Medium/{folder}/{nn}_MED_wOS_{slug}_en.md", f"marketing/Medium/{folder}/{nn}_MED_wOS_{slug}_es.md", "", ""),
            ("Dev.to", f"marketing/Dev.to/{folder}/{nn}_DEV_wOS_{slug}_en.md", f"marketing/Dev.to/{folder}/{nn}_DEV_wOS_{slug}_es.md", "", ""),
            ("Reddit", f"marketing/Reddit/{folder}/{nn}_RED_wOS_{slug}_en.md", f"marketing/Reddit/{folder}/{nn}_RED_wOS_{slug}_es_comment.md", "", ""),
            ("X", f"marketing/X/{folder}/{nn}_X_wOS_{slug}_en.md", f"marketing/X/{folder}/{nn}_X_wOS_{slug}_es.md", "", ""),
            ("Indie_Hackers", f"marketing/Indie_Hackers/{folder}/{nn}_IH_wOS_{slug}_en.md", f"marketing/Indie_Hackers/{folder}/{nn}_IH_wOS_{slug}_es.md", "", ""),
        ]:
            new_rows.append([f"{plat[:3].upper()}-{nn}-EN", i + 1, days_es[d.weekday()], "wOS", plat, "EN", "09:30 AM CET", "PENDING", d.isoformat(), "", rel_en, pdf_en, tp["doi"]])
            new_rows.append([f"{plat[:3].upper()}-{nn}-ES", i + 1, days_es[d.weekday()], "wOS", plat, "ES", "16:30 PM CET", "PENDING", d.isoformat(), "", rel_es, pdf_es, tp["doi"]])

    track_csv = ROOT / "media" / "marketing_master_tracking.csv"
    existing = list(csv.reader(open(track_csv, encoding="utf-8"))) if track_csv.exists() else []
    header = existing[0] if existing else ["ID", "Dia_Campana", "Dia_Semana", "Repo", "Plataforma", "Idioma", "Horario_Sugerido", "Estado", "Fecha_Programada", "URL_Publicacion", "Ruta_Fuente", "PDF_Adjunto", "Notas"]
    yt_rows = [r for r in existing[1:] if r and r[0].startswith("YT-")]
    with open(track_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(yt_rows)
        w.writerows(new_rows)

    print(f"Rebuilt all 6 pillars ({len(new_rows)} social rows + {len(yt_rows)} YouTube Shorts rows)")


if __name__ == "__main__":
    main()

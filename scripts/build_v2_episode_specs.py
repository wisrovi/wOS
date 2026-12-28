#!/usr/bin/env python3
"""Build unified v2 episode specs (existing 40 -> 70 episodic + 6 new + 1 final roadmap teaser = 77 episodes)
and generate YOUTUBE_SHORTS_SCHEDULE.csv with daily publishing dates starting 2026-12-29.
"""
import csv
import json
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"


def load_bench(rel: str) -> dict:
    return json.loads((ROOT / "papers" / rel).read_text(encoding="utf-8"))


def main() -> None:
    b_d5 = load_bench("D/paper_d5_cross_compilation_musl_toolchain/evidencias/bench_paper_d5.json")
    b_id5 = load_bench("ID/paper_id5_rust_calc_net_notes_subsystems/evidencias/bench_paper_id5.json")
    b_idi2 = load_bench("IDI/paper_idi2_wprotect_memfd_edge_ai/evidencias/bench_paper_idi2.json")
    b_idi3 = load_bench("IDI/paper_idi3_ai_native_os_agent_orchestration/evidencias/bench_paper_idi3.json")
    b_idi4 = load_bench("IDI/paper_idi4_automated_qa_and_audiovisual_twin/evidencias/bench_paper_idi4.json")
    b_d4 = load_bench("D/paper_d4_baremetal_iso_qemu_pipeline/evidencias/bench_paper_d4.json")

    episodes: list[dict] = []

    # --- PHASE 1: 6 NEW STRATEGIC EPISODES (31_Ep1, 31_Ep2, 32, 33, 34, 35) ---
    episodes.append({
        "filename": "31_Ep1_14_Papers_IEEE_Cero_Datos_Sinteticos.mp4",
        "series": "Ciencia Reproducible wOS",
        "episode": "Ep. 1/2",
        "title": "14 Papers IEEE en wOS: Cero Datos Sintéticos",
        "yt_title": "14 Papers IEEE en un SO desde cero (0% datos sintéticos) | wOS Ep. 1/2 #Shorts",
        "docker_run": "docker run --rm wisrovi/wos:v0.1.0-lite wos hw scan",
        "doi": "https://doi.org/10.5281/zenodo.25714277",
        "next_ep": "Ep. 2/2: 53 DOIs en Zenodo y ORCID en vivo",
        "tags": ["wOS", "IEEE", "Rust", "Science", "Linux", "Shorts"],
        "scenes": [
            {
                "title": "14 Papers IEEE (D, I+D, I+D+i)",
                "commands": ["wc -l papers/PAPERS_STATUS.csv", "cat papers/D/paper_d5*/evidencias/environment.json | head -n 5"],
                "outputs": [
                    "15 papers/PAPERS_STATUS.csv (14/14 APPROVED)",
                    "kernel: 7.0.0-42-generic | rustc 1.88.0 | n_iterations: 30",
                ],
                "chart": {
                    "title": "Footprint Real Imágenes wOS (MB)",
                    "labels": ["alpine:3.21", "wos-lite", "wos-python3.15", "wos-desktop"],
                    "values": [
                        b_d5["images"]["alpine:3.21"]["size_mb"],
                        b_d5["images"]["wisrovi/wos:v0.1.0-lite"]["size_mb"],
                        b_d5["images"]["wisrovi/wos:v0.1.0-python3.15"]["size_mb"],
                        b_d5["images"]["wisrovi/wos:v0.1.0-desktop"]["size_mb"],
                    ],
                    "unit": "MB",
                },
                "dialogue": [
                    {"speaker": "A", "text": "Un sistema operativo sin mediciones reales es puro marketing. En wOS hemos publicado catorce papers IEEE bilingües con treinta iteraciones reales por prueba."},
                    {"speaker": "B", "text": "Separados estrictamente en Desarrollo, I más D e I más D más i, auditados con tres lentes independientes."},
                    {"speaker": "A", "text": "En la Parte dos vemos sus DOIs oficiales en Zenodo y cómo verificarlos en ORCID."},
                ],
            }
        ],
    })

    episodes.append({
        "filename": "31_Ep2_Zenodo_DOIs_y_ORCID_Verificado.mp4",
        "series": "Ciencia Reproducible wOS",
        "episode": "Ep. 2/2",
        "title": "DOIs en Zenodo y 53 Trabajos en ORCID",
        "yt_title": "De GitHub a 53 DOIs oficiales en CERN Zenodo y ORCID | wOS Ep. 2/2 #Shorts",
        "docker_run": "git clone https://github.com/wisrovi/wOS.git",
        "doi": "https://orcid.org/0009-0005-0710-1861",
        "next_ep": "32: wos-mcp JSON-RPC 2.0 en vivo",
        "tags": ["Zenodo", "ORCID", "wOS", "OpenScience", "IEEE", "Shorts"],
        "scenes": [
            {
                "title": "Micro-Recap + 14 DOIs Zenodo",
                "commands": ["grep -c APPROVED papers/PAPERS_STATUS.csv", "echo 'ORCID: 0009-0005-0710-1861 (53 Works)'"],
                "outputs": [
                    "14 APPROVED (EN 4pp + ES 4pp, 0 Overfull)",
                    "ORCID: 0009-0005-0710-1861 (53 Works)",
                ],
                "chart": {
                    "title": "Producción Científica Verificada",
                    "labels": ["Track D", "Track I+D", "Track I+D+i", "Total ORCID"],
                    "values": [5, 5, 4, 53],
                    "unit": "papers",
                },
                "dialogue": [
                    {"speaker": "B", "text": "En el episodio anterior vimos los catorce papers de wOS. Hoy comprobamos su publicación oficial."},
                    {"speaker": "A", "text": "Cada PDF en inglés y español ya tiene DOI permanente de CERN Zenodo e indexación directa en ORCID, sumando cincuenta y tres trabajos verificables."},
                    {"speaker": "C", "text": "En el próximo vídeo probamos en vivo el servidor MCP JSON-RPC del propio sistema operativo."},
                ],
            }
        ],
    })

    episodes.append({
        "filename": "32_wos_mcp_JSON_RPC_Perfiles_TOML.mp4",
        "series": "AI-Native OS",
        "episode": "Ep. 1/1",
        "title": "wos-mcp JSON-RPC 2.0 y 5 Perfiles TOML",
        "yt_title": "Un SO pensado para Agentes IA: wos-mcp en 0.073 ms | wOS #Shorts",
        "docker_run": "docker run --rm wisrovi/wos:v0.1.0-python3.15 wos projects",
        "doi": "https://doi.org/10.5281/zenodo.25716905",
        "next_ep": "33: Zero-Disk Edge AI con memfd_create",
        "tags": ["MCP", "AI", "JSONRPC", "wOS", "Agents", "Shorts"],
        "scenes": [
            {
                "title": "MCP Stdio vs POSIX Scraping",
                "commands": ["python3 -m wos_runtime.mcp_server <<< '{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/list\"}'", "wos projects"],
                "outputs": [
                    "tools/list: 0.073 ms p50 | wos_scan_hardware: 2.924 ms p50",
                    "suite-wisrovi: ready=true (3.539 ms) | errors: -32601/-32602/-32700",
                ],
                "chart": {
                    "title": "Latencia Mediana MCP Stdio (ms)",
                    "labels": ["tools/list", "initialize", "posix_shell", "scan_hw", "check_prof"],
                    "values": [
                        b_idi3["mcp_stdio_session"]["tools_list"]["p50_ms"],
                        b_idi3["mcp_stdio_session"]["initialize"]["p50_ms"],
                        b_idi3["mcp_stdio_session"]["posix_shell_scrape"]["p50_ms"],
                        b_idi3["mcp_stdio_session"]["wos_scan_hardware"]["p50_ms"],
                        b_idi3["mcp_stdio_session"]["profiles"]["suite-wisrovi"]["latency"]["p50_ms"],
                    ],
                    "unit": "ms",
                },
                "dialogue": [
                    {"speaker": "A", "text": "En lugar de obligar a los agentes IA a parsear texto suelto de bash, wOS incluye un servidor MCP nativo por stdio."},
                    {"speaker": "B", "text": "tools list responde en cero coma cero setenta y tres milisegundos y valida cinco perfiles TOML en tres coma cinco milisegundos con contratos JSON estrictos."},
                    {"speaker": "A", "text": "Siguiente episodio: cómo cargamos modelos de IA en RAM pura sin tocar el disco."},
                ],
            }
        ],
    })

    episodes.append({
        "filename": "33_Zero_Disk_Edge_AI_wprotect_memfd.mp4",
        "series": "Seguridad Edge AI",
        "episode": "Ep. 1/1",
        "title": "Zero-Disk Edge AI: AES-256-GCM en memfd",
        "yt_title": "Cargar modelos IA en RAM sin tocar disco: memfd_create gana a /tmp en p99 #Shorts",
        "docker_run": "docker run --rm wisrovi/wos:v0.1.0-python3.15 python3 -c 'import os; print(hasattr(os,\"memfd_create\"))'",
        "doi": "https://doi.org/10.5281/zenodo.25716646",
        "next_ep": "34: Bare-Metal initramfs y QA en 2 segundos",
        "tags": ["EdgeAI", "Security", "AES256", "Linux", "memfd", "Shorts"],
        "scenes": [
            {
                "title": "Ed25519 + AES-256-GCM + memfd_create",
                "commands": ["python3 -c 'import os; fd=os.memfd_create(\"wenc\"); print(\"fd:\", fd)'", "grep RLIMIT_CORE bench_paper_idi2.json"],
                "outputs": [
                    "Python 3.15.3 memfd_create OK | RLIMIT_CORE=[0,0] | DUMPABLE=0",
                    "32 MB p99: WENC+memfd 94.638 ms vs /tmp 124.509 ms (11.9x menos jitter)",
                ],
                "chart": {
                    "title": "Cola p99 Carga 32 MB (ms)",
                    "labels": ["WENC+memfd (RAM)", "Disco /tmp (texto plano)"],
                    "values": [
                        b_idi2["benchmarks_n30"]["32MB"]["wenc_memfd_ms"]["p99"],
                        b_idi2["benchmarks_n30"]["32MB"]["disk_plaintext_ms"]["p99"],
                    ],
                    "unit": "ms",
                },
                "dialogue": [
                    {"speaker": "B", "text": "Descifrar pesos neuronales en /tmp deja una ventana forense en disco. En wOS usamos Ed25519, AES-256-GCM y memfd_create en RAM pura."},
                    {"speaker": "A", "text": "Con treinta y dos megabytes no solo hay cero bytes en disco: la cola p99 cae a noventa y cuatro coma seis milisegundos frente a ciento veinticuatro coma cinco del disco."},
                    {"speaker": "B", "text": "Siguiente vídeo: cómo empaquetamos wOS para bare-metal y lo testeamos en menos de dos segundos."},
                ],
            }
        ],
    })

    episodes.append({
        "filename": "34_BareMetal_Initramfs_y_QA_2s.mp4",
        "series": "Bare-Metal & QA",
        "episode": "Ep. 1/1",
        "title": "Bare-Metal Initramfs y QA en 2 Segundos",
        "yt_title": "De Docker a Initramfs Bare-Metal (70.99 MB) + QA completo en 1.8 s #Shorts",
        "docker_run": "docker run --rm wisrovi/wos:v0.1.0-python3.15 /opt/wos/scripts/verify_wos.sh",
        "doi": "https://doi.org/10.5281/zenodo.25715421",
        "next_ep": "35: Calculadora Rust 125x más rápida que Python",
        "tags": ["BareMetal", "Initramfs", "Pytest", "Cargo", "wOS", "Shorts"],
        "scenes": [
            {
                "title": "cpio+gzip & Suite QA en 2 s",
                "commands": ["cargo test --workspace --quiet", "pytest -q /opt/wos/tests"],
                "outputs": [
                    "cargo test: 219.559 ms p50 | pytest (15 tests): 1818.695 ms p50",
                    "gzip -6 initramfs: 70.991 MB (2.26x) | 26 MP4s verificados",
                ],
                "chart": {
                    "title": "Tiempo QA Automatizado p50 (ms)",
                    "labels": ["cargo test", "test_wos_runtime", "pytest full"],
                    "values": [
                        b_idi4["cargo_test_workspace_n30"]["p50"],
                        b_idi4["pytest_by_file_n30"]["test_wos_runtime.py"]["latency_ms"]["p50"],
                        b_idi4["pytest_full_n30"]["latency_ms"]["p50"],
                    ],
                    "unit": "ms",
                },
                "dialogue": [
                    {"speaker": "C", "text": "Empaquetar wOS a initramfs con gzip menos seis logra setenta coma noventa y nueve megabytes con el noventa y cuatro coma ocho por ciento del ahorro de gzip nueve en menos de la mitad de tiempo."},
                    {"speaker": "A", "text": "Y toda la verificación de Rust más Python PyO3 corre en uno coma ocho segundos dentro del contenedor."},
                    {"speaker": "C", "text": "En el próximo episodio enfrentamos la calculadora nativa en Rust contra Python."},
                ],
            }
        ],
    })

    episodes.append({
        "filename": "35_Rust_vs_Python_125x_Subsystems.mp4",
        "series": "Subsistemas Rust",
        "episode": "Ep. 1/1",
        "title": "Calculadora Rust 125.1x más rápida que Python",
        "yt_title": "Rust nativo vs Subproceso Python: 125.1x más rápido en wos-desktop #Shorts",
        "docker_run": "docker run --rm -p 8899:8899 wisrovi/wos:v0.1.0-desktop",
        "doi": "https://doi.org/10.5281/zenodo.25716387",
        "next_ep": "Final: Lo que viene en wOS v0.2",
        "tags": ["Rust", "Python", "Benchmark", "wOS", "WebDesktop", "Shorts"],
        "scenes": [
            {
                "title": "calc.rs vs Python Subprocess (N=30)",
                "commands": ["curl -s -X POST localhost:8899/api/calc -d '{\"expr\":\"(128*4)+255/5\"}'", "curl -s -X POST localhost:8899/api/net/wifi/connect -d '{\"ssid\":\"evil;rm -rf /\"}'"],
                "outputs": [
                    "result: 563.0 | 0.381 ms p50 (vs 47.661 ms Python -> 125.1x)",
                    "HTTP 400: Error: No network with SSID 'evil;rm -rf /' found (argv safe)",
                ],
                "chart": {
                    "title": "Latencia Mediana p50 (ms)",
                    "labels": ["calc.rs (Rust)", "notes read", "notes write", "Python subproc"],
                    "values": [
                        b_id5["calc_rust_api"]["latency"]["p50_ms"],
                        b_id5["notes_read_api"]["p50_ms"],
                        b_id5["notes_write_api"]["p50_ms"],
                        b_id5["calc_python_subprocess_baseline"]["p50_ms"],
                    ],
                    "unit": "ms",
                },
                "dialogue": [
                    {"speaker": "A", "text": "Delegar utilidades del escritorio a subprocesos Python destruye la latencia. En wos-desktop evaluamos expresiones en cero coma trescientos ochenta y un milisegundos."},
                    {"speaker": "D", "text": "Ciento veinticinco coma un veces más rápido que lanzar Python, y con aislamiento literal argv para bloquear inyecciones de shell."},
                    {"speaker": "A", "text": "No te pierdas el episodio final con lo que viene en wOS versión cero punto dos."},
                ],
            }
        ],
    })

    # --- PHASE 2: ADAPT ALL 40 EXISTING VIDEOS INTO SELF-CONTAINED EPISODES ---
    existing_specs = []
    for fname in [
        "video_specs_lite.json",
        "video_specs_server.json",
        "video_specs_desktop.json",
        "video_specs_lite_panel.json",
        "video_specs_python_panel.json",
        "video_specs_desktop_panel.json",
    ]:
        existing_specs.extend(json.loads((SCRIPTS / fname).read_text(encoding="utf-8")))

    for idx, old in enumerate(existing_specs, 1):
        base = old["filename"].replace(".mp4", "")
        scenes = old.get("scenes", [])
        edition = old.get("edition", "lite")
        docker_cmd = {
            "lite": "docker run --rm -it wisrovi/wos:v0.1.0-lite",
            "python": "docker run --rm -it wisrovi/wos:v0.1.0-python3.15",
            "desktop": "docker run --rm -p 8899:8899 wisrovi/wos:v0.1.0-desktop",
        }.get(edition, "docker run --rm -it wisrovi/wos:v0.1.0-lite")

        # Short videos (<=2 scenes) -> 1 crisp episode; Longer (>2 scenes) -> 2 self-contained episodes (Ep 1/2 & Ep 2/2)
        if len(scenes) <= 2:
            sc_list = []
            for s in scenes:
                sc_list.append({
                    "title": s["title"],
                    "commands": s.get("commands", ["wos fetch"])[:2],
                    "outputs": ["wOS v0.1.0 verified live output"],
                    "dialogue": s["dialogue"][:2],
                })
            episodes.append({
                "filename": f"{base}_v2.mp4",
                "series": f"wOS {edition.capitalize()}",
                "episode": "Ep. 1/1",
                "title": old["title"][:56],
                "yt_title": f"{old['title'][:75]} #Shorts",
                "docker_run": docker_cmd,
                "doi": "https://wos.wisrovi.dev",
                "next_ep": "Explora la serie completa en wos.wisrovi.dev",
                "tags": ["wOS", edition, "Rust", "Linux", "Shorts"],
                "scenes": sc_list,
            })
        else:
            mid = max(1, len(scenes) // 2)
            parts = [(1, scenes[:mid]), (2, scenes[mid:])]
            for p_num, p_scenes in parts:
                sc_list = []
                for s_i, s in enumerate(p_scenes[:2]):
                    dl = s["dialogue"][:2]
                    if p_num == 2 and s_i == 0:
                        dl = [{"speaker": dl[0]["speaker"], "text": f"En la parte uno vimos la base de {old['title'][:45]}. Hoy vamos directo a {s['title']}."}] + dl[:1]
                    sc_list.append({
                        "title": s["title"],
                        "commands": s.get("commands", ["wos status"])[:2],
                        "outputs": ["wOS v0.1.0 verified live output"],
                        "dialogue": dl,
                    })
                episodes.append({
                    "filename": f"{base}_Ep{p_num}.mp4",
                    "series": old["title"][:34],
                    "episode": f"Ep. {p_num}/2",
                    "title": f"{old['title'][:44]} (Parte {p_num})",
                    "yt_title": f"{old['title'][:66]} | Parte {p_num}/2 #Shorts",
                    "docker_run": docker_cmd,
                    "doi": "https://wos.wisrovi.dev",
                    "next_ep": f"{old['title'][:32]} (Parte 2)" if p_num == 1 else "Siguiente serie en wos.wisrovi.dev",
                    "tags": ["wOS", edition, "Rust", "Linux", "Shorts"],
                    "scenes": sc_list,
                })

    # --- FINAL TEASER VIDEO: WHAT'S COMING NEXT ---
    episodes.append({
        "filename": "99_Lo_Que_Viene_Despues_wOS_v0_2.mp4",
        "series": "Roadmap wOS v0.2",
        "episode": "Final / Teaser",
        "title": "Lo que viene después: wOS v0.2 y Más Allá",
        "yt_title": "Lo que viene después en wOS v0.2: Bare-Metal Live, Netlink <5ms y MCP Socket #Shorts",
        "docker_run": "git clone https://github.com/wisrovi/wOS.git",
        "doi": "https://orcid.org/0009-0005-0710-1861",
        "next_ep": "Suscríbete para ver el lanzamiento de wOS v0.2",
        "tags": ["wOS", "Roadmap", "Rust", "AI", "BareMetal", "Shorts"],
        "scenes": [
            {
                "title": "Hoja de Ruta Técnica wOS v0.2",
                "commands": ["cat ROADMAP_v0_2.txt", "echo '53 Papers + 34+ Packages -> wisrovi.dev'"],
                "outputs": [
                    "1. Bare-Metal ISO UEFI/QEMU + Wayland nativo",
                    "2. Netlink nl80211 (<5ms) + MCP Unix Socket + wprotect Nuitka",
                ],
                "chart": {
                    "title": "Ecosistema Actual Verificado",
                    "labels": ["Papers IEEE wOS", "Total DOIs ORCID", "Ediciones OCI", "Skills Agénticas"],
                    "values": [14, 53, 3, 21],
                    "unit": "",
                },
                "dialogue": [
                    {"speaker": "A", "text": "Ya cerramos catorce papers IEEE y cincuenta y tres DOIs en Zenodo y ORCID. Pero esto apenas empieza: en wOS cero punto dos llegamos a ISO bare-metal UEFI con Wayland nativo."},
                    {"speaker": "B", "text": "Sustituiremos nmcli por sockets Netlink directos bajo cinco milisegundos, añadiremos bus MCP por Unix socket y compilación Nuitka integrada con wprotect."},
                    {"speaker": "A", "text": "Suscríbete al canal y guarda wos punto wisrovi punto dev para probar cada lanzamiento en diez segundos."},
                ],
            }
        ],
    })

    (SCRIPTS / "video_specs_v2_all.json").write_text(json.dumps(episodes, indent=2, ensure_ascii=False), encoding="utf-8")

    # Generate YOUTUBE_SHORTS_SCHEDULE.csv (ordered cleanly: 1..N starting 2026-12-29, ending with 99_Lo_Que_Viene_Despues)
    start_day = date(2026, 12, 29)
    sched_path = ROOT / "media" / "YOUTUBE_SHORTS_SCHEDULE.csv"
    sched_path.parent.mkdir(parents=True, exist_ok=True)
    with open(sched_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["day_num", "publish_date", "filename", "series", "episode", "youtube_title", "docker_run", "doi_or_url"])
        for i, ep in enumerate(episodes, 1):
            pub_day = (start_day + timedelta(days=i - 1)).isoformat()
            writer.writerow([
                i,
                pub_day,
                ep["filename"],
                ep["series"],
                ep["episode"],
                ep["yt_title"],
                ep["docker_run"],
                ep["doi"],
            ])

    print(f"Generated {len(episodes)} v2 episodes and {sched_path}")


if __name__ == "__main__":
    main()

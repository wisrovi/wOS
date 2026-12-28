#!/usr/bin/env python3
"""Regenerate fig2 and fig3 for paper_idi3 (EN and ES with decimal commas)."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

BASE = Path("/home/william.rodriguez/Documents/w_libraries/w_libraries/wOS/papers/IDI/paper_idi3_ai_native_os_agent_orchestration")
data = json.loads((BASE / "evidencias/bench_paper_idi3.json").read_text())["mcp_stdio_session"]

plt.rcParams.update({"font.size": 8.5, "axes.grid": True, "grid.alpha": 0.25})


def comma_fmt(x, pos):
    return f"{x:.1f}".replace(".", ",") if x % 1 else f"{int(x)}"


for lang in ["en", "es"]:
    fig_dir = BASE / lang / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    # Fig 2: MCP stdio vs POSIX shell scrape (p50, p95)
    keys = ["tools_list", "initialize", "posix_shell_scrape", "wos_scan_hardware", "wos_system_status"]
    names = ["tools/list", "initialize\n(warm p50)", "POSIX shell\n(untyped)", "wos_scan_\nhardware", "wos_system_\nstatus"]
    x = range(len(keys))
    w = 0.34
    fig, ax = plt.subplots(figsize=(4.4, 2.4))
    ax.bar([i - w / 2 for i in x], [data[k]["p50_ms"] for k in keys], width=w, label="p50", color="#0ea5e9")
    ax.bar([i + w / 2 for i in x], [data[k]["p95_ms"] for k in keys], width=w, label="p95", color="#f59e0b")
    ax.set_xticks(list(x))
    ax.set_xticklabels(names, fontsize=7.5)
    ax.set_ylabel("Latencia (ms)" if lang == "es" else "Latency (ms)")
    ax.set_title("Bus MCP stdio vs. scraping POSIX (N=30)" if lang == "es" else "MCP Stdio Bus vs. POSIX Shell Baseline (N=30)")
    ax.legend(frameon=False, ncol=2)
    if lang == "es":
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(comma_fmt))
    fig.tight_layout()
    fig.savefig(fig_dir / "fig2_mcp_stdio.pdf")
    plt.close(fig)

    # Fig 3: Declarative profile readiness latency (p50, p95, p99)
    profs = ["suite-wisrovi", "neuralforge-mlops", "esp32-aura-iot", "data-fabric", "process-audio"]
    p_short = ["suite-\nwisrovi", "neuralforge\nmlops", "esp32-\naura-iot", "data-\nfabric", "process-\naudio"]
    xp = range(len(profs))
    w3 = 0.25
    fig, ax = plt.subplots(figsize=(4.4, 2.4))
    ax.bar([i - w3 for i in xp], [data["profiles"][p]["latency"]["p50_ms"] for p in profs], width=w3, label="p50", color="#10b981")
    ax.bar(xp, [data["profiles"][p]["latency"]["p95_ms"] for p in profs], width=w3, label="p95", color="#f59e0b")
    ax.bar([i + w3 for i in xp], [data["profiles"][p]["latency"]["p99_ms"] for p in profs], width=w3, label="p99", color="#ef4444")
    ax.set_xticks(list(xp))
    ax.set_xticklabels(p_short, fontsize=7.5)
    ax.set_ylabel("Latencia (ms)" if lang == "es" else "Latency (ms)")
    ax.set_title("Validación de perfiles TOML (N=30)" if lang == "es" else "Declarative TOML Profile Validation (N=30)")
    ax.legend(frameon=False, ncol=3)
    if lang == "es":
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(comma_fmt))
    fig.tight_layout()
    fig.savefig(fig_dir / "fig3_mcp_contracts.pdf")
    plt.close(fig)

print("Regenerated fig2 and fig3 for paper_idi3 EN/ES")

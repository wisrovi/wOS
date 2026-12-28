#!/usr/bin/env python3
"""Generate EN and ES IEEE figures for paper_idi2 from bench_paper_idi2.json."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

BASE = Path("/home/william.rodriguez/Documents/w_libraries/w_libraries/wOS/papers/IDI/paper_idi2_wprotect_memfd_edge_ai")
data = json.loads((BASE / "evidencias/bench_paper_idi2.json").read_text())["benchmarks_n30"]

plt.rcParams.update({"font.size": 8.5, "axes.grid": True, "grid.alpha": 0.25})


def comma_fmt(x, pos):
    return f"{x:.1f}".replace(".", ",") if x % 1 else f"{int(x)}"


sizes = ["1MB", "8MB", "32MB"]
for lang in ["en", "es"]:
    fig_dir = BASE / lang / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    # Fig 1: p50 latency WENC memfd vs Disk plaintext
    x = range(len(sizes))
    w = 0.34
    fig, ax = plt.subplots(figsize=(4.4, 2.4))
    ax.bar([i - w / 2 for i in x], [data[s]["wenc_memfd_ms"]["p50"] for s in sizes], width=w,
           label="AES-256-GCM + Ed25519 + memfd", color="#6366f1")
    ax.bar([i + w / 2 for i in x], [data[s]["disk_plaintext_ms"]["p50"] for s in sizes], width=w,
           label="Disco /tmp (texto plano)" if lang == "es" else "Plaintext /tmp disk I/O", color="#94a3b8")
    ax.set_xticks(list(x))
    ax.set_xticklabels(sizes)
    ax.set_ylabel("Mediana p50 (ms)" if lang == "es" else "Median p50 Latency (ms)")
    ax.set_title("Carga en RAM (memfd) vs. disco (N=30)" if lang == "es" else "Encrypted RAM (memfd) vs. Disk I/O (N=30)")
    ax.legend(frameon=False, fontsize=7.2)
    if lang == "es":
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(comma_fmt))
    fig.tight_layout()
    fig.savefig(fig_dir / "fig1_memfd_vs_disk_p50.pdf")
    plt.close(fig)

    # Fig 2: 32 MB tail latency comparison (p50, p95, p99)
    metrics = ["p50", "p95", "p99"]
    xm = range(len(metrics))
    fig, ax = plt.subplots(figsize=(4.4, 2.4))
    ax.bar([i - w / 2 for i in xm], [data["32MB"]["wenc_memfd_ms"][m] for m in metrics], width=w,
           label="WENC + memfd (std=1,58 ms)" if lang == "es" else "WENC + memfd (std=1.58 ms)", color="#10b981")
    ax.bar([i + w / 2 for i in xm], [data["32MB"]["disk_plaintext_ms"][m] for m in metrics], width=w,
           label="Disco /tmp (std=18,74 ms)" if lang == "es" else "Disk /tmp (std=18.74 ms)", color="#ef4444")
    ax.set_xticks(list(xm))
    ax.set_xticklabels(metrics)
    ax.set_ylabel("Latencia 32 MB (ms)" if lang == "es" else "32 MB Load Latency (ms)")
    ax.set_title("Colas p50/p95/p99 para carga de 32 MB (N=30)" if lang == "es" else "32 MB Tail Latency: memfd vs. Disk (N=30)")
    ax.legend(frameon=False, fontsize=7.2)
    if lang == "es":
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(comma_fmt))
    fig.tight_layout()
    fig.savefig(fig_dir / "fig2_32mb_tails.pdf")
    plt.close(fig)

    # Fig 3: Throughput scaling (MB/s) across 1, 8, 32 MB
    mbs = [1.0, 8.0, 32.0]
    tp_memfd = [m / (data[s]["wenc_memfd_ms"]["p50"] / 1000.0) for m, s in zip(mbs, sizes)]
    tp_disk = [m / (data[s]["disk_plaintext_ms"]["p50"] / 1000.0) for m, s in zip(mbs, sizes)]
    fig, ax = plt.subplots(figsize=(4.4, 2.4))
    ax.plot(mbs, tp_memfd, "-o", label="WENC + memfd", color="#6366f1", linewidth=2)
    ax.plot(mbs, tp_disk, "--s", label="Disco /tmp" if lang == "es" else "Plaintext /tmp", color="#64748b", linewidth=2)
    ax.set_xlabel("Tamaño de pesos (MB)" if lang == "es" else "Payload Size (MB)")
    ax.set_ylabel("Rendimiento (MB/s)" if lang == "es" else "Throughput (MB/s)")
    ax.set_title("Escalado de rendimiento en memoria (N=30)" if lang == "es" else "In-Memory Decryption Throughput Scaling (N=30)")
    ax.legend(frameon=False)
    if lang == "es":
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(comma_fmt))
    fig.tight_layout()
    fig.savefig(fig_dir / "fig3_throughput_scaling.pdf")
    plt.close(fig)

print("Generated paper_idi2 EN/ES figures")

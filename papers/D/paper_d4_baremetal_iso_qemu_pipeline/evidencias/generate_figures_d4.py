#!/usr/bin/env python3
"""Generate EN and ES IEEE figures for paper_d4 from bench_paper_d4.json."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

BASE = Path("/home/william.rodriguez/Documents/w_libraries/w_libraries/wOS/papers/D/paper_d4_baremetal_iso_qemu_pipeline")
data = json.loads((BASE / "evidencias/bench_paper_d4.json").read_text())

plt.rcParams.update({"font.size": 8.5, "axes.grid": True, "grid.alpha": 0.25})


def comma_fmt(x, pos):
    return f"{x:.1f}".replace(".", ",") if x % 1 else f"{int(x)}"


for lang in ["en", "es"]:
    fig_dir = BASE / lang / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    # Fig 1: Packaging size funnel (Docker export -> core stage -> gzip-1/6/9)
    labels = ["docker\nexport tar", "core stage\n(raw)", "cpio +\ngzip -1", "cpio +\ngzip -6", "cpio +\ngzip -9"]
    vals = [
        data["docker_export"]["tar_mb"],
        data["initramfs_core_stage"]["raw_mb"],
        data["cpio_gzip_n30"]["gzip_1"]["compressed_mb"],
        data["cpio_gzip_n30"]["gzip_6"]["compressed_mb"],
        data["cpio_gzip_n30"]["gzip_9"]["compressed_mb"],
    ]
    fig, ax = plt.subplots(figsize=(4.4, 2.4))
    bars = ax.bar(labels, vals, color=["#64748b", "#0ea5e9", "#10b981", "#f59e0b", "#6366f1"])
    ax.set_ylabel("Tamaño (MB)" if lang == "es" else "Artifact Size (MB)")
    ax.set_title("Reducción de tamaño contenedor a initramfs" if lang == "es" else "Container-to-Initramfs Size Funnel")
    if lang == "es":
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(comma_fmt))
    for b, v in zip(bars, vals):
        txt = f"{v:.1f}".replace(".", ",") if lang == "es" else f"{v:.1f}"
        ax.text(b.get_x() + b.get_width() / 2, v + 3, txt, ha="center", va="bottom", fontsize=7.2)
    ax.set_ylim(0, max(vals) * 1.16)
    fig.tight_layout()
    fig.savefig(fig_dir / "fig1_size_funnel.pdf")
    plt.close(fig)

    # Fig 2: Compression latency p50/p95/p99 across gzip -1, -6, -9
    lvls = ["gzip_1", "gzip_6", "gzip_9"]
    lnames = ["gzip -1", "gzip -6", "gzip -9"]
    x = range(len(lvls))
    w = 0.25
    fig, ax = plt.subplots(figsize=(4.4, 2.4))
    ax.bar([i - w for i in x], [data["cpio_gzip_n30"][k]["latency_ms"]["p50"] / 1000.0 for k in lvls], width=w, label="p50", color="#0ea5e9")
    ax.bar(x, [data["cpio_gzip_n30"][k]["latency_ms"]["p95"] / 1000.0 for k in lvls], width=w, label="p95", color="#f59e0b")
    ax.bar([i + w for i in x], [data["cpio_gzip_n30"][k]["latency_ms"]["p99"] / 1000.0 for k in lvls], width=w, label="p99", color="#ef4444")
    ax.set_xticks(list(x))
    ax.set_xticklabels(lnames)
    ax.set_ylabel("Tiempo empaquetado (s)" if lang == "es" else "Packaging Time (s)")
    ax.set_title("Latencia cpio+gzip por nivel (N=30)" if lang == "es" else "Initramfs cpio+gzip Latency by Level (N=30)")
    ax.legend(frameon=False, ncol=3)
    if lang == "es":
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(comma_fmt))
    fig.tight_layout()
    fig.savefig(fig_dir / "fig2_cpio_latency.pdf")
    plt.close(fig)

    # Fig 3: Pareto tradeoff (Compression ratio vs p50 time)
    fig, ax = plt.subplots(figsize=(4.4, 2.4))
    ts = [data["cpio_gzip_n30"][k]["latency_ms"]["p50"] / 1000.0 for k in lvls]
    rs = [data["cpio_gzip_n30"][k]["ratio"] for k in lvls]
    ax.plot(ts, rs, "-o", color="#10b981", linewidth=2, markersize=6)
    for t, r, lbl in zip(ts, rs, lnames):
        r_txt = f"{r:.2f}x".replace(".", ",") if lang == "es" else f"{r:.2f}x"
        ax.annotate(f"{lbl} ({r_txt})", (t, r), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=7.5)
    ax.set_xlabel("Mediana p50 (s)" if lang == "es" else "Median p50 Time (s)")
    ax.set_ylabel("Ratio compresión" if lang == "es" else "Compression Ratio")
    ax.set_title("Compromiso velocidad vs. ratio en initramfs" if lang == "es" else "Initramfs Compression Speed vs. Ratio Tradeoff")
    ax.set_ylim(min(rs) - 0.05, max(rs) + 0.08)
    ax.set_xlim(0, max(ts) * 1.15)
    if lang == "es":
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(comma_fmt))
        ax.xaxis.set_major_formatter(ticker.FuncFormatter(comma_fmt))
    fig.tight_layout()
    fig.savefig(fig_dir / "fig3_pareto_ratio.pdf")
    plt.close(fig)

print("Generated paper_d4 EN/ES figures")

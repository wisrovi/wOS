#!/usr/bin/env python3
"""Generate EN and ES IEEE figures for paper_d5 from bench_paper_d5.json."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

BASE = Path("/home/william.rodriguez/Documents/w_libraries/w_libraries/wOS/papers/D/paper_d5_cross_compilation_musl_toolchain")
data = json.loads((BASE / "evidencias/bench_paper_d5.json").read_text())

plt.rcParams.update({"font.size": 8.5, "axes.grid": True, "grid.alpha": 0.25})


def comma_fmt(x, pos):
    return f"{x:.1f}".replace(".", ",") if x % 1 else f"{int(x)}"


for lang in ["en", "es"]:
    fig_dir = BASE / lang / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    # Fig 1: Container image sizes (MB)
    imgs = data["images"]
    labels = ["alpine:3.21", "wos-lite", "wos-python3.15", "wos-desktop"]
    vals = [imgs["alpine:3.21"]["size_mb"], imgs["wisrovi/wos:v0.1.0-lite"]["size_mb"],
            imgs["wisrovi/wos:v0.1.0-python3.15"]["size_mb"], imgs["wisrovi/wos:v0.1.0-desktop"]["size_mb"]]
    fig, ax = plt.subplots(figsize=(4.4, 2.4))
    bars = ax.bar(labels, vals, color=["#64748b", "#0ea5e9", "#6366f1", "#f97316"])
    ax.set_ylabel("Tamaño (MB)" if lang == "es" else "Image Size (MB)")
    ax.set_title("Tamaño de imágenes FROM scratch vs. Alpine" if lang == "es" else "FROM scratch Image Footprint vs. Alpine")
    if lang == "es":
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(comma_fmt))
    for b, v in zip(bars, vals):
        txt = f"{v:.2f}".replace(".", ",") if lang == "es" else f"{v:.2f}"
        ax.text(b.get_x() + b.get_width() / 2, v + 15, txt, ha="center", va="bottom", fontsize=7.5)
    ax.set_ylim(0, max(vals) * 1.16)
    fig.tight_layout()
    fig.savefig(fig_dir / "fig1_image_footprints.pdf")
    plt.close(fig)

    # Fig 2: Cold container boot p50/p95/p99
    cb = data["cold_boot_ms_n30"]
    c_labels = ["alpine:3.21", "wos-lite", "wos-python3.15"]
    keys = ["alpine_3_21_sh", "wos_lite_sh", "wos_python_sh"]
    x = range(len(keys))
    w = 0.25
    fig, ax = plt.subplots(figsize=(4.4, 2.4))
    ax.bar([i - w for i in x], [cb[k]["p50"] for k in keys], width=w, label="p50", color="#0ea5e9")
    ax.bar(x, [cb[k]["p95"] for k in keys], width=w, label="p95", color="#f59e0b")
    ax.bar([i + w for i in x], [cb[k]["p99"] for k in keys], width=w, label="p99", color="#ef4444")
    ax.set_xticks(list(x))
    ax.set_xticklabels(c_labels)
    ax.set_ylabel("Latencia arranque en frío (ms)" if lang == "es" else "Cold Boot Latency (ms)")
    ax.set_title("Arranque en frío de contenedores (N=30)" if lang == "es" else "Container Cold-Boot Latency (N=30)")
    ax.legend(frameon=False, ncol=3, loc="upper left")
    if lang == "es":
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(comma_fmt))
    fig.tight_layout()
    fig.savefig(fig_dir / "fig2_cold_boot_tails.pdf")
    plt.close(fig)

    # Fig 3: Native Rust release binary sizes (KB)
    bins = data["release_binaries"]
    b_names = ["wos-browser", "wos-init", "wos-pkg", "wos-cli", "wos-tui", "wos-desktop"]
    b_vals = [bins[b]["size_kb"] for b in b_names]
    fig, ax = plt.subplots(figsize=(4.4, 2.4))
    bars = ax.barh(b_names, b_vals, color="#10b981")
    ax.set_xlabel("Tamaño binario release (KB)" if lang == "es" else "Release Binary Size (KB)")
    ax.set_title("Binarios nativos Rust en wOS" if lang == "es" else "Native Rust Release Binaries in wOS")
    if lang == "es":
        ax.xaxis.set_major_formatter(ticker.FuncFormatter(comma_fmt))
    for b, v in zip(bars, b_vals):
        txt = f"{v:.1f}".replace(".", ",") if lang == "es" else f"{v:.1f}"
        ax.text(v + 30, b.get_y() + b.get_height() / 2, txt, va="center", fontsize=7.5)
    ax.set_xlim(0, max(b_vals) * 1.18)
    fig.tight_layout()
    fig.savefig(fig_dir / "fig3_rust_binaries.pdf")
    plt.close(fig)

print("Generated paper_d5 EN/ES figures")

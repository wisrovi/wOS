#!/usr/bin/env python3
"""Generate 3 vector PDF figures for paper_idi1 directly from evidencias/bench_paper_idi1.json."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BASE = Path(__file__).resolve().parent
DATA = json.loads((BASE / "evidencias" / "bench_paper_idi1.json").read_text(encoding="utf-8"))

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.8,
})


def make_fig1_arch(out_path: Path, lang: str) -> None:
    fig, ax = plt.subplots(figsize=(5.2, 2.5))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5)
    ax.axis("off")

    boxes = (
        [
            (0.3, 3.6, 9.4, 1.0, "#0f172a", "#38bdf8", "Host Linux Kernel (/sys, /proc, /dev, nvidia-smi)"),
            (0.3, 2.2, 4.4, 1.0, "#1e293b", "#f97316", "wos-hw (Rust, 8 sysfs modules)\npci, usb, serial, gpu, audio, net, block"),
            (5.3, 2.2, 4.4, 1.0, "#1e293b", "#a855f7", "wos-sys (PyO3 / maturin)\nZero-Copy Bridge to Python 3.15.3"),
            (0.3, 0.5, 9.4, 1.1, "#0f172a", "#10b981", "wos-mcp (JSON-RPC 2.0 stdio) + profiles/*.toml\nwos_system_status | wos_scan_hardware | wos_check_project"),
        ]
        if lang == "en"
        else [
            (0.3, 3.6, 9.4, 1.0, "#0f172a", "#38bdf8", "Kernel Linux Host (/sys, /proc, /dev, nvidia-smi)"),
            (0.3, 2.2, 4.4, 1.0, "#1e293b", "#f97316", "wos-hw (Rust, 8 módulos sysfs)\npci, usb, serial, gpu, audio, net, block"),
            (5.3, 2.2, 4.4, 1.0, "#1e293b", "#a855f7", "wos-sys (PyO3 / maturin)\nPuente Zero-Copy hacia Python 3.15.3"),
            (0.3, 0.5, 9.4, 1.1, "#0f172a", "#10b981", "wos-mcp (JSON-RPC 2.0 stdio) + profiles/*.toml\nwos_system_status | wos_scan_hardware | wos_check_project"),
        ]
    )

    for x, y, w, h, fc, ec, txt in boxes:
        patch = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.12", facecolor=fc, edgecolor=ec, linewidth=1.6)
        ax.add_patch(patch)
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", color="#f8fafc", fontsize=7.6, fontweight="bold")

    arrow_kw = dict(arrowstyle="-|>", color="#94a3b8", lw=1.4)
    ax.annotate("", xy=(2.5, 3.25), xytext=(2.5, 3.55), arrowprops=arrow_kw)
    ax.annotate("", xy=(5.25, 2.7), xytext=(4.75, 2.7), arrowprops=arrow_kw)
    ax.annotate("", xy=(7.5, 1.65), xytext=(7.5, 2.15), arrowprops=arrow_kw)

    fig.tight_layout(pad=0.3)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig2_latency(out_path: Path, lang: str) -> None:
    pyo3 = DATA["container_pyo3_and_mcp"]["pyo3_wos_sys"]
    mcp_scan = DATA["container_pyo3_and_mcp"]["mcp_wos_scan_hardware"]
    mcp_chk = DATA["container_pyo3_and_mcp"]["mcp_wos_check_project"]
    cli = DATA["rust_wos_hw_cli"]["stats"]
    sub = DATA["baseline_subprocess"]["stats"]

    labels = (
        ["PyO3\nwos_sys", "MCP\nscan_hw", "MCP\ncheck_proj", "Rust CLI\nwos-cli", "Baseline\nsubprocess"]
        if lang == "en"
        else ["PyO3\nwos_sys", "MCP\nscan_hw", "MCP\ncheck_proj", "CLI Rust\nwos-cli", "Baseline\nsubprocess"]
    )
    p50s = [pyo3["p50_ms"], mcp_scan["p50_ms"], mcp_chk["p50_ms"], cli["p50_ms"], sub["p50_ms"]]
    p95s = [pyo3["p95_ms"], mcp_scan["p95_ms"], mcp_chk["p95_ms"], cli["p95_ms"], sub["p95_ms"]]

    x = range(len(labels))
    w = 0.36
    fig, ax = plt.subplots(figsize=(5.2, 2.6))
    b1 = ax.bar([i - w / 2 for i in x], p50s, width=w, label="p50 (ms)", color="#0284c7")
    b2 = ax.bar([i + w / 2 for i in x], p95s, width=w, label="p95 (ms)", color="#f97316")

    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 0.5, f"{h:.1f}", ha="center", va="bottom", fontsize=6.8)

    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=7.5)
    ax.set_ylabel("Latency (ms)" if lang == "en" else "Latencia (ms)")
    ax.set_title("Hardware Discovery Latency (N=30 runs)" if lang == "en" else "Latencia de Descubrimiento Hardware (N=30)")
    ax.set_ylim(0, max(p95s) * 1.18)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=False, fontsize=7.5)

    fig.tight_layout(pad=0.4)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig3_concurrency(out_path: Path, lang: str) -> None:
    conc = DATA["concurrency_wos_cli"]
    levels = [1, 5, 10, 25]
    rps = [conc[str(c)]["throughput_rps"] for c in levels]
    p50 = [conc[str(c)]["latency"]["p50_ms"] for c in levels]
    p99 = [conc[str(c)]["latency"]["p99_ms"] for c in levels]

    fig, ax1 = plt.subplots(figsize=(5.2, 2.5))
    ax1.plot(levels, rps, marker="o", color="#10b981", lw=2.0, label="Throughput (req/s)" if lang == "en" else "Rendimiento (req/s)")
    ax1.set_xlabel("Concurrent Workers" if lang == "en" else "Trabajadores Concurrentes")
    ax1.set_ylabel("Throughput (req/s)" if lang == "en" else "Rendimiento (req/s)", color="#059669")
    ax1.tick_params(axis="y", labelcolor="#059669")
    ax1.set_xticks(levels)
    ax1.grid(True, linestyle="--", alpha=0.3)

    ax2 = ax1.twinx()
    ax2.plot(levels, p50, marker="s", linestyle="--", color="#0284c7", lw=1.6, label="p50 (ms)")
    ax2.plot(levels, p99, marker="^", linestyle=":", color="#ef4444", lw=1.6, label="p99 (ms)")
    ax2.set_ylabel("Latency (ms)" if lang == "en" else "Latencia (ms)", color="#dc2626")
    ax2.tick_params(axis="y", labelcolor="#dc2626")

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=False, fontsize=7.2)
    ax1.set_title("wos-cli Concurrent Scaling (1 to 25 Workers)" if lang == "en" else "Escalado Concurrente de wos-cli (1 a 25 hilos)")

    fig.tight_layout(pad=0.4)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    for lang in ("en", "es"):
        fig_dir = BASE / lang / "figures"
        fig_dir.mkdir(parents=True, exist_ok=True)
        make_fig1_arch(fig_dir / "fig1_architecture.pdf", lang)
        make_fig2_latency(fig_dir / "fig2_latency_comparison.pdf", lang)
        make_fig3_concurrency(fig_dir / "fig3_concurrency_scaling.pdf", lang)
    print("[generate_figures_idi1] Generated EN and ES PDF figures.")


if __name__ == "__main__":
    main()

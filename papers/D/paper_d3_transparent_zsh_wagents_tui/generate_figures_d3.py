#!/usr/bin/env python3
"""Generate 3 vector PDF figures for paper_d3 directly from evidencias/bench_paper_d3.json."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent
DATA = json.loads((BASE / "evidencias" / "bench_paper_d3.json").read_text(encoding="utf-8"))

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.8,
})


def make_fig1_tools(out_path: Path, lang: str) -> None:
    tc = DATA["tool_comparisons"]
    keys = ["list_dir", "read_file", "regex_search", "disk_free", "disk_usage"]
    labels = ["eza vs ls", "bat vs cat", "rg vs grep", "duf vs df", "dust vs du"]
    wos_p50 = [tc[k]["wos_lite_musl"]["p50_ms"] for k in keys]
    gnu_p50 = [tc[k]["ubuntu_gnu"]["p50_ms"] for k in keys]

    x = range(len(keys))
    w = 0.36
    fig, ax = plt.subplots(figsize=(5.2, 2.5))
    b1 = ax.bar([i - w / 2 for i in x], wos_p50, width=w, label="wOS Lite (musl Rust/Go)", color="#f97316")
    b2 = ax.bar([i + w / 2 for i in x], gnu_p50, width=w, label="Ubuntu 24.04 (GNU)", color="#0284c7")

    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 1.0, f"{h:.1f}", ha="center", va="bottom", fontsize=6.5)

    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=7.5)
    ax.set_ylabel("p50 Latency (ms)" if lang == "en" else "Latencia p50 (ms)")
    ax.set_title("Transparent Alias Parity: wOS musl vs. Ubuntu GNU (N=30)" if lang == "en" else "Paridad de Alias: wOS musl vs. Ubuntu GNU (N=30)")
    ax.set_ylim(0, max(wos_p50 + gnu_p50) * 1.2)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=False, fontsize=7.3)

    fig.tight_layout(pad=0.4)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig2_p95(out_path: Path, lang: str) -> None:
    tc = DATA["tool_comparisons"]
    keys = ["list_dir", "read_file", "regex_search", "disk_free", "disk_usage"]
    labels = ["eza/ls", "bat/cat", "rg/grep", "duf/df", "dust/du"]
    wos_p95 = [tc[k]["wos_lite_musl"]["p95_ms"] for k in keys]
    gnu_p95 = [tc[k]["ubuntu_gnu"]["p95_ms"] for k in keys]

    x = range(len(keys))
    w = 0.36
    fig, ax = plt.subplots(figsize=(5.2, 2.45))
    ax.bar([i - w / 2 for i in x], wos_p95, width=w, label="wOS Lite p95", color="#10b981")
    ax.bar([i + w / 2 for i in x], gnu_p95, width=w, label="Ubuntu GNU p95", color="#64748b")

    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=7.5)
    ax.set_ylabel("p95 Tail Latency (ms)" if lang == "en" else "Latencia Cola p95 (ms)")
    ax.set_title("p95 Tail Latency Across Static musl & GNU Tools (N=30)" if lang == "en" else "Latencia de Cola p95 en Herramientas musl y GNU (N=30)")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=False, fontsize=7.3)

    fig.tight_layout(pad=0.4)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig3_zsh_screen(out_path: Path) -> None:
    from PIL import Image
    img_path = BASE.parents[2] / "media" / "02_terminal_zsh_and_checks.png"
    img = Image.open(img_path).convert("RGB")
    img.save(out_path, "PDF", resolution=150.0)


def main() -> None:
    for lang in ("en", "es"):
        fig_dir = BASE / lang / "figures"
        fig_dir.mkdir(parents=True, exist_ok=True)
        make_fig1_tools(fig_dir / "fig1_tools_p50.pdf", lang)
        make_fig2_p95(fig_dir / "fig2_tools_p95.pdf", lang)
        make_fig3_zsh_screen(fig_dir / "fig3_zsh_live.pdf")
    print("[generate_figures_d3] Generated EN and ES PDF figures.")


if __name__ == "__main__":
    main()

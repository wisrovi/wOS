#!/usr/bin/env python3
"""Generate 3 vector PDF figures for paper_id2 directly from evidencias/bench_paper_id2.json."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BASE = Path(__file__).resolve().parent
DATA = json.loads((BASE / "evidencias" / "bench_paper_id2.json").read_text(encoding="utf-8"))

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.8,
})


def make_fig1_arch(out_path: Path, lang: str) -> None:
    fig, ax = plt.subplots(figsize=(5.2, 2.45))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5)
    ax.axis("off")

    boxes = (
        [
            (0.3, 3.6, 9.4, 1.0, "#0f172a", "#38bdf8", "URL Input -> validate_url() [http/https only] -> upgrade_https()"),
            (0.3, 2.1, 4.4, 1.0, "#1e293b", "#f97316", "fetch_page() (Rust TLS)\n/etc/ssl/certs/ca-certificates.crt"),
            (5.3, 2.1, 4.4, 1.0, "#1e293b", "#a855f7", "apply_brave_shields()\nScript Strip + ShieldsReport"),
            (0.3, 0.4, 9.4, 1.1, "#0f172a", "#10b981", "Dual Output Targets (564 KB Static Rust Binary)\nparse_html() -> wos-tui / CLI   |   Iframe -> wos-desktop (:8899)"),
        ]
        if lang == "en"
        else [
            (0.3, 3.6, 9.4, 1.0, "#0f172a", "#38bdf8", "Entrada URL -> validate_url() [solo http/https] -> upgrade_https()"),
            (0.3, 2.1, 4.4, 1.0, "#1e293b", "#f97316", "fetch_page() (TLS en Rust)\n/etc/ssl/certs/ca-certificates.crt"),
            (5.3, 2.1, 4.4, 1.0, "#1e293b", "#a855f7", "apply_brave_shields()\nLimpieza Scripts + ShieldsReport"),
            (0.3, 0.4, 9.4, 1.1, "#0f172a", "#10b981", "Salida Dual (Binario Rust Estático 564 KB)\nparse_html() -> wos-tui / CLI   |   Iframe -> wos-desktop (:8899)"),
        ]
    )

    for x, y, w, h, fc, ec, txt in boxes:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.12", facecolor=fc, edgecolor=ec, linewidth=1.6))
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", color="#f8fafc", fontsize=7.3, fontweight="bold")

    kw = dict(arrowstyle="-|>", color="#94a3b8", lw=1.4)
    ax.annotate("", xy=(2.5, 3.2), xytext=(2.5, 3.55), arrowprops=kw)
    ax.annotate("", xy=(5.25, 2.6), xytext=(4.75, 2.6), arrowprops=kw)
    ax.annotate("", xy=(7.5, 1.55), xytext=(7.5, 2.05), arrowprops=kw)

    fig.tight_layout(pad=0.3)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig2_latency(out_path: Path, lang: str) -> None:
    r = DATA["wos_browser_local_fetch"]
    p = DATA["baseline_python_htmlparser"]

    metrics = ["min", "p50", "mean", "p95", "p99"]
    r_vals = [r[f"{m}_ms"] for m in metrics]
    p_vals = [p[f"{m}_ms"] for m in metrics]

    x = range(len(metrics))
    w = 0.36
    fig, ax = plt.subplots(figsize=(5.2, 2.5))
    b1 = ax.bar([i - w / 2 for i in x], r_vals, width=w, label="wos-browser (Rust)", color="#0284c7")
    b2 = ax.bar([i + w / 2 for i in x], p_vals, width=w, label="Python urllib+HTMLParser", color="#f97316")

    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 2.0, f"{h:.1f}", ha="center", va="bottom", fontsize=6.5)

    ax.set_xticks(list(x))
    ax.set_xticklabels(metrics, fontsize=7.5)
    ax.set_ylabel("Latency (ms)" if lang == "en" else "Latencia (ms)")
    ax.set_title("Fetch & Parse Latency on 122 KB wOS Portal (N=30)" if lang == "en" else "Latencia Fetch & Parse sobre Portal wOS 122 KB (N=30)")
    ax.set_ylim(0, max(p_vals) * 1.18)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=False, fontsize=7.3)

    fig.tight_layout(pad=0.4)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig3_screenshot(out_path: Path) -> None:
    from PIL import Image
    img_path = BASE.parents[2] / "media" / "annotated" / "02_browser_annotated.png"
    img = Image.open(img_path).convert("RGB")
    img.save(out_path, "PDF", resolution=150.0)


def main() -> None:
    for lang in ("en", "es"):
        fig_dir = BASE / lang / "figures"
        fig_dir.mkdir(parents=True, exist_ok=True)
        make_fig1_arch(fig_dir / "fig1_architecture.pdf", lang)
        make_fig2_latency(fig_dir / "fig2_latency.pdf", lang)
        make_fig3_screenshot(fig_dir / "fig3_browser_live.pdf")
    print("[generate_figures_id2] Generated EN and ES PDF figures.")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Generate 3 vector PDF figures for paper_id5 from evidencias/bench_paper_id5.json."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent
DATA = json.loads((BASE / "evidencias" / "bench_paper_id5.json").read_text(encoding="utf-8"))

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.8,
})


def make_fig1_subsystems(out_path: Path, lang: str) -> None:
    labels = ["calc.rs\n(POST)", "notes\n(READ)", "notes\n(WRITE)", "net.rs\n(GET)", "Python\neval()"]
    p50s = [
        DATA["calc_rust_api"]["latency"]["p50_ms"],
        DATA["notes_read_api"]["p50_ms"],
        DATA["notes_write_api"]["p50_ms"],
        DATA["net_status_api"]["latency"]["p50_ms"],
        DATA["calc_python_subprocess_baseline"]["p50_ms"],
    ]
    colors = ["#10b981", "#0284c7", "#0284c7", "#f97316", "#64748b"]
    fig, ax = plt.subplots(figsize=(5.2, 2.5))
    bars = ax.bar(range(len(labels)), p50s, color=colors, width=0.55)
    for b in bars:
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h + 1.0, f"{h:.2f}", ha="center", va="bottom", fontsize=6.7)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, fontsize=7.3)
    ax.set_ylabel("p50 Latency (ms)" if lang == "en" else "Latencia p50 (ms)")
    ax.set_title("Rust Subsystems vs. Python Baseline (N=30)" if lang == "en" else "Subsistemas Rust vs. Baseline Python (N=30)")
    ax.set_ylim(0, max(p50s) * 1.2)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    fig.tight_layout(pad=0.4)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig2_tails(out_path: Path, lang: str) -> None:
    keys = ["calc_rust", "notes_read", "notes_write"]
    labels = ["calc.rs", "notes read", "notes write"]
    p50s = [
        DATA["calc_rust_api"]["latency"]["p50_ms"],
        DATA["notes_read_api"]["p50_ms"],
        DATA["notes_write_api"]["p50_ms"],
    ]
    p95s = [
        DATA["calc_rust_api"]["latency"]["p95_ms"],
        DATA["notes_read_api"]["p95_ms"],
        DATA["notes_write_api"]["p95_ms"],
    ]
    p99s = [
        DATA["calc_rust_api"]["latency"]["p99_ms"],
        DATA["notes_read_api"]["p99_ms"],
        DATA["notes_write_api"]["p99_ms"],
    ]
    x = range(len(keys))
    w = 0.25
    fig, ax = plt.subplots(figsize=(5.2, 2.45))
    ax.bar([i - w for i in x], p50s, width=w, label="p50 (ms)", color="#10b981")
    ax.bar(list(x), p95s, width=w, label="p95 (ms)", color="#0284c7")
    ax.bar([i + w for i in x], p99s, width=w, label="p99 (ms)", color="#f97316")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=7.5)
    ax.set_ylabel("Latency (ms)" if lang == "en" else "Latencia (ms)")
    ax.set_title("Sub-Millisecond In-Process Tail Distribution (N=30)" if lang == "en" else "Distribución de Cola Sub-Milisegundo (N=30)")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=False, fontsize=7.3)
    fig.tight_layout(pad=0.4)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig3_calc_notes_live(out_path: Path) -> None:
    from PIL import Image
    img_path = BASE.parents[2] / "media" / "05_calculator_and_notes.png"
    img = Image.open(img_path).convert("RGB")
    img.save(out_path, "PDF", resolution=150.0)


def main() -> None:
    for lang in ("en", "es"):
        fig_dir = BASE / lang / "figures"
        fig_dir.mkdir(parents=True, exist_ok=True)
        make_fig1_subsystems(fig_dir / "fig1_subsystems_p50.pdf", lang)
        make_fig2_tails(fig_dir / "fig2_subsystems_tails.pdf", lang)
        make_fig3_calc_notes_live(fig_dir / "fig3_calc_notes_live.pdf")
    print("[generate_figures_id5] Generated EN and ES PDF figures.")


if __name__ == "__main__":
    main()

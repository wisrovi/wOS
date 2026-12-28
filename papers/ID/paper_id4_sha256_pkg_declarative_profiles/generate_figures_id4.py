#!/usr/bin/env python3
"""Generate 3 vector PDF figures for paper_id4 directly from evidencias/bench_paper_id4.json."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent
DATA = json.loads((BASE / "evidencias" / "bench_paper_id4.json").read_text(encoding="utf-8"))

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.8,
})


def make_fig1_sha(out_path: Path, lang: str) -> None:
    sha = DATA["sha256_binary_verification"]
    names = ["wos-pkg", "wos-cli", "wos-tui", "wos-desktop"]
    sizes_kb = [sha[n]["bytes"] / 1024.0 for n in names]
    p50s = [sha[n]["latency"]["p50_ms"] for n in names]
    p95s = [sha[n]["latency"]["p95_ms"] for n in names]

    fig, ax = plt.subplots(figsize=(5.2, 2.5))
    ax.plot(sizes_kb, p50s, marker="o", color="#0284c7", lw=2.0, label="p50 (ms)")
    ax.plot(sizes_kb, p95s, marker="s", linestyle="--", color="#f97316", lw=1.6, label="p95 (ms)")
    for x, y, n in zip(sizes_kb, p50s, names):
        ax.annotate(f"{n}\n({y:.2f} ms)", (x, y), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=6.6)

    ax.set_xlabel("Binary Size (KiB)" if lang == "en" else "Tamaño del Binario (KiB)")
    ax.set_ylabel("SHA-256 Digest Time (ms)" if lang == "en" else "Tiempo SHA-256 (ms)")
    ax.set_title("SHA-256 Verification Scaling Across wOS Binaries (N=30)" if lang == "en" else "Escalado de Verificación SHA-256 en Binarios wOS (N=30)")
    ax.set_ylim(0, max(p95s) * 1.25)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(frameon=False, fontsize=7.3)

    fig.tight_layout(pad=0.4)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig2_profiles(out_path: Path, lang: str) -> None:
    profs = DATA["toml_profile_validation"]
    names = list(profs.keys())
    p50s = [profs[n]["p50_ms"] * 1000.0 for n in names]  # convert ms -> us
    colors = ["#10b981" if profs[n]["ready"] else "#ef4444" for n in names]

    fig, ax = plt.subplots(figsize=(5.2, 2.45))
    bars = ax.bar(range(len(names)), p50s, color=colors, width=0.52)
    for b, n in zip(bars, names):
        h = b.get_height()
        st = "READY" if profs[n]["ready"] else "GATED"
        ax.text(b.get_x() + b.get_width() / 2, h + 0.04, f"{h:.1f} us\n({st})", ha="center", va="bottom", fontsize=6.5)

    ax.set_xticks(range(len(names)))
    ax.set_xticklabels([n.replace("-", "\n") for n in names], fontsize=7.0)
    ax.set_ylabel("Validation p50 (us)" if lang == "en" else "Validación p50 (us)")
    ax.set_title("TOML Profile Hardware Gate Latency (N=30, Container)" if lang == "en" else "Latencia de Compuerta Hardware TOML (N=30, Contenedor)")
    ax.set_ylim(0, max(p50s) * 1.45)
    ax.grid(axis="y", linestyle="--", alpha=0.35)

    fig.tight_layout(pad=0.4)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig3_store_live(out_path: Path) -> None:
    from PIL import Image
    img_path = BASE.parents[2] / "media" / "annotated" / "03_pkg_store_annotated.png"
    img = Image.open(img_path).convert("RGB")
    img.save(out_path, "PDF", resolution=150.0)


def main() -> None:
    for lang in ("en", "es"):
        fig_dir = BASE / lang / "figures"
        fig_dir.mkdir(parents=True, exist_ok=True)
        make_fig1_sha(fig_dir / "fig1_sha256_scaling.pdf", lang)
        make_fig2_profiles(fig_dir / "fig2_profile_gates.pdf", lang)
        make_fig3_store_live(fig_dir / "fig3_pkg_store_live.pdf")
    print("[generate_figures_id4] Generated EN and ES PDF figures.")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Generate 3 vector PDF figures for paper_id1 directly from evidencias/bench_paper_id1.json."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BASE = Path(__file__).resolve().parent
DATA = json.loads((BASE / "evidencias" / "bench_paper_id1.json").read_text(encoding="utf-8"))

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
            (0.3, 3.6, 9.4, 1.0, "#0f172a", "#38bdf8", "Browser Client (:8899) — Vanilla JS + xterm.js + X-WOS-Token"),
            (0.3, 2.1, 4.4, 1.0, "#1e293b", "#f97316", "CSRF & Path Guard (main.rs)\nX-WOS-Token + resolve_safe_path"),
            (5.3, 2.1, 4.4, 1.0, "#1e293b", "#a855f7", "PTY WebSocket (pty.rs)\nGET /ws/terminal <-> /bin/sh"),
            (0.3, 0.4, 9.4, 1.1, "#0f172a", "#10b981", "Embedded Assets (1.84 MiB bin) + Rust Modules\ncalc.rs | files.rs | net.rs | wos-hw | wos-browser"),
        ]
        if lang == "en"
        else [
            (0.3, 3.6, 9.4, 1.0, "#0f172a", "#38bdf8", "Cliente Navegador (:8899) — JS Vanilla + xterm.js + X-WOS-Token"),
            (0.3, 2.1, 4.4, 1.0, "#1e293b", "#f97316", "Guardia CSRF y Rutas (main.rs)\nX-WOS-Token + resolve_safe_path"),
            (5.3, 2.1, 4.4, 1.0, "#1e293b", "#a855f7", "PTY WebSocket (pty.rs)\nGET /ws/terminal <-> /bin/sh"),
            (0.3, 0.4, 9.4, 1.1, "#0f172a", "#10b981", "Assets Embebidos (binario 1,84 MiB) + Módulos Rust\ncalc.rs | files.rs | net.rs | wos-hw | wos-browser"),
        ]
    )

    for x, y, w, h, fc, ec, txt in boxes:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.12", facecolor=fc, edgecolor=ec, linewidth=1.6))
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", color="#f8fafc", fontsize=7.4, fontweight="bold")

    kw = dict(arrowstyle="-|>", color="#94a3b8", lw=1.4)
    ax.annotate("", xy=(2.5, 3.2), xytext=(2.5, 3.55), arrowprops=kw)
    ax.annotate("", xy=(7.5, 3.2), xytext=(7.5, 3.55), arrowprops=kw)
    ax.annotate("", xy=(2.5, 1.55), xytext=(2.5, 2.05), arrowprops=kw)
    ax.annotate("", xy=(7.5, 1.55), xytext=(7.5, 2.05), arrowprops=kw)

    fig.tight_layout(pad=0.3)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig2_endpoints(out_path: Path, lang: str) -> None:
    eps = DATA["endpoints"]
    keys = ["post_api_calc_valid", "post_api_calc_no_csrf", "get_traversal_blocked", "get_index_html", "get_api_hardware", "get_api_status"]
    labels = ["POST calc\n(200)", "POST no-CSRF\n(403)", "GET /etc/passwd\n(403)", "GET /\n(200)", "GET hw\n(200)", "GET status\n(200 Py)"]
    p50s = [eps[k]["latency"]["p50_ms"] for k in keys]

    fig, ax = plt.subplots(figsize=(5.2, 2.5))
    colors = ["#10b981", "#ef4444", "#ef4444", "#0284c7", "#f97316", "#a855f7"]
    bars = ax.bar(range(len(keys)), p50s, color=colors, width=0.55)
    for b in bars:
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h + 0.8, f"{h:.2f}", ha="center", va="bottom", fontsize=6.8)

    ax.set_xticks(range(len(keys)))
    ax.set_xticklabels(labels, fontsize=7.0)
    ax.set_ylabel("p50 Latency (ms)" if lang == "en" else "Latencia p50 (ms)")
    ax.set_title("Pure-Rust Endpoints (<0.4 ms) vs. Python Bridge (N=30)" if lang == "en" else "Endpoints Rust Puros (<0,4 ms) vs. Puente Python (N=30)")
    ax.set_ylim(0, max(p50s) * 1.18)
    ax.grid(axis="y", linestyle="--", alpha=0.35)

    fig.tight_layout(pad=0.4)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig3_conc(out_path: Path, lang: str) -> None:
    conc = DATA["concurrency_post_calc"]
    levels = [1, 5, 10, 25]
    rps = [conc[str(c)]["throughput_rps"] for c in levels]
    p50 = [conc[str(c)]["latency"]["p50_ms"] for c in levels]
    p99 = [conc[str(c)]["latency"]["p99_ms"] for c in levels]

    fig, ax1 = plt.subplots(figsize=(5.2, 2.45))
    ax1.plot(levels, rps, marker="o", color="#10b981", lw=2.0, label="Throughput (req/s)" if lang == "en" else "Rendimiento (req/s)")
    ax1.set_xlabel("Concurrent HTTP Clients" if lang == "en" else "Clientes HTTP Concurrentes")
    ax1.set_ylabel("Throughput (req/s)" if lang == "en" else "Rendimiento (req/s)", color="#059669")
    ax1.tick_params(axis="y", labelcolor="#059669")
    ax1.set_xticks(levels)
    ax1.grid(True, linestyle="--", alpha=0.3)

    ax2 = ax1.twinx()
    ax2.plot(levels, p50, marker="s", linestyle="--", color="#0284c7", lw=1.6, label="p50 (ms)")
    ax2.plot(levels, p99, marker="^", linestyle=":", color="#ef4444", lw=1.6, label="p99 (ms)")
    ax2.set_ylabel("Latency (ms)" if lang == "en" else "Latencia (ms)", color="#dc2626")
    ax2.tick_params(axis="y", labelcolor="#dc2626")

    l1, lb1 = ax1.get_legend_handles_labels()
    l2, lb2 = ax2.get_legend_handles_labels()
    ax1.legend(l1 + l2, lb1 + lb2, loc="upper left", frameon=False, fontsize=7.2)
    ax1.set_title("wos-desktop Concurrent Scaling (/api/calc)" if lang == "en" else "Escalado Concurrente de wos-desktop (/api/calc)")

    fig.tight_layout(pad=0.4)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig4_terminal(out_path: Path) -> None:
    from PIL import Image
    img_path = BASE.parents[2] / "media" / "annotated" / "04_terminal_and_hw_annotated.png"
    img = Image.open(img_path).convert("RGB")
    img.save(out_path, "PDF", resolution=150.0)


def main() -> None:
    for lang in ("en", "es"):
        fig_dir = BASE / lang / "figures"
        fig_dir.mkdir(parents=True, exist_ok=True)
        make_fig1_arch(fig_dir / "fig1_architecture.pdf", lang)
        make_fig2_endpoints(fig_dir / "fig2_endpoints.pdf", lang)
        make_fig3_conc(fig_dir / "fig3_concurrency.pdf", lang)
        make_fig4_terminal(fig_dir / "fig4_terminal_live.pdf")
    print("[generate_figures_id1] Generated EN and ES PDF figures.")


if __name__ == "__main__":
    main()

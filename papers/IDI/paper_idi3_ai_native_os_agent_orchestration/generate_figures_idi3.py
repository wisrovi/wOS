#!/usr/bin/env python3
"""Generate 3 vector PDF figures for paper_idi3 from evidencias/bench_paper_idi3.json."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BASE = Path(__file__).resolve().parent
DATA = json.loads((BASE / "evidencias" / "bench_paper_idi3.json").read_text(encoding="utf-8"))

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
            (0.3, 3.6, 9.4, 1.0, "#0f172a", "#38bdf8", "LLM Agent (Claude / Cursor / Antigravity) + 21 Operational Skills (31.1 KB)"),
            (0.3, 2.1, 4.4, 1.0, "#1e293b", "#f97316", "wos-mcp (JSON-RPC 2.0 stdio)\ninitialize | tools/list | tools/call"),
            (5.3, 2.1, 4.4, 1.0, "#1e293b", "#a855f7", "5 TOML Contracts (profiles/)\nvalidate_profile_hardware()"),
            (0.3, 0.4, 9.4, 1.1, "#0f172a", "#10b981", "wos_sys (PyO3) -> wos-hw (Rust) -> Host /sys, /proc, nvidia-smi"),
        ]
        if lang == "en"
        else [
            (0.3, 3.6, 9.4, 1.0, "#0f172a", "#38bdf8", "Agente LLM (Claude / Cursor / Antigravity) + 21 Skills Operativas (31,1 KB)"),
            (0.3, 2.1, 4.4, 1.0, "#1e293b", "#f97316", "wos-mcp (JSON-RPC 2.0 stdio)\ninitialize | tools/list | tools/call"),
            (5.3, 2.1, 4.4, 1.0, "#1e293b", "#a855f7", "5 Contratos TOML (profiles/)\nvalidate_profile_hardware()"),
            (0.3, 0.4, 9.4, 1.1, "#0f172a", "#10b981", "wos_sys (PyO3) -> wos-hw (Rust) -> Host /sys, /proc, nvidia-smi"),
        ]
    )

    for x, y, w, h, fc, ec, txt in boxes:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.12", facecolor=fc, edgecolor=ec, linewidth=1.6))
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", color="#f8fafc", fontsize=7.2, fontweight="bold")

    kw = dict(arrowstyle="-|>", color="#94a3b8", lw=1.4)
    ax.annotate("", xy=(2.5, 3.2), xytext=(2.5, 3.55), arrowprops=kw)
    ax.annotate("", xy=(5.25, 2.6), xytext=(4.75, 2.6), arrowprops=kw)
    ax.annotate("", xy=(5.0, 1.55), xytext=(5.0, 2.05), arrowprops=kw)

    fig.tight_layout(pad=0.3)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig2_stdio(out_path: Path, lang: str) -> None:
    sess = DATA["mcp_stdio_session"]
    labels = ["initialize", "tools/list", "wos_scan_hw", "wos_status", "check_proj\n(avg 5)"]
    avg_prof_p50 = sum(v["latency"]["p50_ms"] for v in sess["profiles"].values()) / 5.0
    avg_prof_p95 = sum(v["latency"]["p95_ms"] for v in sess["profiles"].values()) / 5.0
    p50s = [sess["initialize"]["p50_ms"], sess["tools_list"]["p50_ms"], sess["wos_scan_hardware"]["p50_ms"], sess["wos_system_status"]["p50_ms"], avg_prof_p50]
    p95s = [sess["initialize"]["p95_ms"], sess["tools_list"]["p95_ms"], sess["wos_scan_hardware"]["p95_ms"], sess["wos_system_status"]["p95_ms"], avg_prof_p95]

    x = range(len(labels))
    w = 0.36
    fig, ax = plt.subplots(figsize=(5.2, 2.5))
    b1 = ax.bar([i - w / 2 for i in x], p50s, width=w, label="p50 (ms)", color="#0284c7")
    b2 = ax.bar([i + w / 2 for i in x], p95s, width=w, label="p95 (ms)", color="#f97316")
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 0.12, f"{h:.2f}", ha="center", va="bottom", fontsize=6.4)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=7.3)
    ax.set_ylabel("stdio Roundtrip (ms)" if lang == "en" else "Ida y Vuelta stdio (ms)")
    ax.set_title("Persistent MCP stdio Session Latency (N=30)" if lang == "en" else "Latencia Sesión MCP stdio Persistente (N=30)")
    ax.set_ylim(0, max(p95s) * 1.2)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=False, fontsize=7.3)
    fig.tight_layout(pad=0.4)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig3_profiles(out_path: Path, lang: str) -> None:
    profs = DATA["mcp_stdio_session"]["profiles"]
    names = list(profs.keys())
    p50s = [profs[n]["latency"]["p50_ms"] for n in names]
    colors = ["#10b981" if profs[n]["ready"] else "#ef4444" for n in names]

    fig, ax = plt.subplots(figsize=(5.2, 2.45))
    bars = ax.bar(range(len(names)), p50s, color=colors, width=0.52)
    for b, n in zip(bars, names):
        h = b.get_height()
        st = "READY" if profs[n]["ready"] else "GATED"
        ax.text(b.get_x() + b.get_width() / 2, h + 0.1, f"{h:.2f} ms\n({st})", ha="center", va="bottom", fontsize=6.4)
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels([n.replace("-", "\n") for n in names], fontsize=7.0)
    ax.set_ylabel("p50 Latency (ms)" if lang == "en" else "Latencia p50 (ms)")
    ax.set_title("MCP wos_check_project Contract Enforcement (N=30)" if lang == "en" else "Validación de Contratos MCP wos_check_project (N=30)")
    ax.set_ylim(0, max(p50s) * 1.38)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    fig.tight_layout(pad=0.4)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    for lang in ("en", "es"):
        fig_dir = BASE / lang / "figures"
        fig_dir.mkdir(parents=True, exist_ok=True)
        make_fig1_arch(fig_dir / "fig1_ai_native_arch.pdf", lang)
        make_fig2_stdio(fig_dir / "fig2_mcp_stdio.pdf", lang)
        make_fig3_profiles(fig_dir / "fig3_mcp_contracts.pdf", lang)
    print("[generate_figures_idi3] Generated EN and ES PDF figures.")


if __name__ == "__main__":
    main()

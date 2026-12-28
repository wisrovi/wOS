#!/usr/bin/env python3
"""Generate 3 vector PDF figures for paper_id2 (wos-init PID 1) from bench_paper_d2.json."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BASE = Path(__file__).resolve().parent
DATA = json.loads((BASE / "evidencias" / "bench_paper_d2.json").read_text(encoding="utf-8"))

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
            (0.3, 3.6, 9.4, 1.0, "#0f172a", "#f97316", "wos-init (PID 1, 707.7 KiB Rust, 544 KB RSS) -> Phase 1: write_hardware_snapshot()"),
            (0.3, 2.1, 4.4, 1.0, "#1e293b", "#38bdf8", "/run/wos/hardware.json\n12,350 B Real Sysfs Snapshot"),
            (5.3, 2.1, 4.4, 1.0, "#1e293b", "#a855f7", "Direct Exec Mode\nwos-init <cmd> (35.53 ms p50)"),
            (0.3, 0.4, 9.4, 1.1, "#0f172a", "#10b981", "Supervision Mode (serve)\nDropbear SSH (:2222-2224)  |  wos-desktop (:8899)  |  wos_runtime --daemon"),
        ]
        if lang == "en"
        else [
            (0.3, 3.6, 9.4, 1.0, "#0f172a", "#f97316", "wos-init (PID 1, 707,7 KiB Rust, 544 KB RSS) -> Fase 1: write_hardware_snapshot()"),
            (0.3, 2.1, 4.4, 1.0, "#1e293b", "#38bdf8", "/run/wos/hardware.json\nSnapshot Sysfs Real 12.350 B"),
            (5.3, 2.1, 4.4, 1.0, "#1e293b", "#a855f7", "Modo Exec Directo\nwos-init <cmd> (35,53 ms p50)"),
            (0.3, 0.4, 9.4, 1.1, "#0f172a", "#10b981", "Modo Supervisión (serve)\nDropbear SSH (:2222-2224)  |  wos-desktop (:8899)  |  wos_runtime --daemon"),
        ]
    )

    for x, y, w, h, fc, ec, txt in boxes:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.12", facecolor=fc, edgecolor=ec, linewidth=1.6))
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", color="#f8fafc", fontsize=7.2, fontweight="bold")

    kw = dict(arrowstyle="-|>", color="#94a3b8", lw=1.4)
    ax.annotate("", xy=(2.5, 3.2), xytext=(2.5, 3.55), arrowprops=kw)
    ax.annotate("", xy=(7.5, 3.2), xytext=(7.5, 3.55), arrowprops=kw)
    ax.annotate("", xy=(5.0, 1.55), xytext=(5.0, 2.05), arrowprops=kw)

    fig.tight_layout(pad=0.3)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig2_latency(out_path: Path, lang: str) -> None:
    wi = DATA["wos_init_plus_true"]
    rt = DATA["raw_bin_true_baseline"]
    ssh = DATA["container_ssh_boot_n10"]

    labels = (
        ["/bin/true\n(Baseline)", "wos-init\n+/bin/true (N=30)", "wos-lite SSH\nBoot (N=10)"]
        if lang == "en"
        else ["/bin/true\n(Baseline)", "wos-init\n+/bin/true (N=30)", "Arranque SSH\nwos-lite (N=10)"]
    )
    p50s = [rt["p50_ms"], wi["p50_ms"], ssh["p50_ms"]]
    mins = [rt["min_ms"], wi["min_ms"], ssh["min_ms"]]

    x = range(len(labels))
    w = 0.36
    fig, ax = plt.subplots(figsize=(5.2, 2.45))
    b1 = ax.bar([i - w / 2 for i in x], mins, width=w, label="Min (ms)", color="#10b981")
    b2 = ax.bar([i + w / 2 for i in x], p50s, width=w, label="Median p50 (ms)" if lang == "en" else "Mediana p50 (ms)", color="#f97316")

    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 4.0, f"{h:.1f}", ha="center", va="bottom", fontsize=6.7)

    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=7.4)
    ax.set_ylabel("Latency (ms)" if lang == "en" else "Latencia (ms)")
    ax.set_title("PID 1 Boot, Hardware Snapshot & SSH Readiness" if lang == "en" else "Arranque PID 1, Snapshot Hardware y SSH Listo")
    ax.set_ylim(0, max(p50s) * 1.2)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=False, fontsize=7.3)

    fig.tight_layout(pad=0.4)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig3_hw(out_path: Path) -> None:
    from PIL import Image
    img_path = BASE.parents[2] / "media" / "03_hardware_drivers_full.png"
    img = Image.open(img_path).convert("RGB")
    img.save(out_path, "PDF", resolution=150.0)


def main() -> None:
    for lang in ("en", "es"):
        fig_dir = BASE / lang / "figures"
        fig_dir.mkdir(parents=True, exist_ok=True)
        make_fig1_arch(fig_dir / "fig1_pid1_arch.pdf", lang)
        make_fig2_latency(fig_dir / "fig2_pid1_boot.pdf", lang)
        make_fig3_hw(fig_dir / "fig3_hw_snapshot.pdf")
    print("[generate_figures_d2] Generated EN and ES PDF figures.")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Generate 3 vector PDF figures for paper_d1 directly from evidencias/bench_paper_d1.json."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent
DATA = json.loads((BASE / "evidencias" / "bench_paper_d1.json").read_text(encoding="utf-8"))

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.8,
})


def make_fig1_footprint(out_path: Path, lang: str) -> None:
    keys = ["alpine_3_21", "ubuntu_24_04", "wos_lite", "wos_python", "wos_desktop"]
    labels = ["Alpine\n3.21", "Ubuntu\n24.04", "wOS\nLite", "wOS\nPy3.15", "wOS\nDesktop"]
    docker_mb = [DATA["editions"][k]["footprint"]["docker_size_mb"] for k in keys]
    gz_mb = [DATA["editions"][k]["footprint"]["rootfs_gz_mb"] for k in keys]

    x = range(len(keys))
    w = 0.36
    fig, ax = plt.subplots(figsize=(5.2, 2.55))
    b1 = ax.bar([i - w / 2 for i in x], docker_mb, width=w, label="Docker Image (MB)" if lang == "en" else "Imagen Docker (MB)", color="#0284c7")
    b2 = ax.bar([i + w / 2 for i in x], gz_mb, width=w, label="gzip -9 RootFS (MB)" if lang == "en" else "RootFS gzip -9 (MB)", color="#f97316")

    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 10, f"{h:.0f}", ha="center", va="bottom", fontsize=6.6)

    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=7.5)
    ax.set_ylabel("Size (MB)" if lang == "en" else "Tamaño (MB)")
    ax.set_title("Uncompressed Image vs. Compressed RootFS" if lang == "en" else "Imagen Docker vs. RootFS Comprimido")
    ax.set_ylim(0, max(docker_mb) * 1.18)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=False, fontsize=7.3)

    fig.tight_layout(pad=0.4)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig2_coldstart(out_path: Path, lang: str) -> None:
    keys = ["wos_lite", "wos_python", "ubuntu_24_04", "alpine_3_21", "wos_desktop"]
    labels = ["wOS\nLite", "wOS\nPy3.15", "Ubuntu\n24.04", "Alpine\n3.21", "wOS\nDesktop"]
    samples = [DATA["editions"][k]["cold_start_sh"]["samples_ms"] for k in keys]

    fig, ax = plt.subplots(figsize=(5.2, 2.5))
    bp = ax.boxplot(samples, labels=labels, patch_artist=True, showfliers=True)
    colors = ["#f97316", "#0284c7", "#64748b", "#94a3b8", "#10b981"]
    for patch, c in zip(bp["boxes"], colors):
        patch.set_facecolor(c)
        patch.set_alpha(0.75)

    ax.set_ylabel("Cold-Start Latency (ms)" if lang == "en" else "Latencia Cold-Start (ms)")
    ax.set_title("Container Cold-Start Distribution (N=30)" if lang == "en" else "Distribución de Arranque en Frío (N=30)")
    ax.grid(axis="y", linestyle="--", alpha=0.35)

    fig.tight_layout(pad=0.4)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig3_ablation(out_path: Path, lang: str) -> None:
    editions = ["wos_lite", "wos_python", "wos_desktop"]
    labels = ["wOS Lite\n(musl)", "wOS Python 3.15\n(glibc+Py)", "wOS Desktop\n(+GUI/Apps)"]
    bin_mb = [float(DATA["editions"][k]["purity_and_ablation"]["BIN_KB"]) / 1024.0 for k in editions]
    usr_local_mb = [float(DATA["editions"][k]["purity_and_ablation"]["USR_LOCAL_KB"]) / 1024.0 for k in editions]
    opt_mb = [float(DATA["editions"][k]["purity_and_ablation"]["OPT_WOS_KB"]) / 1024.0 for k in editions]

    x = range(len(editions))
    fig, ax = plt.subplots(figsize=(5.2, 2.45))
    ax.bar(x, usr_local_mb, width=0.48, label="/usr/local (Rust/Zsh/Py)", color="#0284c7")
    ax.bar(x, bin_mb, width=0.48, bottom=usr_local_mb, label="/bin+/usr/bin+/sbin", color="#f97316")
    bottoms = [u + b for u, b in zip(usr_local_mb, bin_mb)]
    ax.bar(x, opt_mb, width=0.48, bottom=bottoms, label="/opt/wos (Runtime/Profiles)", color="#10b981")

    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=7.5)
    ax.set_ylabel("Size (MB)" if lang == "en" else "Tamaño (MB)")
    ax.set_title("Layer-by-Layer Directory Footprint Ablation" if lang == "en" else "Ablación de Tamaño por Directorio")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=False, fontsize=7.2)

    fig.tight_layout(pad=0.4)
    fig.savefig(out_path, format="pdf", bbox_inches="tight")
    plt.close(fig)


def make_fig4_desktop(out_path: Path) -> None:
    from PIL import Image
    img_path = BASE.parents[2] / "media" / "annotated" / "01_desktop_annotated.png"
    img = Image.open(img_path).convert("RGB")
    img.save(out_path, "PDF", resolution=150.0)


def main() -> None:
    for lang in ("en", "es"):
        fig_dir = BASE / lang / "figures"
        fig_dir.mkdir(parents=True, exist_ok=True)
        make_fig1_footprint(fig_dir / "fig1_footprint.pdf", lang)
        make_fig2_coldstart(fig_dir / "fig2_coldstart.pdf", lang)
        make_fig3_ablation(fig_dir / "fig3_ablation.pdf", lang)
        make_fig4_desktop(fig_dir / "fig4_desktop_live.pdf")
    print("[generate_figures_d1] Generated EN and ES PDF figures.")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Generate EN and ES IEEE figures for paper_id3 from bench_paper_id3.json."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

BASE = Path("/home/william.rodriguez/Documents/w_libraries/w_libraries/wOS/papers/ID/paper_id3_rea_zero_framework_desktop_apps")
data = json.loads((BASE / "evidencias/bench_paper_id3.json").read_text())

plt.rcParams.update({"font.size": 8.5, "axes.grid": True, "grid.alpha": 0.25})


def comma_fmt(x, pos):
    return f"{x:.1f}".replace(".", ",") if x % 1 else f"{int(x)}"


for lang in ["en", "es"]:
    fig_dir = BASE / lang / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    # Fig 1: Static payload breakdown (KB)
    sz = data["asset_sizes"]
    labels = ["index.html", "wallpaper.png", "splash.gif", "icons (11)", "logo.svg"]
    vals_kb = [
        sz["index_html_bytes"] / 1024.0,
        sz["wallpaper_png_bytes"] / 1024.0,
        sz["splash_gif_bytes"] / 1024.0,
        sz["icons_total_bytes"] / 1024.0,
        sz["logo_svg_bytes"] / 1024.0,
    ]
    fig, ax = plt.subplots(figsize=(4.4, 2.4))
    bars = ax.barh(labels[::-1], vals_kb[::-1], color="#6366f1")
    ax.set_xlabel("Tamaño (KB)" if lang == "es" else "Asset Size (KB)")
    ax.set_title("Recursos estáticos del escritorio sin frameworks" if lang == "es" else "Zero-Framework Desktop Static Payload")
    if lang == "es":
        ax.xaxis.set_major_formatter(ticker.FuncFormatter(comma_fmt))
    for b, v in zip(bars, vals_kb[::-1]):
        txt = f"{v:.1f}".replace(".", ",") if lang == "es" else f"{v:.1f}"
        ax.text(v + 2, b.get_y() + b.get_height() / 2, txt, va="center", fontsize=7.5)
    ax.set_xlim(0, max(vals_kb) * 1.18)
    fig.tight_layout()
    fig.savefig(fig_dir / "fig1_static_payload.pdf")
    plt.close(fig)

    # Fig 2: HTTP p50 vs p95 serving latency (ms)
    http = data["http_n30"]
    ep_keys = ["get_icons_calc", "get_notes_api", "get_logo_svg", "get_index_html", "get_wallpaper_png"]
    ep_names = ["/icons/calc", "/api/notes", "/logo.svg", "/index.html", "/wallpaper.png"]
    x = range(len(ep_keys))
    w = 0.34
    fig, ax = plt.subplots(figsize=(4.4, 2.4))
    ax.bar([i - w / 2 for i in x], [http[k]["latency_ms"]["p50"] for k in ep_keys], width=w, label="p50", color="#0ea5e9")
    ax.bar([i + w / 2 for i in x], [http[k]["latency_ms"]["p95"] for k in ep_keys], width=w, label="p95", color="#f59e0b")
    ax.set_xticks(list(x))
    ax.set_xticklabels(ep_names, rotation=15, ha="right")
    ax.set_ylabel("Latencia HTTP (ms)" if lang == "es" else "HTTP Latency (ms)")
    ax.set_title("Latencia HTTP de wos-desktop (N=30)" if lang == "es" else "wos-desktop HTTP Serving Latency (N=30)")
    ax.legend(frameon=False, ncol=2)
    if lang == "es":
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(comma_fmt))
    fig.tight_layout()
    fig.savefig(fig_dir / "fig2_http_latency.pdf")
    plt.close(fig)

    # Fig 3: p99 tail comparison across endpoints
    fig, ax = plt.subplots(figsize=(4.4, 2.4))
    p99s = [http[k]["latency_ms"]["p99"] for k in ep_keys]
    bars = ax.bar(ep_names, p99s, color="#ef4444")
    ax.set_xticklabels(ep_names, rotation=15, ha="right")
    ax.set_ylabel("Latencia p99 (ms)" if lang == "es" else "p99 Tail Latency (ms)")
    ax.set_title("Cola p99 por recurso del escritorio (N=30)" if lang == "es" else "Desktop Resource p99 Tail Latency (N=30)")
    if lang == "es":
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(comma_fmt))
    for b, v in zip(bars, p99s):
        txt = f"{v:.2f}".replace(".", ",") if lang == "es" else f"{v:.2f}"
        ax.text(b.get_x() + b.get_width() / 2, v + 0.4, txt, ha="center", va="bottom", fontsize=7.5)
    ax.set_ylim(0, max(p99s) * 1.18)
    fig.tight_layout()
    fig.savefig(fig_dir / "fig3_p99_tails.pdf")
    plt.close(fig)

print("Generated paper_id3 EN/ES figures")

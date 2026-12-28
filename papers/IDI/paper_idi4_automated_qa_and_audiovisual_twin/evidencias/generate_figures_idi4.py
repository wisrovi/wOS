#!/usr/bin/env python3
"""Generate EN and ES IEEE figures for paper_idi4 from bench_paper_idi4.json."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

BASE = Path("/home/william.rodriguez/Documents/w_libraries/w_libraries/wOS/papers/IDI/paper_idi4_automated_qa_and_audiovisual_twin")
data = json.loads((BASE / "evidencias/bench_paper_idi4.json").read_text())

plt.rcParams.update({"font.size": 8.5, "axes.grid": True, "grid.alpha": 0.25})


def comma_fmt(x, pos):
    return f"{x:.1f}".replace(".", ",") if x % 1 else f"{int(x)}"


for lang in ["en", "es"]:
    fig_dir = BASE / lang / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    # Fig 1: QA suite latency (cargo test vs pytest suites, p50 & p95)
    labels = ["cargo test\n(workspace)", "test_wos_\nruntime", "test_desktop_\ngui", "test_security_\nfunctional", "pytest\n(full)"]
    p50s = [
        data["cargo_test_workspace_n30"]["p50"],
        data["pytest_by_file_n30"]["test_wos_runtime.py"]["latency_ms"]["p50"],
        data["pytest_by_file_n30"]["test_desktop_gui.py"]["latency_ms"]["p50"],
        data["pytest_by_file_n30"]["test_security_and_functional.py"]["latency_ms"]["p50"],
        data["pytest_full_n30"]["latency_ms"]["p50"],
    ]
    p95s = [
        data["cargo_test_workspace_n30"]["p95"],
        data["pytest_by_file_n30"]["test_wos_runtime.py"]["latency_ms"]["p95"],
        data["pytest_by_file_n30"]["test_desktop_gui.py"]["latency_ms"]["p95"],
        data["pytest_by_file_n30"]["test_security_and_functional.py"]["latency_ms"]["p95"],
        data["pytest_full_n30"]["latency_ms"]["p95"],
    ]
    x = range(len(labels))
    w = 0.34
    fig, ax = plt.subplots(figsize=(4.4, 2.4))
    ax.bar([i - w / 2 for i in x], p50s, width=w, label="p50", color="#0ea5e9")
    ax.bar([i + w / 2 for i in x], p95s, width=w, label="p95", color="#f59e0b")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=6.2)
    ax.set_ylabel("Latencia (ms)" if lang == "es" else "Latency (ms)")
    ax.set_title("Verificación QA automatizada (N=30)" if lang == "es" else "Automated QA Verification Latency (N=30)")
    ax.legend(frameon=False, ncol=2)
    if lang == "es":
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(comma_fmt))
    fig.tight_layout()
    fig.savefig(fig_dir / "fig1_qa_latency.pdf")
    plt.close(fig)

    # Fig 2: Audiovisual twin video durations by resolution
    vids = data["audiovisual_twin"]["videos"]
    v_720 = [v["duration_s"] for v in vids if v.get("width") == 1280]
    v_900 = [v["duration_s"] for v in vids if v.get("width") == 1440]
    fig, ax = plt.subplots(figsize=(4.4, 2.4))
    ax.boxplot([v_720, v_900], tick_labels=[f"1280x720 (n={len(v_720)})", f"1440x900 (n={len(v_900)})"])
    ax.set_ylabel("Duración (s)" if lang == "es" else "Duration (s)")
    ax.set_title("Distribución de duración por resolución (26 MP4)" if lang == "es" else "Audiovisual Twin Duration by Resolution (26 MP4)")
    if lang == "es":
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(comma_fmt))
    fig.tight_layout()
    fig.savefig(fig_dir / "fig2_video_durations.pdf")
    plt.close(fig)

    # Fig 3: Audiovisual twin size vs duration scatter
    fig, ax = plt.subplots(figsize=(4.4, 2.4))
    ax.scatter([v["duration_s"] for v in vids if v.get("width") == 1280],
               [v["size_mb"] for v in vids if v.get("width") == 1280], label="1280x720", color="#6366f1", alpha=0.85)
    ax.scatter([v["duration_s"] for v in vids if v.get("width") == 1440],
               [v["size_mb"] for v in vids if v.get("width") == 1440], label="1440x900", color="#10b981", alpha=0.85)
    ax.set_xlabel("Duración (s)" if lang == "es" else "Duration (s)")
    ax.set_ylabel("Tamaño MP4 (MB)" if lang == "es" else "MP4 Size (MB)")
    ax.set_title("Tamaño vs. duración en gemelo audiovisual (87,11 MB)" if lang == "es" else "Size vs. Duration Across 26 Generated MP4s (87.11 MB)")
    ax.legend(frameon=False)
    if lang == "es":
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(comma_fmt))
        ax.xaxis.set_major_formatter(ticker.FuncFormatter(comma_fmt))
    fig.tight_layout()
    fig.savefig(fig_dir / "fig3_video_size_vs_dur.pdf")
    plt.close(fig)

print("Generated paper_idi4 EN/ES figures")

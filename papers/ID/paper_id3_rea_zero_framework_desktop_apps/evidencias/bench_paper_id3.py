#!/usr/bin/env python3
"""Real benchmark for paper_id3: Zero-framework web desktop workspace in wos-desktop."""
import json
import os
import platform
import re
import statistics
import subprocess
import time
import urllib.request
from pathlib import Path

ROOT = Path("/home/william.rodriguez/Documents/w_libraries/w_libraries/wOS")
EVID = ROOT / "papers/ID/paper_id3_rea_zero_framework_desktop_apps/evidencias"
EVID.mkdir(parents=True, exist_ok=True)


def stats(vals):
    s = sorted(vals)
    n = len(s)
    return {
        "n": n,
        "min": round(s[0], 3),
        "mean": round(statistics.mean(s), 3),
        "std": round(statistics.stdev(s), 3) if n > 1 else 0.0,
        "p50": round(statistics.median(s), 3),
        "p95": round(s[min(n - 1, int(0.95 * n))], 3),
        "p99": round(s[min(n - 1, int(0.99 * n))], 3),
        "max": round(s[-1], 3),
    }


def main():
    git_hash = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], text=True).strip()
    rustc_ver = subprocess.check_output(["rustc", "--version"], text=True).strip()

    static_dir = ROOT / "python/wos_runtime/static"
    index_html = (static_dir / "index.html").read_text(encoding="utf-8")
    win_ids = sorted(set(re.findall(r'id="(win-[a-z0-9-]+)"', index_html)))
    icon_files = sorted(p.name for p in (static_dir / "icons").glob("*")) if (static_dir / "icons").exists() else []
    vendor_files = sorted(p.name for p in (static_dir / "vendor").glob("*")) if (static_dir / "vendor").exists() else []

    framework_hits = {
        fw: len(re.findall(fw, index_html, re.IGNORECASE))
        for fw in ["react", "vuejs", "angular", "svelte", "webpack", "cdn.jsdelivr", "unpkg.com"]
    }

    asset_sizes = {
        "index_html_bytes": (static_dir / "index.html").stat().st_size,
        "index_html_lines": len(index_html.splitlines()),
        "wallpaper_png_bytes": (static_dir / "wallpaper.png").stat().st_size,
        "splash_gif_bytes": (static_dir / "splash.gif").stat().st_size,
        "logo_svg_bytes": (static_dir / "logo.svg").stat().st_size,
        "icons_count": len(icon_files),
        "icons_total_bytes": sum((static_dir / "icons" / f).stat().st_size for f in icon_files),
        "vendor_files": vendor_files,
    }

    # Start live wos-desktop on port 18993
    bin_path = ROOT / "target/release/wos-desktop"
    env = os.environ.copy()
    env["WOS_GUI_PORT"] = "18993"
    env["WOS_STATE_DIR"] = "/tmp/wos_bench_id3"
    os.makedirs("/tmp/wos_bench_id3", exist_ok=True)
    proc = subprocess.Popen([str(bin_path)], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        # Wait for port
        for _ in range(30):
            try:
                urllib.request.urlopen("http://127.0.0.1:18993/", timeout=1.0).read()
                break
            except Exception:
                time.sleep(0.1)

        endpoints = {
            "get_index_html": "http://127.0.0.1:18993/",
            "get_wallpaper_png": "http://127.0.0.1:18993/static/wallpaper.png",
            "get_logo_svg": "http://127.0.0.1:18993/static/logo.svg",
            "get_notes_api": "http://127.0.0.1:18993/api/notes",
            "get_icons_calc": "http://127.0.0.1:18993/static/icons/calc.svg",
        }
        http_metrics = {}
        for name, url in endpoints.items():
            latencies = []
            payload_len = 0
            status_code = 0
            for _ in range(30):
                t0 = time.perf_counter()
                with urllib.request.urlopen(url, timeout=3.0) as resp:
                    data = resp.read()
                    status_code = resp.status
                    payload_len = len(data)
                latencies.append((time.perf_counter() - t0) * 1000.0)
            http_metrics[name] = {
                "status": status_code,
                "bytes": payload_len,
                "latency_ms": stats(latencies),
            }
    finally:
        proc.terminate()
        proc.wait(timeout=5)

    result = {
        "git_commit": git_hash,
        "window_ids": win_ids,
        "window_count": len(win_ids),
        "icon_files": icon_files,
        "framework_hits": framework_hits,
        "asset_sizes": asset_sizes,
        "http_n30": http_metrics,
    }
    (EVID / "bench_paper_id3.json").write_text(json.dumps(result, indent=2))
    env_json = {
        "os": platform.platform(),
        "kernel": platform.release(),
        "arch": platform.machine(),
        "rustc": rustc_ver,
        "git_commit": git_hash,
        "n_iterations": 30,
    }
    (EVID / "environment.json").write_text(json.dumps(env_json, indent=2))
    print("bench_paper_id3.json written successfully")


if __name__ == "__main__":
    main()

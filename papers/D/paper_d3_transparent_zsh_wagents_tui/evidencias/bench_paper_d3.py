#!/usr/bin/env python3
"""Real-world empirical benchmark for paper_d3: Transparent Zsh 5.9 + Static musl
Rust/Go CLI tools (eza, bat, rg, duf, dust) vs. GNU coreutils in ubuntu:24.04.
"""

from __future__ import annotations

import json
import os
import platform
import statistics
import subprocess
import time
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
REPO_ROOT = OUT_DIR.parents[3]
N_RUNS = 30


def summarize(vals: list[float]) -> dict:
    s = sorted(vals)
    n = len(s)
    return {
        "n": n,
        "min_ms": round(s[0], 3),
        "max_ms": round(s[-1], 3),
        "mean_ms": round(statistics.mean(s), 3),
        "std_ms": round(statistics.stdev(s), 3) if n > 1 else 0.0,
        "p50_ms": round(statistics.median(s), 3),
        "p95_ms": round(s[min(n - 1, int(0.95 * n))], 3),
        "p99_ms": round(s[min(n - 1, int(0.99 * n))], 3),
    }


def bench_in_container(image: str, cmd: str) -> dict:
    # Measure inside single persistent container to exclude docker run overhead
    cid = subprocess.check_output(
        ["docker", "run", "-d", "--entrypoint", "sleep", image, "120"],
        text=True,
    ).strip()
    try:
        vals = []
        for _ in range(N_RUNS):
            t0 = time.perf_counter()
            subprocess.run(["docker", "exec", cid, "sh", "-c", cmd], capture_output=True, check=False)
            vals.append((time.perf_counter() - t0) * 1000.0)
        return summarize(vals)
    finally:
        subprocess.run(["docker", "rm", "-f", cid], capture_output=True)


def main() -> None:
    env_meta = {
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "hostname": platform.node(),
        "kernel": subprocess.check_output(["uname", "-r"], text=True).strip(),
        "arch": platform.machine(),
        "docker_version": subprocess.check_output(["docker", "--version"], text=True).strip(),
        "wos_git_sha": subprocess.check_output(["git", "-C", str(REPO_ROOT), "rev-parse", "--short", "HEAD"], text=True).strip(),
        "n_runs": N_RUNS,
    }
    (OUT_DIR / "environment.json").write_text(json.dumps(env_meta, indent=2), encoding="utf-8")

    pairs = [
        ("list_dir", "eza -la /etc", "ls -la /etc"),
        ("read_file", "bat -pp /etc/passwd", "cat /etc/passwd"),
        ("regex_search", "rg -q root /etc/passwd", "grep -q root /etc/passwd"),
        ("disk_free", "duf", "df -h"),
        ("disk_usage", "dust -d 1 /etc", "du -sh /etc"),
    ]
    results = {}
    for name, wos_cmd, gnu_cmd in pairs:
        print(f"[bench_paper_d3] Benchmarking {name}...")
        results[name] = {
            "wos_lite_musl": bench_in_container("wisrovi/wos:v0.1.0-lite", wos_cmd),
            "ubuntu_gnu": bench_in_container("ubuntu:24.04", gnu_cmd),
            "wos_cmd": wos_cmd,
            "gnu_cmd": gnu_cmd,
        }

    data = {"environment": env_meta, "tool_comparisons": results}
    (OUT_DIR / "bench_paper_d3.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    print("[bench_paper_d3] Done -> bench_paper_d3.json")


if __name__ == "__main__":
    main()

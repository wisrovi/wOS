#!/usr/bin/env python3
"""Real-world empirical benchmark for paper_d1: Zero-Base Editions & Parity.
Zero synthetic data: measures actual Docker images, exported rootfs.cpio.gz,
component-level ablation sizes, glibc/Python purity, and N=30 cold-start times.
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
N_RUNS = 30

IMAGES = {
    "wos_lite": "wisrovi/wos:v0.1.0-lite",
    "wos_python": "wisrovi/wos:v0.1.0-python3.15",
    "wos_desktop": "wisrovi/wos:v0.1.0-desktop",
    "alpine_3_21": "alpine:3.21",
    "ubuntu_24_04": "ubuntu:24.04",
}


def run(cmd: list[str], check: bool = True) -> str:
    res = subprocess.run(cmd, capture_output=True, text=True, check=check)
    return res.stdout.strip()


def capture_environment() -> dict:
    repo_root = OUT_DIR.parents[3]
    return {
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "hostname": platform.node(),
        "kernel": run(["uname", "-r"]),
        "arch": platform.machine(),
        "cpu_model": run(["sh", "-c", "lscpu | awk -F: '/Model name/{print $2}' | xargs"]),
        "cpu_cores": os.cpu_count(),
        "ram_total_kb": int(run(["sh", "-c", "awk '/MemTotal/{print $2}' /proc/meminfo"])),
        "docker_version": run(["docker", "--version"]),
        "rustc_version": run(["rustc", "--version"]),
        "python_version": platform.python_version(),
        "wos_git_sha": run(["git", "-C", str(repo_root), "rev-parse", "--short", "HEAD"]),
        "n_runs": N_RUNS,
    }


def measure_image_footprint(tag: str) -> dict:
    size_bytes = int(run(["docker", "image", "inspect", tag, "--format", "{{.Size}}"]))
    cid = run(["docker", "create", tag, "sh"])
    try:
        # Exact gzip -9 exported rootfs size (equivalent to cpio.gz / rootfs.tar.gz)
        gz_bytes = int(
            run(["sh", "-c", f"docker export {cid} | gzip -9 | wc -c"])
        )
    finally:
        subprocess.run(["docker", "rm", "-f", cid], capture_output=True)
    return {
        "image": tag,
        "docker_size_bytes": size_bytes,
        "docker_size_mb": round(size_bytes / (1024 * 1024), 2),
        "rootfs_gz_bytes": gz_bytes,
        "rootfs_gz_mb": round(gz_bytes / (1024 * 1024), 2),
    }


def measure_purity_and_ablation(key: str, tag: str) -> dict:
    # Check glibc, python3, zsh, rust binaries inside container
    probe_cmd = (
        "echo GLIBC=$(find / -name 'libc.so*' 2>/dev/null | wc -l); "
        "echo PY=$(command -v python3 >/dev/null 2>&1 && python3 --version 2>&1 || echo none); "
        "echo ZSH=$(command -v zsh >/dev/null 2>&1 && zsh --version 2>&1 || echo none); "
        "echo WOS_BINS=$(ls -1 /usr/local/bin/wos* 2>/dev/null | wc -l); "
        "echo OPT_WOS_KB=$(du -sk /opt/wos 2>/dev/null | awk '{print $1}' || echo 0); "
        "echo USR_LOCAL_KB=$(du -sk /usr/local 2>/dev/null | awk '{print $1}' || echo 0); "
        "echo BIN_KB=$(du -sk /bin /usr/bin /sbin /usr/sbin 2>/dev/null | awk '{s+=$1} END{print s+0}')"
    )
    out = run(["docker", "run", "--rm", "--entrypoint", "sh", tag, "-c", probe_cmd], check=False)
    info = {}
    for line in out.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            info[k.strip()] = v.strip()
    return info


def measure_cold_starts(tag: str, n: int) -> dict:
    latencies_ms = []
    for _ in range(n):
        t0 = time.perf_counter()
        subprocess.run(
            ["docker", "run", "--rm", "--entrypoint", "sh", tag, "-c", "true"],
            capture_output=True,
            check=True,
        )
        t1 = time.perf_counter()
        latencies_ms.append(round((t1 - t0) * 1000.0, 2))
    sorted_vals = sorted(latencies_ms)
    p50 = statistics.median(sorted_vals)
    p95 = sorted_vals[min(len(sorted_vals) - 1, int(0.95 * len(sorted_vals)))]
    p99 = sorted_vals[min(len(sorted_vals) - 1, int(0.99 * len(sorted_vals)))]
    return {
        "n": n,
        "samples_ms": latencies_ms,
        "min_ms": min(sorted_vals),
        "max_ms": max(sorted_vals),
        "mean_ms": round(statistics.mean(sorted_vals), 2),
        "std_ms": round(statistics.stdev(sorted_vals), 2),
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "p99_ms": round(p99, 2),
    }


def main() -> None:
    env = capture_environment()
    (OUT_DIR / "environment.json").write_text(json.dumps(env, indent=2), encoding="utf-8")

    results = {"environment": env, "editions": {}}
    for key, tag in IMAGES.items():
        print(f"[bench_paper_d1] Measuring {key} ({tag})...")
        fp = measure_image_footprint(tag)
        purity = measure_purity_and_ablation(key, tag)
        cold = measure_cold_starts(tag, N_RUNS)
        results["editions"][key] = {
            "footprint": fp,
            "purity_and_ablation": purity,
            "cold_start_sh": cold,
        }

    (OUT_DIR / "bench_paper_d1.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("[bench_paper_d1] Done -> bench_paper_d1.json")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Real-world empirical benchmark for paper_d2: wos-init (PID 1 in Rust)
hardware snapshotting, direct exec ablation, and live container Dropbear SSH readiness.
"""

from __future__ import annotations

import json
import os
import platform
import socket
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
REPO_ROOT = OUT_DIR.parents[3]
INIT_BIN = REPO_ROOT / "target" / "release" / "wos-init"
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


def main() -> None:
    env_meta = {
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "hostname": platform.node(),
        "kernel": subprocess.check_output(["uname", "-r"], text=True).strip(),
        "arch": platform.machine(),
        "rustc_version": subprocess.check_output(["rustc", "--version"], text=True).strip(),
        "wos_git_sha": subprocess.check_output(["git", "-C", str(REPO_ROOT), "rev-parse", "--short", "HEAD"], text=True).strip(),
        "binary_size_bytes": INIT_BIN.stat().st_size,
        "n_runs": N_RUNS,
    }
    (OUT_DIR / "environment.json").write_text(json.dumps(env_meta, indent=2), encoding="utf-8")

    # 1. N=30 wos-init <cmd> (writes hardware.json + execs /bin/true) vs raw /bin/true
    init_ms = []
    hw_json_bytes = 0
    with tempfile.TemporaryDirectory() as tmp:
        env = os.environ.copy()
        env["WOS_STATE_DIR"] = tmp
        for _ in range(N_RUNS):
            t0 = time.perf_counter()
            subprocess.run([str(INIT_BIN), "/bin/true"], env=env, capture_output=True, check=True)
            init_ms.append((time.perf_counter() - t0) * 1000.0)
        hw_json_bytes = (Path(tmp) / "hardware.json").stat().st_size

    true_ms = []
    for _ in range(N_RUNS):
        t0 = time.perf_counter()
        subprocess.run(["/bin/true"], capture_output=True, check=True)
        true_ms.append((time.perf_counter() - t0) * 1000.0)

    # 2. Boot wos-lite container with wos-init serve on port 12224 and measure SSH readiness & RSS
    ssh_port = 12224
    boot_times_ms = []
    rss_kb = 0
    for i in range(10):
        t0 = time.perf_counter()
        cid = subprocess.check_output(
            [
                "docker", "run", "-d", "-p", f"127.0.0.1:{ssh_port}:{ssh_port}",
                "-e", f"WOS_SSH_PORT={ssh_port}",
                "wisrovi/wos:v0.1.0-lite",
            ],
            text=True,
        ).strip()
        try:
            for _ in range(100):
                try:
                    with socket.create_connection(("127.0.0.1", ssh_port), timeout=0.2) as s:
                        banner = s.recv(64)
                        if b"SSH" in banner:
                            break
                except OSError:
                    time.sleep(0.02)
            boot_times_ms.append((time.perf_counter() - t0) * 1000.0)
            if i == 0:
                ps_out = subprocess.check_output(
                    ["docker", "exec", cid, "sh", "-c", "awk '/VmRSS/{print $2}' /proc/1/status"],
                    text=True,
                ).strip()
                rss_kb = int(ps_out) if ps_out.isdigit() else 0
        finally:
            subprocess.run(["docker", "rm", "-f", cid], capture_output=True)

    data = {
        "environment": env_meta,
        "hardware_json_bytes": hw_json_bytes,
        "wos_init_plus_true": summarize(init_ms),
        "raw_bin_true_baseline": summarize(true_ms),
        "container_ssh_boot_n10": summarize(boot_times_ms),
        "pid1_vmrss_kb": rss_kb,
    }
    (OUT_DIR / "bench_paper_d2.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    print("[bench_paper_d2] Done -> bench_paper_d2.json")


if __name__ == "__main__":
    main()

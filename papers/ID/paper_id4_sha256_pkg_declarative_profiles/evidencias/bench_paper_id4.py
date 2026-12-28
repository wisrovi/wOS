#!/usr/bin/env python3
"""Real-world empirical benchmark for paper_id4: wos-pkg (SHA-256 package manager)
and declarative TOML workload profiles (profiles/*.toml).
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import statistics
import subprocess
import time
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
REPO_ROOT = OUT_DIR.parents[3]
PKG_BIN = REPO_ROOT / "target" / "release" / "wos-pkg"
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
        "binary_size_bytes": PKG_BIN.stat().st_size,
        "n_runs": N_RUNS,
    }
    (OUT_DIR / "environment.json").write_text(json.dumps(env_meta, indent=2), encoding="utf-8")

    # 1. wos-pkg list (N=30)
    pkg_list_ms = []
    for _ in range(N_RUNS):
        t0 = time.perf_counter()
        subprocess.run([str(PKG_BIN), "list"], capture_output=True, check=True)
        pkg_list_ms.append((time.perf_counter() - t0) * 1000.0)

    # 2. SHA-256 verification latency on real release binaries (wos-cli, wos-desktop, wos-tui)
    sha_benches = {}
    for bname in ["wos-cli", "wos-pkg", "wos-tui", "wos-desktop"]:
        bpath = REPO_ROOT / "target" / "release" / bname
        vals = []
        digest = ""
        for _ in range(N_RUNS):
            t0 = time.perf_counter()
            digest = hashlib.sha256(bpath.read_bytes()).hexdigest()
            vals.append((time.perf_counter() - t0) * 1000.0)
        sha_benches[bname] = {
            "bytes": bpath.stat().st_size,
            "sha256_prefix": digest[:16],
            "latency": summarize(vals),
        }

    # 3. Validate all 5 TOML profiles inside wisrovi/wos:v0.1.0-python3.15
    py_script = """
import json, time, statistics, wos_sys
from wos_runtime.profiles import load_profiles, validate_profile_hardware

profiles = load_profiles()
hw = wos_sys.scan_hardware()
results = {}
for name, prof in profiles.items():
    vals = []
    res = None
    for _ in range(30):
        t0 = time.perf_counter()
        res = validate_profile_hardware(prof, hw)
        vals.append((time.perf_counter() - t0) * 1000.0)
    s = sorted(vals)
    results[name] = {
        "ready": res.get("ready"),
        "missing_drivers": res.get("missing_drivers", []),
        "p50_ms": round(statistics.median(s), 3),
        "p95_ms": round(s[int(0.95 * len(s))], 3),
    }
print(json.dumps(results))
"""
    prof_out = subprocess.check_output(
        [
            "docker", "run", "--rm", "--entrypoint", "python3",
            "-v", "/sys:/sys:ro",
            "-v", f"{REPO_ROOT / 'profiles'}:/opt/wos/profiles:ro",
            "wisrovi/wos:v0.1.0-python3.15", "-c", py_script,
        ],
        text=True,
    )

    data = {
        "environment": env_meta,
        "wos_pkg_list": summarize(pkg_list_ms),
        "sha256_binary_verification": sha_benches,
        "toml_profile_validation": json.loads(prof_out),
    }
    (OUT_DIR / "bench_paper_id4.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    print("[bench_paper_id4] Done -> bench_paper_id4.json")


if __name__ == "__main__":
    main()

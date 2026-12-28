#!/usr/bin/env python3
"""Real benchmark for paper_d5: Static musl vs glibc & scratch container pipelines in wOS."""
import json
import os
import platform
import statistics
import subprocess
import time
from pathlib import Path

ROOT = Path("/home/william.rodriguez/Documents/w_libraries/w_libraries/wOS")
EVID = ROOT / "papers/D/paper_d5_cross_compilation_musl_toolchain/evidencias"
EVID.mkdir(parents=True, exist_ok=True)


def run(cmd):
    t0 = time.perf_counter()
    p = subprocess.run(cmd, capture_output=True, text=True)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    return p.returncode, p.stdout.strip(), p.stderr.strip(), dt_ms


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
    _, git_hash, _, _ = run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"])
    _, rustc_ver, _, _ = run(["rustc", "--version"])
    _, docker_ver, _, _ = run(["docker", "--version"])

    dockerfiles = {}
    for name in ["Dockerfile.lite", "Dockerfile.python", "Dockerfile"]:
        p = ROOT / "docker" / name
        lines = p.read_text().splitlines()
        froms = [l for l in lines if l.startswith("FROM ")]
        runs = [l for l in lines if l.startswith("RUN ")]
        dockerfiles[name] = {
            "total_lines": len(lines),
            "from_stages": froms,
            "run_instructions": len(runs),
            "ends_with_scratch": any("FROM scratch" in f for f in froms),
        }

    images = {}
    for tag in ["wisrovi/wos:v0.1.0-lite", "wisrovi/wos:v0.1.0-python3.15", "wisrovi/wos:v0.1.0-desktop", "alpine:3.21"]:
        rc, out, _, _ = run(["docker", "image", "inspect", tag])
        if rc == 0:
            info = json.loads(out)[0]
            images[tag] = {
                "size_bytes": info["Size"],
                "size_mb": round(info["Size"] / (1024 * 1024), 2),
                "layers": len(info["RootFS"]["Layers"]),
                "arch": info["Architecture"],
            }

    bins = {}
    for b in ["wos-init", "wos-cli", "wos-pkg", "wos-browser", "wos-tui", "wos-desktop"]:
        bp = ROOT / "target/release" / b
        if bp.exists():
            _, f_out, _, _ = run(["file", "-b", str(bp)])
            bins[b] = {
                "size_bytes": bp.stat().st_size,
                "size_kb": round(bp.stat().st_size / 1024.0, 1),
                "file_type": f_out,
            }

    # Check static/musl vs glibc inside containers
    _, lite_ldd, _, _ = run(["docker", "run", "--rm", "wisrovi/wos:v0.1.0-lite", "sh", "-c", "ls -1 /bin /usr/local/bin 2>/dev/null | wc -l; ldd /bin/sh 2>&1 || true"])
    _, py_ldd, _, _ = run(["docker", "run", "--rm", "wisrovi/wos:v0.1.0-python3.15", "sh", "-c", "python3 --version; ldd /usr/local/bin/wos-cli 2>&1 || true"])

    # N=30 cold container invocation latencies
    cold_boot = {}
    for label, cmd in [
        ("wos_lite_sh", ["docker", "run", "--rm", "wisrovi/wos:v0.1.0-lite", "sh", "-c", "true"]),
        ("wos_python_sh", ["docker", "run", "--rm", "wisrovi/wos:v0.1.0-python3.15", "sh", "-c", "true"]),
        ("alpine_3_21_sh", ["docker", "run", "--rm", "alpine:3.21", "sh", "-c", "true"]),
    ]:
        times = []
        for _ in range(30):
            rc, _, _, dt = run(cmd)
            if rc == 0:
                times.append(dt)
        cold_boot[label] = stats(times)

    result = {
        "git_commit": git_hash,
        "dockerfiles": dockerfiles,
        "images": images,
        "release_binaries": bins,
        "container_probes": {"lite": lite_ldd, "python": py_ldd},
        "cold_boot_ms_n30": cold_boot,
    }
    (EVID / "bench_paper_d5.json").write_text(json.dumps(result, indent=2))
    env = {
        "os": platform.platform(),
        "kernel": platform.release(),
        "arch": platform.machine(),
        "rustc": rustc_ver,
        "docker": docker_ver,
        "git_commit": git_hash,
        "n_iterations": 30,
    }
    (EVID / "environment.json").write_text(json.dumps(env, indent=2))
    print("bench_paper_d5.json written successfully")


if __name__ == "__main__":
    main()

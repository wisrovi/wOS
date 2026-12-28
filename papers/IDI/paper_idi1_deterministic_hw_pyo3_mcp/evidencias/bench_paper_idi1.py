#!/usr/bin/env python3
"""Real-world empirical benchmark for paper_idi1: Deterministic Hardware Truth
via Rust (wos-hw), PyO3 (wos-sys), and FastMCP/JSON-RPC (wos-mcp).
Zero synthetic data: measures N=30 runs and concurrency (1,5,10,25) on this host.
"""

from __future__ import annotations

import json
import os
import platform
import resource
import statistics
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
REPO_ROOT = OUT_DIR.parents[3]
WOS_BIN = REPO_ROOT / "target" / "release" / "wos-cli"
N_RUNS = 30
CONCURRENCY_LEVELS = [1, 5, 10, 25]


def run(cmd: list[str], input_text: str | None = None, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, input=input_text, capture_output=True, text=True, check=check)


def summarize(samples_ms: list[float]) -> dict:
    s = sorted(samples_ms)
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


def capture_environment() -> dict:
    return {
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "hostname": platform.node(),
        "kernel": run(["uname", "-r"]).stdout.strip(),
        "arch": platform.machine(),
        "cpu_model": run(["sh", "-c", "lscpu | awk -F: '/Model name/{print $2}' | xargs"]).stdout.strip(),
        "cpu_cores": os.cpu_count(),
        "rustc_version": run(["rustc", "--version"]).stdout.strip(),
        "wos_git_sha": run(["git", "-C", str(REPO_ROOT), "rev-parse", "--short", "HEAD"]).stdout.strip(),
        "n_runs": N_RUNS,
    }


def bench_wos_cli_rust() -> dict:
    samples = []
    last_payload = {}
    for _ in range(N_RUNS):
        t0 = time.perf_counter()
        res = run([str(WOS_BIN), "hw", "scan", "--json"])
        t1 = time.perf_counter()
        samples.append((t1 - t0) * 1000.0)
        last_payload = json.loads(res.stdout)
    return {
        "stats": summarize(samples),
        "samples_ms": [round(x, 3) for x in samples],
        "discovered_counts": {
            "pci_devices": len(last_payload.get("pci_devices", [])),
            "usb_devices": len(last_payload.get("usb_devices", [])),
            "serial_devices": len(last_payload.get("serial_devices", [])),
            "audio_devices": len(last_payload.get("audio_devices", [])),
            "network_interfaces": len(last_payload.get("network_interfaces", [])),
            "block_devices": len(last_payload.get("block_devices", [])),
            "gpus": len(last_payload.get("gpus", [])),
            "active_driver_count": last_payload.get("readiness", {}).get("active_driver_count", 0),
        },
        "readiness": last_payload.get("readiness", {}),
    }


def bench_baseline_subprocess() -> dict:
    """External baseline: traditional Python subprocess orchestration (lspci, lsusb, lsblk, ip)."""
    samples = []
    for _ in range(N_RUNS):
        t0 = time.perf_counter()
        run(["lspci"], check=False)
        run(["lsusb"], check=False)
        run(["lsblk", "-J"], check=False)
        run(["ip", "-j", "addr"], check=False)
        run(["uname", "-r"], check=False)
        t1 = time.perf_counter()
        samples.append((t1 - t0) * 1000.0)
    return {"stats": summarize(samples), "samples_ms": [round(x, 3) for x in samples]}


def bench_concurrency_wos_cli() -> dict:
    conc_results = {}
    for c in CONCURRENCY_LEVELS:
        def worker(_: int) -> float:
            t0 = time.perf_counter()
            run([str(WOS_BIN), "hw", "scan", "--json"])
            return (time.perf_counter() - t0) * 1000.0

        t_wall_0 = time.perf_counter()
        with ThreadPoolExecutor(max_workers=c) as ex:
            latencies = list(ex.map(worker, range(c)))
        wall_s = time.perf_counter() - t_wall_0
        conc_results[str(c)] = {
            "concurrency": c,
            "wall_time_ms": round(wall_s * 1000.0, 3),
            "throughput_rps": round(c / wall_s, 2),
            "latency": summarize(latencies),
        }
    return conc_results


def bench_pyo3_and_mcp_in_container() -> dict:
    """Measure PyO3 wos_sys.scan_hardware() and wos-mcp JSON-RPC inside wisrovi/wos:v0.1.0-python3.15."""
    py_script = """
import json, time, statistics, wos_sys
from wos_runtime.mcp_server import handle_request

def summarize(vals):
    s = sorted(vals)
    n = len(s)
    return {
        "n": n, "min_ms": round(s[0], 3), "max_ms": round(s[-1], 3),
        "mean_ms": round(statistics.mean(s), 3),
        "std_ms": round(statistics.stdev(s), 3),
        "p50_ms": round(statistics.median(s), 3),
        "p95_ms": round(s[min(n-1, int(0.95*n))], 3),
        "p99_ms": round(s[min(n-1, int(0.99*n))], 3),
    }

pyo3_ms = []
for _ in range(30):
    t0 = time.perf_counter()
    _ = wos_sys.scan_hardware()
    pyo3_ms.append((time.perf_counter() - t0) * 1000.0)

mcp_scan_ms = []
for i in range(30):
    t0 = time.perf_counter()
    resp = handle_request({"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": "wos_scan_hardware", "arguments": {}}})
    mcp_scan_ms.append((time.perf_counter() - t0) * 1000.0)

mcp_check_ms = []
for i in range(30):
    t0 = time.perf_counter()
    resp = handle_request({"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": "wos_check_project", "arguments": {"profile": "neuralforge-mlops"}}})
    mcp_check_ms.append((time.perf_counter() - t0) * 1000.0)

err_resp = handle_request({"jsonrpc": "2.0", "id": 999, "method": "tools/call", "params": {"name": "wos_check_project", "arguments": {"profile": "../../etc/passwd"}}})
print(json.dumps({
    "pyo3_wos_sys": summarize(pyo3_ms),
    "mcp_wos_scan_hardware": summarize(mcp_scan_ms),
    "mcp_wos_check_project": summarize(mcp_check_ms),
    "failure_mode_invalid_profile": err_resp,
}))
"""
    res = run(
        [
            "docker", "run", "--rm", "--entrypoint", "python3",
            "-v", "/sys:/sys:ro",
            "wisrovi/wos:v0.1.0-python3.15", "-c", py_script,
        ]
    )
    return json.loads(res.stdout)


def main() -> None:
    env = capture_environment()
    (OUT_DIR / "environment.json").write_text(json.dumps(env, indent=2), encoding="utf-8")

    data = {
        "environment": env,
        "rust_wos_hw_cli": bench_wos_cli_rust(),
        "baseline_subprocess": bench_baseline_subprocess(),
        "concurrency_wos_cli": bench_concurrency_wos_cli(),
        "container_pyo3_and_mcp": bench_pyo3_and_mcp_in_container(),
    }
    (OUT_DIR / "bench_paper_idi1.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    print("[bench_paper_idi1] Done -> bench_paper_idi1.json")


if __name__ == "__main__":
    main()

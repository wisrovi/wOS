#!/usr/bin/env python3
"""Real-world empirical benchmark for paper_id1: wos-desktop (:8899)
HTTP/API latency, concurrency (1,5,10,25), CSRF X-WOS-Token enforcement,
and path-traversal confinement against live Rust wos-desktop binary.
"""

from __future__ import annotations

import json
import os
import platform
import statistics
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
REPO_ROOT = OUT_DIR.parents[3]
DESKTOP_BIN = REPO_ROOT / "target" / "release" / "wos-desktop"
N_RUNS = 30
CONCURRENCY_LEVELS = [1, 5, 10, 25]
TEST_PORT = 18899
TEST_TOKEN = "wos-bench-token-98765"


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


def http_req(path: str, method: str = "GET", body: dict | None = None, token: str | None = None) -> tuple[int, float, int]:
    url = f"http://127.0.0.1:{TEST_PORT}{path}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if token is not None:
        headers["X-WOS-Token"] = token
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            raw = resp.read()
            return resp.status, (time.perf_counter() - t0) * 1000.0, len(raw)
    except urllib.error.HTTPError as err:
        raw = err.read()
        return err.code, (time.perf_counter() - t0) * 1000.0, len(raw)


def main() -> None:
    env_meta = {
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "hostname": platform.node(),
        "kernel": subprocess.check_output(["uname", "-r"], text=True).strip(),
        "arch": platform.machine(),
        "cpu_model": subprocess.check_output(["sh", "-c", "lscpu | awk -F: '/Model name/{print $2}' | xargs"], text=True).strip(),
        "cpu_cores": os.cpu_count(),
        "rustc_version": subprocess.check_output(["rustc", "--version"], text=True).strip(),
        "wos_git_sha": subprocess.check_output(["git", "-C", str(REPO_ROOT), "rev-parse", "--short", "HEAD"], text=True).strip(),
        "binary_size_bytes": DESKTOP_BIN.stat().st_size,
        "n_runs": N_RUNS,
    }
    (OUT_DIR / "environment.json").write_text(json.dumps(env_meta, indent=2), encoding="utf-8")

    with tempfile.TemporaryDirectory() as state_dir:
        proc_env = os.environ.copy()
        proc_env["WOS_GUI_PORT"] = str(TEST_PORT)
        proc_env["WOS_SESSION_TOKEN"] = TEST_TOKEN
        proc_env["WOS_STATE_DIR"] = state_dir
        proc = subprocess.Popen([str(DESKTOP_BIN)], env=proc_env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            # Wait for port ready
            for _ in range(40):
                try:
                    code, _, _ = http_req("/api/status")
                    if code == 200:
                        break
                except Exception:
                    time.sleep(0.05)

            # 1. Endpoint latencies (N=30)
            endpoints = {}
            for name, path, method, body, tok in [
                ("get_index_html", "/", "GET", None, None),
                ("get_api_status", "/api/status", "GET", None, None),
                ("get_api_hardware", "/api/hardware", "GET", None, None),
                ("get_api_files_opt", "/api/files?dir=/opt/wos", "GET", None, None),
                ("post_api_calc_valid", "/api/calc", "POST", {"expr": "2*(3+4)"}, TEST_TOKEN),
                ("post_api_calc_no_csrf", "/api/calc", "POST", {"expr": "2*(3+4)"}, None),
                ("get_traversal_blocked", "/api/files?dir=/etc/passwd", "GET", None, None),
            ]:
                latencies = []
                statuses = set()
                sizes = set()
                for _ in range(N_RUNS):
                    st, ms, sz = http_req(path, method=method, body=body, token=tok)
                    statuses.add(st)
                    sizes.add(sz)
                    latencies.append(ms)
                endpoints[name] = {
                    "http_statuses": sorted(statuses),
                    "payload_bytes": sorted(sizes)[0],
                    "latency": summarize(latencies),
                }

            # 2. Concurrency scaling on /api/calc (with CSRF token) and /api/status
            concurrency = {}
            for c in CONCURRENCY_LEVELS:
                def worker(_: int) -> float:
                    st, ms, _ = http_req("/api/calc", method="POST", body={"expr": "42*1024+7"}, token=TEST_TOKEN)
                    assert st == 200, f"Unexpected status {st}"
                    return ms

                t0 = time.perf_counter()
                with ThreadPoolExecutor(max_workers=c) as ex:
                    lats = list(ex.map(worker, range(c)))
                wall_s = time.perf_counter() - t0
                concurrency[str(c)] = {
                    "concurrency": c,
                    "wall_time_ms": round(wall_s * 1000.0, 3),
                    "throughput_rps": round(c / wall_s, 2),
                    "latency": summarize(lats),
                }

            result = {
                "environment": env_meta,
                "endpoints": endpoints,
                "concurrency_post_calc": concurrency,
            }
            (OUT_DIR / "bench_paper_id1.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
            print("[bench_paper_id1] Done -> bench_paper_id1.json")
        finally:
            proc.terminate()
            proc.wait(timeout=5)


if __name__ == "__main__":
    main()

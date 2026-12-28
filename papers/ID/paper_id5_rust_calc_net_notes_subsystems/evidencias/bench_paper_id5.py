#!/usr/bin/env python3
"""Real-world empirical benchmark for paper_id5: Dependency-free Rust subsystems
inside wos-desktop (calc.rs, net.rs, /api/notes persistence).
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
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
REPO_ROOT = OUT_DIR.parents[3]
DESKTOP_BIN = REPO_ROOT / "target" / "release" / "wos-desktop"
N_RUNS = 30
TEST_PORT = 18905
TEST_TOKEN = "wos-id5-token-54321"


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


def http_req(path: str, method: str = "GET", body: dict | None = None, token: str | None = None) -> tuple[int, float, dict]:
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
            raw = resp.read().decode("utf-8")
            return resp.status, (time.perf_counter() - t0) * 1000.0, json.loads(raw)
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = {"raw": raw}
        return err.code, (time.perf_counter() - t0) * 1000.0, parsed


def main() -> None:
    env_meta = {
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "hostname": platform.node(),
        "kernel": subprocess.check_output(["uname", "-r"], text=True).strip(),
        "arch": platform.machine(),
        "rustc_version": subprocess.check_output(["rustc", "--version"], text=True).strip(),
        "wos_git_sha": subprocess.check_output(["git", "-C", str(REPO_ROOT), "rev-parse", "--short", "HEAD"], text=True).strip(),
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
            for _ in range(40):
                try:
                    st, _, _ = http_req("/api/status")
                    if st == 200:
                        break
                except Exception:
                    time.sleep(0.05)

            # 1. calc.rs N=30
            calc_vals = []
            calc_sample = {}
            for _ in range(N_RUNS):
                st, ms, res = http_req("/api/calc", "POST", {"expr": "(128*4)+255/5"}, TEST_TOKEN)
                assert st == 200
                calc_vals.append(ms)
                calc_sample = res

            # Invalid expr edge case
            st_bad_calc, _, res_bad_calc = http_req("/api/calc", "POST", {"expr": "1/0"}, TEST_TOKEN)

            # 2. net.rs N=30
            net_vals = []
            net_sample = {}
            for _ in range(N_RUNS):
                st, ms, res = http_req("/api/net/status", "GET")
                assert st == 200
                net_vals.append(ms)
                net_sample = res

            # Invalid SSID injection edge case
            st_bad_ssid, _, res_bad_ssid = http_req("/api/net/wifi/connect", "POST", {"ssid": "evil;rm -rf /", "password": "test"}, TEST_TOKEN)

            # 3. notes persistence N=30 write + read
            notes_w = []
            notes_r = []
            for i in range(N_RUNS):
                st, ms, _ = http_req("/api/notes", "POST", {"content": f"wOS note #{i}: deterministic test"}, TEST_TOKEN)
                assert st == 200
                notes_w.append(ms)
                st2, ms2, _ = http_req("/api/notes", "GET")
                assert st2 == 200
                notes_r.append(ms2)

            # 4. Baseline: Python eval() vs Rust calc.rs
            py_eval_vals = []
            for _ in range(N_RUNS):
                t0 = time.perf_counter()
                subprocess.run(["python3", "-c", "v=(128*4)+255/5; print(int(v), hex(int(v)), bin(int(v)))"], capture_output=True, check=True)
                py_eval_vals.append((time.perf_counter() - t0) * 1000.0)

            data = {
                "environment": env_meta,
                "calc_rust_api": {"latency": summarize(calc_vals), "sample": calc_sample},
                "calc_python_subprocess_baseline": summarize(py_eval_vals),
                "net_status_api": {"latency": summarize(net_vals), "sample_keys": sorted(net_sample.keys())},
                "notes_write_api": summarize(notes_w),
                "notes_read_api": summarize(notes_r),
                "edge_cases": {
                    "calc_div_zero": {"http": st_bad_calc, "resp": res_bad_calc},
                    "net_invalid_ssid": {"http": st_bad_ssid, "resp": res_bad_ssid},
                },
            }
            (OUT_DIR / "bench_paper_id5.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
            print("[bench_paper_id5] Done -> bench_paper_id5.json")
        finally:
            proc.terminate()
            proc.wait(timeout=5)


if __name__ == "__main__":
    main()

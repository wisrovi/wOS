#!/usr/bin/env python3
"""Real-world empirical benchmark for paper_id2: Pure-Rust wos-browser
& apply_brave_shields vs. local Python/HTTP baseline.
"""

from __future__ import annotations

import http.server
import json
import os
import platform
import statistics
import subprocess
import threading
import time
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
REPO_ROOT = OUT_DIR.parents[3]
BROWSER_BIN = REPO_ROOT / "target" / "release" / "wos-browser"
WOS_HTML = REPO_ROOT / "docs" / "index.html"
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
        "binary_size_bytes": BROWSER_BIN.stat().st_size,
        "n_runs": N_RUNS,
    }
    (OUT_DIR / "environment.json").write_text(json.dumps(env_meta, indent=2), encoding="utf-8")

    # Serve docs/ locally over HTTP to measure pure-Rust parse/fetch deterministically without WAN jitter
    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(REPO_ROOT / "docs"), **kwargs)
        def log_message(self, format, *args):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
    port = srv.server_address[1]
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()

    try:
        local_url = f"http://127.0.0.1:{port}/index.html"
        rust_ms = []
        for _ in range(N_RUNS):
            t0 = time.perf_counter()
            subprocess.run([str(BROWSER_BIN), local_url], capture_output=True, check=True)
            rust_ms.append((time.perf_counter() - t0) * 1000.0)

        # Baseline: curl + Python html.parser
        py_ms = []
        for _ in range(N_RUNS):
            t0 = time.perf_counter()
            subprocess.run(
                ["python3", "-c", f"import urllib.request, html.parser; p=html.parser.HTMLParser(); p.feed(urllib.request.urlopen('{local_url}').read().decode('utf-8'))"],
                capture_output=True,
                check=True,
            )
            py_ms.append((time.perf_counter() - t0) * 1000.0)

        # Edge cases: invalid schemes (javascript:, file://)
        edge_cases = {}
        for scheme_url in ["javascript:alert(1)", "file:///etc/passwd", "data:text/html,hi"]:
            res = subprocess.run([str(BROWSER_BIN), scheme_url], capture_output=True, text=True)
            edge_cases[scheme_url] = {
                "exit_code": res.returncode,
                "stderr": res.stderr.strip()[:120],
            }

        # Run cargo test -p wos-browser to record unit test pass count
        ct = subprocess.run(["cargo", "test", "--manifest-path", str(REPO_ROOT / "Cargo.toml"), "-p", "wos-browser"], capture_output=True, text=True, check=True)

        data = {
            "environment": env_meta,
            "local_html_bytes": WOS_HTML.stat().st_size,
            "wos_browser_local_fetch": summarize(rust_ms),
            "baseline_python_htmlparser": summarize(py_ms),
            "scheme_rejection_edge_cases": edge_cases,
            "cargo_test_output_tail": ct.stdout.strip().splitlines()[-3:],
        }
        (OUT_DIR / "bench_paper_id2.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
        print("[bench_paper_id2] Done -> bench_paper_id2.json")
    finally:
        srv.shutdown()


if __name__ == "__main__":
    main()

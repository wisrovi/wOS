#!/usr/bin/env python3
"""Real-world empirical benchmark for paper_idi3: AI-Native OS Orchestration
via wos-mcp JSON-RPC 2.0 stdio roundtrip + 5 TOML contracts + 21 Agentic Skills.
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

    # 1. Measure real stdio JSON-RPC 2.0 session inside wisrovi/wos:v0.1.0-python3.15
    # Sending 30x (initialize, tools/list, wos_system_status, wos_scan_hardware, 5x wos_check_project) over a persistent stdio pipe
    session_script = """
import json, subprocess, time, statistics

proc = subprocess.Popen(
    ["python3", "-m", "wos_runtime.mcp_server"],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
)

def rpc(req):
    t0 = time.perf_counter()
    proc.stdin.write(json.dumps(req) + "\\n")
    proc.stdin.flush()
    line = proc.stdout.readline()
    dt = (time.perf_counter() - t0) * 1000.0
    return dt, json.loads(line)

def summ(vals):
    s = sorted(vals)
    n = len(s)
    return {"n": n, "min_ms": round(s[0],3), "max_ms": round(s[-1],3),
            "mean_ms": round(statistics.mean(s),3), "std_ms": round(statistics.stdev(s),3),
            "p50_ms": round(statistics.median(s),3), "p95_ms": round(s[min(n-1,int(0.95*n))],3),
            "p99_ms": round(s[min(n-1,int(0.99*n))],3)}

init_ms, list_ms, status_ms, scan_ms = [], [], [], []
profile_ms = {p: [] for p in ["suite-wisrovi", "neuralforge-mlops", "esp32-aura-iot", "data-fabric", "process-audio"]}
profile_ready = {}

for i in range(30):
    dt, _ = rpc({"jsonrpc":"2.0","id":1,"method":"initialize","params":{}})
    init_ms.append(dt)
    dt, _ = rpc({"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}})
    list_ms.append(dt)
    dt, _ = rpc({"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"wos_system_status","arguments":{}}})
    status_ms.append(dt)
    dt, _ = rpc({"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"wos_scan_hardware","arguments":{}}})
    scan_ms.append(dt)
    for idx, p in enumerate(profile_ms):
        dt, resp = rpc({"jsonrpc":"2.0","id":10+idx,"method":"tools/call","params":{"name":"wos_check_project","arguments":{"profile":p}}})
        profile_ms[p].append(dt)
        if i == 0:
            payload = json.loads(resp["result"]["content"][0]["text"])
            profile_ready[p] = payload["ready"]

dt_err, err_resp = rpc({"jsonrpc":"2.0","id":999,"method":"tools/call","params":{"name":"nonexistent_tool","arguments":{}}})
_, err_prof = rpc({"jsonrpc":"2.0","id":1000,"method":"tools/call","params":{"name":"wos_check_project","arguments":{"profile":"nonexistent-profile"}}})
proc.stdin.write("{bad_json\\n")
proc.stdin.flush()
err_parse = json.loads(proc.stdout.readline())
proc.terminate()
proc.wait(timeout=3)

posix_ms = []
for _ in range(30):
    t0 = time.perf_counter()
    subprocess.run(["sh", "-c", "uname -a >/dev/null && nproc >/dev/null && ls /usr/local/bin >/dev/null"], check=True)
    posix_ms.append((time.perf_counter() - t0) * 1000.0)

print(json.dumps({
    "initialize": summ(init_ms),
    "tools_list": summ(list_ms),
    "wos_system_status": summ(status_ms),
    "wos_scan_hardware": summ(scan_ms),
    "posix_shell_scrape": summ(posix_ms),
    "profiles": {p: {"latency": summ(v), "ready": profile_ready[p]} for p, v in profile_ms.items()},
    "unknown_tool_error": err_resp,
    "unknown_profile_error": err_prof,
    "parse_error": err_parse,
}))
"""
    res = subprocess.check_output(
        [
            "docker", "run", "--rm", "--entrypoint", "python3",
            "-v", "/sys:/sys:ro",
            "-v", f"{REPO_ROOT / 'profiles'}:/opt/wos/profiles:ro",
            "wisrovi/wos:v0.1.0-python3.15", "-c", session_script,
        ],
        text=True,
    )
    mcp_data = json.loads(res)

    # 2. Measure actual .agents/skills/ inventory in repo
    skills_dir = REPO_ROOT / ".agents" / "skills"
    skills = sorted(p.parent.name for p in skills_dir.glob("*/SKILL.md"))
    skill_bytes = sum((skills_dir / s / "SKILL.md").stat().st_size for s in skills)

    data = {
        "environment": env_meta,
        "mcp_stdio_session": mcp_data,
        "agentic_skills": {
            "count": len(skills),
            "total_bytes": skill_bytes,
            "skills": skills,
        },
    }
    (OUT_DIR / "bench_paper_idi3.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    print("[bench_paper_idi3] Done -> bench_paper_idi3.json")


if __name__ == "__main__":
    main()

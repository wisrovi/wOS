#!/usr/bin/env python3
"""Real benchmark for paper_idi4: Multi-edition QA verification & audiovisual twin artifacts in wOS."""
import json
import os
import platform
import shutil
import statistics
import subprocess
import time
from pathlib import Path

ROOT = Path("/home/william.rodriguez/Documents/w_libraries/w_libraries/wOS")
EVID = ROOT / "papers/IDI/paper_idi4_automated_qa_and_audiovisual_twin/evidencias"
EVID.mkdir(parents=True, exist_ok=True)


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
    git_hash = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], text=True).strip()
    py_ver = subprocess.check_output(["python3", "--version"], text=True).strip()
    docker_ver = subprocess.check_output(["docker", "--version"], text=True).strip()

    # 1. Start a persistent wisrovi/wos:v0.1.0-python3.15 container to measure N=30 pytest runs & verify_wos.sh
    cid = subprocess.check_output(
        ["docker", "run", "-d", "--rm", "--entrypoint", "sleep", "wisrovi/wos:v0.1.0-python3.15", "300"],
        text=True,
    ).strip()

    try:
        suite_files = ["test_wos_runtime.py", "test_security_and_functional.py", "test_desktop_gui.py"]
        pytest_n30 = {}
        for sf in suite_files:
            times = []
            last_line = ""
            for _ in range(30):
                t0 = time.perf_counter()
                p = subprocess.run(
                    ["docker", "exec", cid, "pytest", "-q", f"/opt/wos/tests/{sf}"],
                    capture_output=True, text=True,
                )
                times.append((time.perf_counter() - t0) * 1000.0)
                last_line = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else ""
            pytest_n30[sf] = {"summary": last_line, "latency_ms": stats(times)}

        full_times = []
        full_summary = ""
        for _ in range(30):
            t0 = time.perf_counter()
            p = subprocess.run(
                ["docker", "exec", cid, "pytest", "-q", "/opt/wos/tests"],
                capture_output=True, text=True,
            )
            full_times.append((time.perf_counter() - t0) * 1000.0)
            full_summary = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else ""
    finally:
        subprocess.run(["docker", "stop", "-t", "1", cid], capture_output=True)

    # 2. Cargo workspace test N=30
    cargo_times = []
    for _ in range(30):
        t0 = time.perf_counter()
        subprocess.run(["cargo", "test", "--workspace", "--quiet"], cwd=str(ROOT), capture_output=True, check=True)
        cargo_times.append((time.perf_counter() - t0) * 1000.0)

    # 3. Audit real MP4 audiovisual twin artifacts in wOS/media/
    has_ffprobe = shutil.which("ffprobe") is not None
    mp4_files = sorted((ROOT / "media").rglob("*.mp4"))
    videos = []
    for vf in mp4_files:
        entry = {
            "name": vf.name,
            "rel_path": str(vf.relative_to(ROOT)),
            "size_bytes": vf.stat().st_size,
            "size_mb": round(vf.stat().st_size / (1024 * 1024), 3),
        }
        if has_ffprobe:
            pr = subprocess.run(
                ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(vf)],
                capture_output=True, text=True,
            )
            if pr.returncode == 0:
                meta = json.loads(pr.stdout)
                fmt = meta.get("format", {})
                vstream = next((s for s in meta.get("streams", []) if s.get("codec_type") == "video"), {})
                entry["duration_s"] = round(float(fmt.get("duration", 0.0)), 2)
                entry["width"] = vstream.get("width", 0)
                entry["height"] = vstream.get("height", 0)
                entry["codec"] = vstream.get("codec_name", "")
        videos.append(entry)

    result = {
        "git_commit": git_hash,
        "pytest_full_n30": {"summary": full_summary, "latency_ms": stats(full_times)},
        "pytest_by_file_n30": pytest_n30,
        "cargo_test_workspace_n30": stats(cargo_times),
        "audiovisual_twin": {
            "ffprobe_available": has_ffprobe,
            "mp4_count": len(videos),
            "total_size_mb": round(sum(v["size_bytes"] for v in videos) / (1024 * 1024), 2),
            "total_duration_s": round(sum(v.get("duration_s", 0.0) for v in videos), 2),
            "videos": videos,
        },
        "scripts": {
            "verify_wos_sh_lines": len((ROOT / "scripts/verify_wos.sh").read_text().splitlines()),
            "produce_15_videos_lines": len((ROOT / "scripts/produce_15_videos.py").read_text().splitlines()),
            "produce_15_videos_bytes": (ROOT / "scripts/produce_15_videos.py").stat().st_size,
        },
    }
    (EVID / "bench_paper_idi4.json").write_text(json.dumps(result, indent=2))
    (EVID / "environment.json").write_text(json.dumps({
        "os": platform.platform(),
        "kernel": platform.release(),
        "arch": platform.machine(),
        "python": py_ver,
        "docker": docker_ver,
        "git_commit": git_hash,
        "n_iterations": 30,
    }, indent=2))
    print("bench_paper_idi4.json updated successfully")


if __name__ == "__main__":
    main()

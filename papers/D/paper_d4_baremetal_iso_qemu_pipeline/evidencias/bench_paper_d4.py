#!/usr/bin/env python3
"""Real benchmark for paper_d4: Container-to-initramfs packaging & bare-metal artifact audit in wOS."""
import json
import os
import platform
import shutil
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path("/home/william.rodriguez/Documents/w_libraries/w_libraries/wOS")
EVID = ROOT / "papers/D/paper_d4_baremetal_iso_qemu_pipeline/evidencias"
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
    docker_ver = subprocess.check_output(["docker", "--version"], text=True).strip()

    # 1. Audit baremetal/ files
    bm_files = {}
    for p in sorted((ROOT / "baremetal").glob("*")):
        if p.is_file():
            bm_files[p.name] = {
                "bytes": p.stat().st_size,
                "lines": len(p.read_text(errors="replace").splitlines()),
            }

    # 2. Check host bare-metal toolchain availability honestly
    tools = {
        "grub-mkrescue": shutil.which("grub-mkrescue") is not None,
        "xorriso": shutil.which("xorriso") is not None,
        "qemu-system-x86_64": shutil.which("qemu-system-x86_64") is not None,
        "cpio": shutil.which("cpio") is not None,
        "gzip": shutil.which("gzip") is not None,
    }

    # 3. Export real wisrovi/wos:v0.1.0-lite rootfs once & benchmark N=30 initramfs cpio+gzip packaging on core binaries
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        cid = subprocess.check_output(["docker", "create", "wisrovi/wos:v0.1.0-lite", "sh"], text=True).strip()
        try:
            tar_path = tmp_path / "wos-lite-rootfs.tar"
            t0 = time.perf_counter()
            subprocess.run(["docker", "export", "-o", str(tar_path), cid], check=True)
            export_ms = (time.perf_counter() - t0) * 1000.0
            tar_bytes = tar_path.stat().st_size
        finally:
            subprocess.run(["docker", "rm", cid], capture_output=True)

        # Extract core rootfs (usr/local/bin + baremetal init) for N=30 cpio+gzip initramfs packaging
        stage_dir = tmp_path / "initramfs_stage"
        stage_dir.mkdir()
        subprocess.run(["tar", "-xf", str(tar_path), "-C", str(stage_dir), "usr/local/bin"], check=True)
        shutil.copy2(ROOT / "baremetal/initramfs_init.sh", stage_dir / "init")
        file_list = sorted(str(p.relative_to(stage_dir)) for p in stage_dir.rglob("*") if p.is_file() or p.is_symlink())
        raw_stage_bytes = sum(p.stat().st_size for p in stage_dir.rglob("*") if p.is_file() and not p.is_symlink())

        cpio_list_input = "\n".join(file_list) + "\n"
        cpio_gzip_levels = {}
        for lvl in ["1", "6", "9"]:
            times = []
            out_bytes = 0
            for _ in range(30):
                out_gz = tmp_path / f"initramfs_lvl{lvl}.cpio.gz"
                ts = time.perf_counter()
                p1 = subprocess.Popen(
                    ["cpio", "-o", "-H", "newc", "--quiet"],
                    cwd=str(stage_dir), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                )
                p2 = subprocess.Popen(["gzip", f"-{lvl}"], stdin=p1.stdout, stdout=subprocess.PIPE)
                p1.stdout.close()
                p1.stdin.write(cpio_list_input.encode())
                p1.stdin.close()
                gz_data, _ = p2.communicate()
                p1.wait()
                times.append((time.perf_counter() - ts) * 1000.0)
                out_bytes = len(gz_data)
            cpio_gzip_levels[f"gzip_{lvl}"] = {
                "compressed_bytes": out_bytes,
                "compressed_mb": round(out_bytes / (1024 * 1024), 3),
                "ratio": round(raw_stage_bytes / out_bytes, 3),
                "latency_ms": stats(times),
            }

    result = {
        "git_commit": git_hash,
        "baremetal_files": bm_files,
        "host_tools": tools,
        "docker_export": {
            "image": "wisrovi/wos:v0.1.0-lite",
            "tar_bytes": tar_bytes,
            "tar_mb": round(tar_bytes / (1024 * 1024), 2),
            "export_ms": round(export_ms, 3),
        },
        "initramfs_core_stage": {
            "files_count": len(file_list),
            "raw_bytes": raw_stage_bytes,
            "raw_mb": round(raw_stage_bytes / (1024 * 1024), 3),
        },
        "cpio_gzip_n30": cpio_gzip_levels,
    }
    (EVID / "bench_paper_d4.json").write_text(json.dumps(result, indent=2))
    (EVID / "environment.json").write_text(json.dumps({
        "os": platform.platform(),
        "kernel": platform.release(),
        "arch": platform.machine(),
        "docker": docker_ver,
        "git_commit": git_hash,
        "n_iterations": 30,
    }, indent=2))
    print("bench_paper_d4.json written successfully")


if __name__ == "__main__":
    main()

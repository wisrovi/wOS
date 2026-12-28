#!/usr/bin/env python3
"""Real benchmark for paper_idi2: AES-256-GCM + Ed25519 + memfd_create in-memory model loading vs disk I/O."""
import ctypes
import json
import os
import platform
import resource
import statistics
import subprocess
import tempfile
import time
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path("/home/william.rodriguez/Documents/w_libraries/w_libraries/wOS")
EVID = ROOT / "papers/IDI/paper_idi2_wprotect_memfd_edge_ai/evidencias"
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


def memfd_create_linux(name: str) -> int:
    libc = ctypes.CDLL("libc.so.6", use_errno=True)
    SYS_memfd_create = 319  # x86_64 Linux syscall number
    fd = libc.syscall(SYS_memfd_create, name.encode("utf-8"), 1)  # MFD_CLOEXEC=1
    if fd < 0:
        raise OSError(ctypes.get_errno(), "memfd_create failed")
    return fd


def main():
    git_hash = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], text=True).strip()
    py_ver = subprocess.check_output(["python3", "--version"], text=True).strip()

    # 1. Verify kernel hardening primitives on live Linux host (RLIMIT_CORE=0, PR_SET_DUMPABLE=0)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    rlim_core = resource.getrlimit(resource.RLIMIT_CORE)
    libc = ctypes.CDLL("libc.so.6")
    PR_SET_DUMPABLE = 4
    PR_GET_DUMPABLE = 3
    libc.prctl(PR_SET_DUMPABLE, 0, 0, 0, 0)
    dumpable_after = libc.prctl(PR_GET_DUMPABLE, 0, 0, 0, 0)

    # 2. Verify Python 3.15.3 native os.memfd_create inside wisrovi/wos:v0.1.0-python3.15
    py315_probe = subprocess.check_output(
        ["docker", "run", "--rm", "--entrypoint", "python3", "wisrovi/wos:v0.1.0-python3.15", "-c",
         "import os, sys; fd=os.memfd_create('wos_wenc'); os.write(fd, b'WENC\\x02'); print(sys.version.split()[0], fd); os.close(fd)"],
        text=True,
    ).strip()

    # 3. Benchmark N=30 AES-256-GCM (WENC\x02) + Ed25519 + memfd_create vs /tmp plaintext disk baseline
    payload_sizes_mb = [1, 8, 32]
    key = AESGCM.generate_key(bit_length=256)
    aesgcm = AESGCM(key)
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key()

    benchmarks = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for mb in payload_sizes_mb:
            raw_bytes = os.urandom(mb * 1024 * 1024)
            nonce = os.urandom(12)
            ct = aesgcm.encrypt(nonce, raw_bytes, b"WENC\x02")
            sig = priv.sign(ct)

            memfd_times = []
            disk_times = []
            for _ in range(30):
                # In-memory: Ed25519 verify + AES-256-GCM decrypt + memfd_create write + readback
                t0 = time.perf_counter()
                pub.verify(sig, ct)
                pt = aesgcm.decrypt(nonce, ct, b"WENC\x02")
                fd = memfd_create_linux(f"wenc_{mb}mb")
                try:
                    os.write(fd, pt)
                    os.lseek(fd, 0, os.SEEK_SET)
                    _ = os.read(fd, len(pt))
                finally:
                    os.close(fd)
                memfd_times.append((time.perf_counter() - t0) * 1000.0)

                # Plaintext disk baseline: write /tmp + readback + unlink
                fpath = tmp_path / f"plain_{mb}mb.bin"
                t1 = time.perf_counter()
                fpath.write_bytes(raw_bytes)
                _ = fpath.read_bytes()
                fpath.unlink()
                disk_times.append((time.perf_counter() - t1) * 1000.0)

            benchmarks[f"{mb}MB"] = {
                "ciphertext_bytes": len(ct),
                "wenc_memfd_ms": stats(memfd_times),
                "disk_plaintext_ms": stats(disk_times),
            }

    result = {
        "git_commit": git_hash,
        "hardening": {
            "rlimit_core": list(rlim_core),
            "pr_get_dumpable_after_set0": dumpable_after,
            "wos_python315_memfd_probe": py315_probe,
        },
        "benchmarks_n30": benchmarks,
    }
    (EVID / "bench_paper_idi2.json").write_text(json.dumps(result, indent=2))
    (EVID / "environment.json").write_text(json.dumps({
        "os": platform.platform(),
        "kernel": platform.release(),
        "arch": platform.machine(),
        "python_host": py_ver,
        "git_commit": git_hash,
        "n_iterations": 30,
    }, indent=2))
    print("bench_paper_idi2.json written successfully")


if __name__ == "__main__":
    main()

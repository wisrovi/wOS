"""wOS Python 3.15.3 Orchestrator: bridges Rust `wos_sys` with Wisrovi project profiles."""

from __future__ import annotations

import argparse
import json
import platform
import re
import subprocess
import sys
import time
from typing import Any

import wos_sys

from wos_runtime.profiles import load_profiles, validate_profile_hardware

_PROFILE_NAME_RE = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")


def get_system_status() -> dict[str, Any]:
    """Collects live OS, Python 3.15.3, and Rust hardware/driver status."""
    manifest = wos_sys.scan_hardware()
    profiles = load_profiles()
    readiness = {
        name: validate_profile_hardware(prof, manifest)
        for name, prof in profiles.items()
    }
    return {
        "os": "wOS",
        "version": "0.1.0",
        "python_version": platform.python_version(),
        "architecture": manifest.get("architecture"),
        "kernel_release": manifest.get("kernel_release"),
        "active_driver_count": manifest.get("readiness", {}).get("active_driver_count", 0),
        "gpus": len(manifest.get("gpus", [])),
        "serial_devices": len(manifest.get("serial_devices", [])),
        "audio_devices": len(manifest.get("audio_devices", [])),
        "network_interfaces": len(manifest.get("network_interfaces", [])),
        "profiles": readiness,
    }


def run_profile_probe(profile_name: str) -> int:
    """Validates hardware readiness and executes the profile probe command."""
    if not _PROFILE_NAME_RE.match(profile_name):
        print(f"[wos-runtime] Invalid profile name '{profile_name}'.", file=sys.stderr)
        return 2
    profiles = load_profiles()
    if profile_name not in profiles:
        print(f"[wos-runtime] Unknown profile '{profile_name}'. Available: {', '.join(profiles)}", file=sys.stderr)
        return 2

    profile = profiles[profile_name]
    manifest = wos_sys.scan_hardware()
    check = validate_profile_hardware(profile, manifest)

    print(f"[wos-runtime] Profile: {profile.name} ({profile.category})")
    print(f"[wos-runtime] Python:  {platform.python_version()}")
    print(f"[wos-runtime] Packages: {', '.join(profile.packages)}")
    print(f"[wos-runtime] Matched drivers: {', '.join(check['matched_drivers']) or 'none'}")

    if not check["ready"]:
        print(
            f"[wos-runtime] Hardware gate NOT satisfied: missing {check['missing_capabilities']}",
            file=sys.stderr,
        )
        return 3

    print(f"[wos-runtime] Hardware gate PASSED. Executing probe: {profile.entrypoint_probe}")
    result = subprocess.run(profile.entrypoint_probe, shell=True, check=False)
    return result.returncode


def daemon_loop() -> None:
    """Lightweight background loop supervised by Rust `wos-init` (PID 1)."""
    status = get_system_status()
    print(
        f"[wos-runtime] daemon active on Python {status['python_version']} | "
        f"{status['active_driver_count']} drivers | {len(status['profiles'])} profiles loaded",
        flush=True,
    )
    while True:
        time.sleep(30)


def main() -> int:
    parser = argparse.ArgumentParser(description="wOS Python 3.15.3 Runtime Orchestrator")
    parser.add_argument("--status", action="store_true", help="Print JSON system & driver status")
    parser.add_argument("--list", action="store_true", help="List registered Wisrovi profiles")
    parser.add_argument("--run", metavar="PROFILE", help="Validate drivers and run a profile probe")
    parser.add_argument("--daemon", action="store_true", help="Run as supervised background daemon")
    args = parser.parse_args()

    if args.status:
        print(json.dumps(get_system_status(), indent=2))
        return 0
    if args.list:
        for name, prof in load_profiles().items():
            print(f"- {name:20s} [{prof.category}] {prof.description}")
        return 0
    if args.run:
        return run_profile_probe(args.run)
    if args.daemon:
        daemon_loop()
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

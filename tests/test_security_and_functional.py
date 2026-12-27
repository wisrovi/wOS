"""Security, isolation, hardware-driver, CLI, and MCP functional tests for wOS."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import wos_sys

from wos_runtime.mcp_server import handle_request
from wos_runtime.orchestrator import get_system_status, run_profile_probe
from wos_runtime.profiles import load_profiles, validate_profile_hardware


def test_security_rejects_malicious_profile_names() -> None:
    """Rejects path traversal and shell metacharacters in profile names."""
    for bad in ["../etc/passwd", "suite;rm -rf /", "a" * 100, "", "foo/bar"]:
        assert run_profile_probe(bad) == 2
        resp = handle_request(
            {
                "jsonrpc": "2.0",
                "id": 99,
                "method": "tools/call",
                "params": {"name": "wos_check_project", "arguments": {"profile": bad}},
            }
        )
        assert "error" in resp
        assert resp["error"]["code"] == -32602


def test_security_mcp_handles_unknown_methods_and_tools_safely() -> None:
    """MCP server must return structured JSON-RPC errors without crashing or leaking tracebacks."""
    resp_method = handle_request({"jsonrpc": "2.0", "id": 10, "method": "system/exec"})
    assert resp_method["error"]["code"] == -32601

    resp_tool = handle_request(
        {
            "jsonrpc": "2.0",
            "id": 11,
            "method": "tools/call",
            "params": {"name": "nonexistent_tool", "arguments": {}},
        }
    )
    assert resp_tool["error"]["code"] == -32601


def test_security_no_hardcoded_secrets_in_runtime() -> None:
    """Verifies no hardcoded tokens or private keys exist in wOS runtime source."""
    runtime_dir = Path("/opt/wos/python/wos_runtime")
    if not runtime_dir.exists():
        return
    forbidden_markers = ["pypi-AgEI", "ovsxat_", "BEGIN RSA PRIVATE KEY", "BEGIN OPENSSH PRIVATE KEY"]
    for py_file in runtime_dir.glob("*.py"):
        content = py_file.read_text(encoding="utf-8")
        for marker in forbidden_markers:
            assert marker not in content, f"Secret marker {marker} found in {py_file}"


def test_functional_cli_hw_scan_json_and_check() -> None:
    """Verifies Rust `wos` CLI binary executes cleanly and outputs valid JSON."""
    res_check = subprocess.run(["wos", "hw", "check"], capture_output=True, text=True, check=False)
    assert res_check.returncode == 0
    assert "wOS Workload Hardware Readiness" in res_check.stdout

    res_scan = subprocess.run(["wos", "hw", "scan", "--json"], capture_output=True, text=True, check=False)
    assert res_scan.returncode == 0
    data = json.loads(res_scan.stdout)
    assert data["readiness"]["active_driver_count"] > 0
    assert len(data["network_interfaces"]) >= 1


def test_functional_mcp_stdio_roundtrip() -> None:
    """Verifies `wos mcp` stdio server end-to-end via subprocess pipe."""
    requests = "\n".join(
        [
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize"}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "wos_scan_hardware", "arguments": {}},
                }
            ),
        ]
    ) + "\n"
    res = subprocess.run(["wos", "mcp"], input=requests, capture_output=True, text=True, check=False)
    assert res.returncode == 0
    lines = [json.loads(line) for line in res.stdout.strip().splitlines() if line.strip()]
    assert len(lines) == 3
    assert lines[0]["result"]["serverInfo"]["name"] == "wos-mcp"
    assert len(lines[1]["result"]["tools"]) == 3
    hw_payload = json.loads(lines[2]["result"]["content"][0]["text"])
    assert "active_drivers" in hw_payload["readiness"]


def test_functional_all_profiles_run_probes_or_gate_cleanly() -> None:
    """Tests every Wisrovi profile against live host hardware."""
    manifest = wos_sys.scan_hardware()
    profiles = load_profiles()
    assert len(profiles) == 5
    for name, prof in profiles.items():
        check = validate_profile_hardware(prof, manifest)
        rc = run_profile_probe(name)
        if check["ready"]:
            assert rc == 0, f"Ready profile {name} failed probe with {rc}"
        else:
            assert rc == 3, f"Unready profile {name} should return hardware-gate code 3, got {rc}"


def test_functional_state_snapshot_exists_when_supervised() -> None:
    """If running under wos-init supervisor, /run/wos/hardware.json must be valid JSON and SSH port 2222 listening."""
    snap = Path(os.environ.get("WOS_STATE_DIR", "/run/wos")) / "hardware.json"
    if snap.exists():
        import socket

        data = json.loads(snap.read_text(encoding="utf-8"))
        assert "readiness" in data
        assert data["kernel_release"]

        ssh_port = int(os.environ.get("WOS_SSH_PORT", "2222"))
        with socket.create_connection(("127.0.0.1", ssh_port), timeout=2) as sock:
            banner = sock.recv(64).decode("utf-8", errors="ignore")
            assert "SSH-2.0-dropbear" in banner


def test_functional_os_essentials_and_zsh_jonathan() -> None:
    """Verifies built-from-scratch OS identity, core tools, and zsh with jonathan theme."""
    import shutil

    os_release = Path("/etc/os-release").read_text(encoding="utf-8")
    assert "ID=wos" in os_release
    for forbidden_distro in ["ubuntu", "debian", "alpine"]:
        assert forbidden_distro not in os_release.lower()

    headless = os.environ.get("WOS_HEADLESS", "0") == "1"
    tools = ["zsh", "vi", "nano", "curl", "git", "dropbear", "dbclient", "dropbearkey", "scp", "ip", "ping", "wget", "ps", "python3", "pip3", "wos", "wos-pkg"]
    if not headless:
        tools.extend(["wos-desktop", "wos-browser"])
    for tool in tools:
        assert shutil.which(tool) is not None, f"Essential OS tool missing: {tool}"
    if headless:
        assert shutil.which("wos-desktop") is None, "GUI binary must not exist in Server edition"
        assert shutil.which("wos-browser") is None, "GUI browser must not exist in Server edition"

    pkg_list = subprocess.run(["wos-pkg", "list"], capture_output=True, text=True, check=True)
    assert "wpokemon-kids" in pkg_list.stdout
    assert "[available]" in pkg_list.stdout

    zshrc = Path("/root/.zshrc")
    assert zshrc.exists(), "/root/.zshrc missing"
    content = zshrc.read_text(encoding="utf-8")
    assert 'ZSH_THEME="jonathan"' in content, "Oh My Zsh jonathan theme not configured"
    assert Path("/root/.oh-my-zsh/themes/jonathan.zsh-theme").exists()

    import curses
    curses.setupterm("xterm-256color")

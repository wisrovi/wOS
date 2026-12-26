"""End-to-end pytest suite for wOS (Rust wos_sys + Python 3.15.3 + Profiles + MCP)."""

from __future__ import annotations

import json
import sys

import wos_sys

from wos_runtime.mcp_server import handle_request
from wos_runtime.orchestrator import get_system_status
from wos_runtime.profiles import load_profiles, validate_profile_hardware


def test_python_version_is_3_15() -> None:
    assert sys.version_info[:2] == (3, 15), f"Expected Python 3.15.x, got {sys.version}"


def test_rust_wos_sys_scan_hardware() -> None:
    manifest = wos_sys.scan_hardware()
    assert "kernel_release" in manifest
    assert "readiness" in manifest
    assert manifest["readiness"]["active_driver_count"] >= 0
    assert isinstance(wos_sys.get_active_drivers(), list)


def test_profiles_load_and_validate() -> None:
    profiles = load_profiles()
    expected = {
        "suite-wisrovi",
        "neuralforge-mlops",
        "process-audio",
        "esp32-aura-iot",
        "data-fabric",
    }
    assert expected.issubset(set(profiles.keys()))

    manifest = wos_sys.scan_hardware()
    suite_check = validate_profile_hardware(profiles["suite-wisrovi"], manifest)
    assert suite_check["ready"] is True


def test_system_status_structure() -> None:
    status = get_system_status()
    assert status["os"] == "wOS"
    assert status["python_version"].startswith("3.15.")
    assert "profiles" in status


def test_mcp_server_protocol() -> None:
    init_resp = handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert init_resp["result"]["serverInfo"]["name"] == "wos-mcp"

    list_resp = handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    tool_names = {t["name"] for t in list_resp["result"]["tools"]}
    assert {"wos_system_status", "wos_scan_hardware", "wos_check_project"} <= tool_names

    call_resp = handle_request(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "wos_system_status", "arguments": {}},
        }
    )
    payload = json.loads(call_resp["result"]["content"][0]["text"])
    assert payload["os"] == "wOS"

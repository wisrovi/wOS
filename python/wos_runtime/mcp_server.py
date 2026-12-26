"""wos-mcp: Model Context Protocol (JSON-RPC 2.0 stdio) server for wOS."""

from __future__ import annotations

import json
import sys
from typing import Any

import wos_sys

from wos_runtime.orchestrator import get_system_status
from wos_runtime.profiles import load_profiles, validate_profile_hardware

TOOLS = [
    {
        "name": "wos_system_status",
        "description": "Return wOS version, Python 3.15.3 version, active kernel drivers, and project readiness.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "wos_scan_hardware",
        "description": "Run live Rust hardware & Linux kernel driver discovery via wos_sys.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "wos_check_project",
        "description": "Validate whether host hardware and drivers satisfy a Wisrovi project profile.",
        "inputSchema": {
            "type": "object",
            "properties": {"profile": {"type": "string"}},
            "required": ["profile"],
        },
    },
]


def handle_request(req: dict[str, Any]) -> dict[str, Any]:
    req_id = req.get("id")
    method = req.get("method")
    params = req.get("params", {}) or {}

    if method == "initialize":
        result = {
            "protocolVersion": "2024-11-05",
            "serverInfo": {"name": "wos-mcp", "version": "0.1.0"},
            "capabilities": {"tools": {}},
        }
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments", {}) or {}
        if name == "wos_system_status":
            payload = get_system_status()
        elif name == "wos_scan_hardware":
            payload = wos_sys.scan_hardware()
        elif name == "wos_check_project":
            profiles = load_profiles()
            prof_name = args.get("profile", "")
            if prof_name not in profiles:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32602, "message": f"Unknown profile: {prof_name}"},
                }
            payload = validate_profile_hardware(profiles[prof_name], wos_sys.scan_hardware())
        else:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Unknown tool: {name}"},
            }
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}]},
        }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            resp = handle_request(req)
        except Exception as exc:  # noqa: BLE001
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

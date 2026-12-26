"""wOS Modern Desktop Environment (HTTP + REST API backed by Rust wos_sys & Python 3.15.3)."""

from __future__ import annotations

import json
import os
import secrets
import subprocess
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import wos_sys

from wos_runtime.orchestrator import get_system_status, run_profile_probe
from wos_runtime.profiles import load_profiles, validate_profile_hardware

STATIC_DIR = Path(__file__).resolve().parent / "static"
ALLOWED_FILE_ROOTS = (Path("/opt/wos"), Path("/etc/wos"), Path("/run/wos"))
SESSION_TOKEN = os.environ.get("WOS_SESSION_TOKEN") or secrets.token_hex(24)


def _resolve_safe_path(raw_path: str) -> Path | None:
    """Resolves a path only if it stays strictly inside `ALLOWED_FILE_ROOTS`."""
    try:
        target = Path(raw_path).resolve()
    except OSError:
        return None
    for root in ALLOWED_FILE_ROOTS:
        if root.exists() and (target == root or root.resolve() in target.parents):
            return target
    return None


def create_handler(token: str = SESSION_TOKEN) -> type[BaseHTTPRequestHandler]:
    """Creates an HTTP handler bound to the given CSRF/session token."""

    class WosDesktopHandler(BaseHTTPRequestHandler):
        server_version = "wOS-Desktop/0.1.0"

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            # Keep container stdout clean; errors still print via stderr
            return

        def _send_json(self, code: int, payload: Any) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _read_json_body(self) -> dict[str, Any] | None:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 65536:
                return None
            raw = self.rfile.read(length)
            try:
                data = json.loads(raw.decode("utf-8"))
                return data if isinstance(data, dict) else None
            except (UnicodeDecodeError, json.JSONDecodeError):
                return None

        def _require_token(self) -> bool:
            if self.headers.get("X-WOS-Token") != token:
                self._send_json(HTTPStatus.FORBIDDEN, {"error": "Invalid or missing X-WOS-Token"})
                return False
            return True

        def do_GET(self) -> None:  # noqa: N802
            if self.path in ("/", "/index.html"):
                html_path = STATIC_DIR / "index.html"
                html = html_path.read_text(encoding="utf-8").replace("__WOS_TOKEN__", token)
                body = html.encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(body)
                return

            if self.path in ("/static/logo.svg", "/favicon.ico"):
                svg = STATIC_DIR / "logo.svg"
                if not svg.exists():
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Logo not found"})
                    return
                data = svg.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "image/svg+xml")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "public, max-age=3600")
                self.end_headers()
                self.wfile.write(data)
                return

            if self.path == "/static/wallpaper.png":
                wp = STATIC_DIR / "wallpaper.png"
                if not wp.exists():
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Wallpaper not found"})
                    return
                data = wp.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "public, max-age=3600")
                self.end_headers()
                self.wfile.write(data)
                return

            if self.path == "/api/status":
                self._send_json(HTTPStatus.OK, get_system_status())
                return

            if self.path == "/api/hardware":
                self._send_json(HTTPStatus.OK, wos_sys.scan_hardware())
                return

            if self.path == "/api/profiles":
                manifest = wos_sys.scan_hardware()
                profiles = load_profiles()
                out = []
                for name, prof in profiles.items():
                    check = validate_profile_hardware(prof, manifest)
                    out.append(
                        {
                            "name": name,
                            "description": prof.description,
                            "category": prof.category,
                            "packages": prof.packages,
                            "required_capabilities": prof.required_capabilities,
                            "preferred_drivers": prof.preferred_drivers,
                            "ready": check["ready"],
                            "matched_drivers": check["matched_drivers"],
                            "missing_capabilities": check["missing_capabilities"],
                        }
                    )
                self._send_json(HTTPStatus.OK, {"profiles": out})
                return

            parsed = urlparse(self.path)
            if parsed.path == "/api/files":
                qs = parse_qs(parsed.query)
                req_dir = (qs.get("dir") or ["/opt/wos"])[0]
                target_dir = _resolve_safe_path(req_dir)
                if target_dir is None or not target_dir.is_dir():
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": "Invalid or disallowed directory"})
                    return
                entries = []
                for p in sorted(target_dir.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
                    if p.name == "__pycache__" or p.name.startswith(".pytest"):
                        continue
                    try:
                        size = 0 if p.is_dir() else p.stat().st_size
                    except OSError:
                        size = 0
                    entries.append(
                        {
                            "name": p.name,
                            "path": str(p),
                            "is_dir": p.is_dir(),
                            "size": size,
                            "ext": "" if p.is_dir() else p.suffix.lower(),
                        }
                    )
                parent_path = str(target_dir.parent) if _resolve_safe_path(str(target_dir.parent)) else None
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "cwd": str(target_dir),
                        "parent": parent_path,
                        "entries": entries,
                        "files": [e["path"] for e in entries if not e["is_dir"]],
                    },
                )
                return

            if parsed.path == "/api/file":
                qs = parse_qs(parsed.query)
                raw = (qs.get("path") or [""])[0]
                target = _resolve_safe_path(raw)
                if target is None or not target.is_file():
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": "Invalid or disallowed file path"})
                    return
                self._send_json(
                    HTTPStatus.OK,
                    {"path": str(target), "content": target.read_text(encoding="utf-8", errors="replace")[:32768]},
                )
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

        def do_POST(self) -> None:  # noqa: N802
            if not self._require_token():
                return

            body = self._read_json_body()
            if body is None:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid JSON body"})
                return

            if self.path == "/api/run":
                profile = str(body.get("profile", ""))
                rc = run_profile_probe(profile)
                self._send_json(HTTPStatus.OK, {"profile": profile, "returncode": rc, "ok": rc == 0})
                return

            if self.path == "/api/terminal":
                cmd = str(body.get("command", "")).strip()
                if not cmd or len(cmd) > 512:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid command length"})
                    return
                raw_cwd = str(body.get("cwd", "/opt/wos"))
                safe_cwd = _resolve_safe_path(raw_cwd)
                workdir = str(safe_cwd) if (safe_cwd and safe_cwd.is_dir()) else "/opt/wos"
                try:
                    proc = subprocess.run(
                        ["zsh", "-c", cmd],
                        cwd=workdir,
                        capture_output=True,
                        text=True,
                        timeout=10,
                        check=False,
                    )
                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "stdout": proc.stdout[-8192:],
                            "stderr": proc.stderr[-4096:],
                            "returncode": proc.returncode,
                            "cwd": workdir,
                        },
                    )
                except subprocess.TimeoutExpired:
                    self._send_json(HTTPStatus.REQUEST_TIMEOUT, {"error": "Command timed out (10s)"})
                return

            if self.path == "/api/file/save":
                raw_path = str(body.get("path", ""))
                content = body.get("content")
                target = _resolve_safe_path(raw_path)
                if target is None or not isinstance(content, str) or len(content) > 65536:
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": "Invalid or disallowed file path"})
                    return
                target.write_text(content, encoding="utf-8")
                self._send_json(HTTPStatus.OK, {"ok": True, "path": str(target)})
                return

            if self.path == "/api/file/mkdir":
                raw_path = str(body.get("path", ""))
                target = _resolve_safe_path(raw_path)
                if target is None or target.exists():
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": "Invalid or existing directory path"})
                    return
                target.mkdir(parents=False, exist_ok=False)
                self._send_json(HTTPStatus.OK, {"ok": True, "path": str(target)})
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    return WosDesktopHandler


def start_desktop_server(host: str = "0.0.0.0", port: int | None = None) -> ThreadingHTTPServer:
    """Starts the wOS Desktop HTTP server on a background daemon thread."""
    listen_port = port if port is not None else int(os.environ.get("WOS_GUI_PORT", "8899"))
    ThreadingHTTPServer.allow_reuse_address = True
    server = ThreadingHTTPServer((host, listen_port), create_handler())
    thread = threading.Thread(target=server.serve_forever, daemon=True, name="wos-desktop")
    thread.start()
    print(f"[wos-desktop] GUI ready at http://localhost:{listen_port}", flush=True)
    return server

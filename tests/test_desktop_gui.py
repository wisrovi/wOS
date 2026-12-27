"""Security and functional tests for the wOS Modern Desktop Environment GUI."""

from __future__ import annotations

import json
import os
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from wos_runtime.desktop import create_handler

pytestmark = pytest.mark.skipif(
    os.environ.get("WOS_HEADLESS") == "1",
    reason="GUI tests skipped in wOS Server headless edition",
)


def _start_test_server(token: str = "test-secret-token") -> tuple[ThreadingHTTPServer, int]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(token=token))
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return server, port


def test_desktop_gui_serves_html_and_apis() -> None:
    server, port = _start_test_server()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/") as resp:
            html = resp.read().decode("utf-8")
            assert resp.status == 200
            assert "wOS 0.1.0" in html
            assert "test-secret-token" in html

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/static/logo.svg") as resp:
            assert resp.status == 200
            assert "image/svg+xml" in resp.headers.get("Content-Type", "")
            assert "<svg" in resp.read().decode("utf-8")

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/favicon.ico") as resp:
            assert resp.status == 200

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/static/wallpaper.png") as resp:
            assert resp.status == 200
            assert resp.headers.get("Content-Type") == "image/png"
            assert len(resp.read()) > 10000

        for endpoint in ["/api/status", "/api/hardware", "/api/profiles", "/api/files?dir=/opt/wos/profiles"]:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}{endpoint}") as resp:
                assert resp.status == 200
                data = json.loads(resp.read().decode("utf-8"))
                assert isinstance(data, dict)

        # Path traversal on /api/file must be rejected with 403 Forbidden
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/api/file?path=/etc/passwd")
            raise AssertionError("Expected 403 Forbidden for /etc/passwd")
        except urllib.error.HTTPError as err:
            assert err.code == 403
        # Path traversal on /api/file/save must also be rejected with 403 Forbidden
        req_save_bad = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/file/save",
            data=json.dumps({"path": "/etc/passwd", "content": "hacked"}).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-WOS-Token": "valid-token"},
            method="POST",
        )
        try:
            urllib.request.urlopen(req_save_bad)
            raise AssertionError("Expected 403 Forbidden on /api/file/save /etc/passwd")
        except urllib.error.HTTPError as err:
            assert err.code == 403
    finally:
        server.shutdown()
        server.server_close()


def test_desktop_gui_csrf_token_enforcement() -> None:
    server, port = _start_test_server(token="valid-token")
    try:
        # POST without X-WOS-Token must fail with 403 Forbidden
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/terminal",
            data=json.dumps({"command": "echo hi"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            urllib.request.urlopen(req)
            raise AssertionError("Expected 403 Forbidden without X-WOS-Token")
        except urllib.error.HTTPError as err:
            assert err.code == 403

        # POST with valid X-WOS-Token must succeed
        req_ok = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/terminal",
            data=json.dumps({"command": "python3 --version"}).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-WOS-Token": "valid-token"},
            method="POST",
        )
        with urllib.request.urlopen(req_ok) as resp:
            assert resp.status == 200
            payload = json.loads(resp.read().decode("utf-8"))
            assert payload["returncode"] == 0
            assert "3.15" in payload["stdout"]
        # Path traversal on /api/file/save must also be rejected with 403 Forbidden
        req_save_bad = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/file/save",
            data=json.dumps({"path": "/etc/passwd", "content": "hacked"}).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-WOS-Token": "valid-token"},
            method="POST",
        )
        try:
            urllib.request.urlopen(req_save_bad)
            raise AssertionError("Expected 403 Forbidden on /api/file/save /etc/passwd")
        except urllib.error.HTTPError as err:
            assert err.code == 403
    finally:
        server.shutdown()
        server.server_close()

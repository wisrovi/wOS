#!/bin/sh
set -eu

echo "=== 1. Verifying Python 3.15.3 ==="
python3 --version

echo "=== 2. Running Rust CLI Hardware & Driver Discovery ==="
wos hw check
wos hw scan

echo "=== 3. Running Python 3.15.3 Orchestrator Status ==="
wos status
wos projects

echo "=== 4. Running Pytest Suite (Rust PyO3 + Python 3.15.3 + MCP) ==="
pytest -v /opt/wos/tests

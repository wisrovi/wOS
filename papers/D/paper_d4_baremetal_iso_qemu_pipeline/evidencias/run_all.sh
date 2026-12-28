#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 bench_paper_d4.py
python3 generate_figures_d4.py

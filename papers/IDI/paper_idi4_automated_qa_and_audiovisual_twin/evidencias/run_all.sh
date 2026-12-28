#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 bench_paper_idi4.py
python3 generate_figures_idi4.py

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
if [[ ! -x .venv/bin/python ]]; then
  python3 -m venv .venv
fi
if ! cmp -s requirements.txt .venv/lab11-requirements.txt; then
  .venv/bin/python -m pip install -r requirements.txt
  cp requirements.txt .venv/lab11-requirements.txt
fi
exec .venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 "$@"

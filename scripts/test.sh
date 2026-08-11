#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python_bin="$root/.venv/bin/python"; [[ -x "$python_bin" ]] || python_bin=python3
"$python_bin" -B -m pytest -q
(cd "$root/frontend" && npm run build)

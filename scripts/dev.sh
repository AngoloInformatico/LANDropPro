#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python_bin="$root/.venv/bin/python"; [[ -x "$python_bin" ]] || python_bin=python3
"$python_bin" -m uvicorn app.main:app --app-dir "$root/backend" --host 0.0.0.0 --port 8765 &
backend_pid=$!; trap 'kill "$backend_pid" 2>/dev/null || true' EXIT
cd "$root/frontend"; npm run dev

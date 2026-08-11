#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python3 -m venv "$root/.venv"
"$root/.venv/bin/python" -m pip install -r "$root/backend/requirements.txt"
(cd "$root/frontend" && npm install)
echo "Installazione completata."

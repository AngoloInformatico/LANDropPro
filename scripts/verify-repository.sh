#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
git status --short
git check-ignore Codex_Readme.md >/dev/null
if git check-ignore dist/LANDropPro.exe >/dev/null 2>&1; then
  echo "dist/LANDropPro.exe non deve essere escluso da Git." >&2
  exit 1
fi
if rg -n --hidden --glob '!.git/**' --glob '!node_modules/**' --glob '!.venv/**' --glob '!build/**' --glob '!frontend/dist/**' 'AKIA[0-9A-Z]{16}|BEGIN (RSA|OPENSSH|PRIVATE) KEY|ghp_[A-Za-z0-9]+' .; then
  exit 1
fi
echo "Verifica repository superata."

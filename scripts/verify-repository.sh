#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
git status --short
for ignored_path in Codex_Readme.md Codex_Work/audit.txt output/example.txt dist/LANDropPro.exe desktop.ini shared/example.txt; do
  git check-ignore --no-index "$ignored_path" >/dev/null
done
tracked_local_artifacts="$(git ls-files | while IFS= read -r tracked_path; do
  if [[ -e "$tracked_path" ]] && [[ "$tracked_path" =~ (^|/)(Codex_Work|output|build|dist|received|node_modules|__pycache__|\.pytest_cache|\.venv)/|(^|/)desktop\.ini$|\.(exe|msi|spec)$ ]]; then
    echo "$tracked_path"
  fi
done)"
if [[ -n "$tracked_local_artifacts" ]]; then
  echo "Artefatti locali ancora tracciati:" >&2
  echo "$tracked_local_artifacts" >&2
  exit 1
fi
scan_globs=(--hidden --glob '!.git/**' --glob '!Codex_Work/**' --glob '!node_modules/**' --glob '!.venv/**' --glob '!build/**' --glob '!dist/**' --glob '!output/**' --glob '!frontend/dist/**' --glob '!**/__pycache__/**')
if rg -n "${scan_globs[@]}" 'AKIA[0-9A-Z]{16}|BEGIN (RSA|OPENSSH|PRIVATE) KEY|ghp_[A-Za-z0-9]+' .; then
  exit 1
fi
personal_data="$(rg -n -i "${scan_globs[@]}" --glob '!scripts/verify-repository.ps1' --glob '!scripts/verify-repository.sh' --glob '!*.png' --glob '!*.ico' --glob '!*.exe' '[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}|C:[\\/]Users[\\/]|D:[\\/]01-PYTHON|\balexl\b|AngoloInformatico|Alex Lignola' . | rg -v -i 'Copyright 2026 Alex Lignola' || true)"
if [[ -n "$personal_data" ]]; then
  echo "Possibili riferimenti personali trovati:" >&2
  echo "$personal_data" >&2
  exit 1
fi
echo "Verifica repository superata."

"""Genera l'eseguibile Windows standalone di LANDrop Pro.

Uso:
    python GeneraExe.py

Gli artefatti intermedi rimangono in build/pyinstaller, mentre il file
distribuibile viene aggiornato in dist/LANDropPro.exe.
"""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


APP_NAME = "LANDropPro"
ROOT = Path(__file__).resolve().parent
WORK_ROOT = ROOT / "build" / "pyinstaller"
FRONTEND_ROOT = ROOT / "frontend"
FRONTEND_DIST = FRONTEND_ROOT / "dist"
OUTPUT_ROOT = ROOT / "dist"
ENTRY_POINT = ROOT / "backend" / "app" / "main.py"
ICON_FILE = ROOT / "assets" / "icons" / "landrop-pro.ico"
APP_ASSETS = ROOT / "backend" / "app" / "assets"


def verify_release_version() -> str:
    """Interrompe la build se i file di release non hanno la stessa versione."""
    expected = (ROOT / "VERSION").read_text(encoding="utf-8").strip()

    def match(relative_path: str, pattern: str) -> str:
        content = (ROOT / relative_path).read_text(encoding="utf-8")
        result = re.search(pattern, content, re.MULTILINE)
        if not result:
            raise SystemExit(f"Versione non trovata in {relative_path}.")
        return result.group(1)

    package = json.loads((FRONTEND_ROOT / "package.json").read_text(encoding="utf-8"))
    package_lock = json.loads((FRONTEND_ROOT / "package-lock.json").read_text(encoding="utf-8"))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    changelog = (ROOT / "docs" / "changelog.md").read_text(encoding="utf-8")
    found = {
        match("pyproject.toml", r'^version = "([^"]+)"'),
        match("backend/app/core/config.py", r'^    version: str = "([^"]+)"'),
        match("backend/app/desktop.py", r"AlexLignola\.LANDropPro\.(\d+\.\d+\.\d+)"),
        package["version"],
        package_lock["version"],
        package_lock["packages"][""]["version"],
    }
    if found != {expected}:
        raise SystemExit(
            f"Versioni non allineate: attesa {expected}, trovate {', '.join(sorted(found))}. "
            "Esegui scripts/bump-version.ps1 prima della build."
        )
    if f"versione-{expected}-6858e8" not in readme or f"Versione attuale: {expected}" not in readme:
        raise SystemExit(f"README non allineato alla versione {expected}.")
    if not re.search(rf"^## {re.escape(expected)}\b", changelog, re.MULTILINE):
        raise SystemExit(f"Changelog non allineato alla versione {expected}.")
    return expected


def run(command: list[str], *, cwd: Path = ROOT) -> None:
    """Esegue un comando mostrando una riga leggibile e fermandosi sugli errori."""
    print(f"\n> {' '.join(command)}")
    subprocess.run(command, cwd=cwd, check=True)


def ensure_windows() -> None:
    if os.name != "nt":
        raise SystemExit("GeneraExe.py crea il pacchetto Windows e deve essere eseguito su Windows.")


def ensure_frontend() -> None:
    """Installa le dipendenze quando mancano e ricostruisce sempre il frontend."""
    npm = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm:
        raise SystemExit("Node.js/npm non trovato. Installa Node.js 20 o successivo.")
    if not (FRONTEND_ROOT / "node_modules").exists():
        run([npm, "ci"], cwd=FRONTEND_ROOT)
    run([npm, "run", "build"], cwd=FRONTEND_ROOT)
    if not (FRONTEND_DIST / "index.html").exists():
        raise SystemExit("La build frontend non ha prodotto frontend/dist/index.html.")


def ensure_pyinstaller() -> None:
    """Installa PyInstaller nell'interprete corrente solo se non è disponibile."""
    if importlib.util.find_spec("PyInstaller") is None:
        print("PyInstaller non presente: installazione automatica in corso…")
        run([sys.executable, "-m", "pip", "install", "pyinstaller>=6,<7"])


def build_executable() -> Path:
    WORK_ROOT.mkdir(parents=True, exist_ok=True)
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    add_data = os.pathsep
    command = [
        sys.executable,
        "-B",
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name",
        APP_NAME,
        "--icon",
        str(ICON_FILE),
        "--paths",
        str(ROOT / "backend"),
        "--workpath",
        str(WORK_ROOT / "build"),
        "--specpath",
        str(WORK_ROOT),
        "--distpath",
        str(OUTPUT_ROOT),
        "--add-data",
        f"{FRONTEND_DIST}{add_data}frontend-dist",
        "--add-data",
        f"{ROOT / 'backend' / 'app' / 'static'}{add_data}static",
        "--add-data",
        f"{APP_ASSETS}{add_data}app-assets",
        "--collect-all",
        "qrcode",
        "--collect-all",
        "pystray",
        "--collect-submodules",
        "uvicorn",
        "--collect-submodules",
        "websockets",
        "--collect-submodules",
        "anyio",
        "--hidden-import",
        "PIL.ImageTk",
        "--exclude-module",
        "pytest",
        "--exclude-module",
        "pytest_asyncio",
        str(ENTRY_POINT),
    ]
    run(command)
    executable = OUTPUT_ROOT / f"{APP_NAME}.exe"
    if not executable.exists():
        raise SystemExit("PyInstaller è terminato senza creare LANDropPro.exe.")
    return executable


def main() -> int:
    ensure_windows()
    version = verify_release_version()
    print(f"LANDrop Pro {version} — generazione eseguibile Windows")
    ensure_frontend()
    ensure_pyinstaller()
    executable = build_executable()
    print(f"\nBuild completata: {executable}")
    print("Puoi rieseguire GeneraExe.py dopo ogni aggiornamento del progetto.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.CalledProcessError as exc:
        print(f"\nBuild interrotta: il comando ha restituito il codice {exc.returncode}.", file=sys.stderr)
        raise SystemExit(exc.returncode) from exc

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_release_version_is_consistent():
    expected = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    config = (ROOT / "backend/app/core/config.py").read_text(encoding="utf-8")
    desktop = (ROOT / "backend/app/desktop.py").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    changelog = (ROOT / "docs/changelog.md").read_text(encoding="utf-8")
    package = json.loads((ROOT / "frontend/package.json").read_text(encoding="utf-8"))
    package_lock = json.loads((ROOT / "frontend/package-lock.json").read_text(encoding="utf-8"))

    assert re.search(r'^version = "([^"]+)"', pyproject, re.MULTILINE).group(1) == expected
    assert re.search(r'^    version: str = "([^"]+)"', config, re.MULTILINE).group(1) == expected
    assert re.search(r"AlexLignola\.LANDropPro\.(\d+\.\d+\.\d+)", desktop).group(1) == expected
    assert package["version"] == expected
    assert package_lock["version"] == expected
    assert package_lock["packages"][""]["version"] == expected
    assert f"versione-{expected}-6858e8" in readme
    assert f"Versione attuale: {expected}" in readme
    assert re.search(rf"^## {re.escape(expected)}\b", changelog, re.MULTILINE)

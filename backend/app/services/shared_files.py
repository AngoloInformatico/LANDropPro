"""Esplorazione e download confinati alla cartella condivisa dal server."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

from app.core.config import settings
from app.core.security import confined_path


class SharedFilesManager:
    def __init__(self) -> None:
        self.directory = settings.download_directory.expanduser().resolve()

    def set_directory(self, path: Path) -> Path:
        self.directory = path.expanduser().resolve()
        self.directory.mkdir(parents=True, exist_ok=True)
        return self.directory

    def resolve(self, relative_path: str = "") -> Path:
        if not relative_path:
            return self.directory
        return confined_path(self.directory, relative_path)

    def list(self, relative_path: str = "") -> dict:
        current = self.resolve(relative_path)
        if not current.exists() or not current.is_dir():
            raise FileNotFoundError("Cartella non trovata")
        entries = []
        for item in current.iterdir():
            try:
                resolved = item.resolve()
                if item.is_symlink() or (resolved != self.directory and self.directory not in resolved.parents):
                    continue
                stat = item.stat()
            except OSError:
                continue
            child_path = item.relative_to(self.directory).as_posix()
            entries.append(
                {
                    "name": item.name,
                    "path": child_path,
                    "is_directory": item.is_dir(),
                    "size": None if item.is_dir() else stat.st_size,
                    "modified": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
                }
            )
        entries.sort(key=lambda entry: (not entry["is_directory"], entry["name"].casefold()))
        return {
            "path": current.relative_to(self.directory).as_posix() if current != self.directory else "",
            "entries": entries,
        }

    def make_archive(self, directory: Path) -> Path:
        """Crea uno ZIP temporaneo senza seguire collegamenti simbolici."""
        handle = tempfile.NamedTemporaryFile(prefix="landrop-", suffix=".zip", delete=False)
        archive = Path(handle.name)
        handle.close()
        try:
            with ZipFile(archive, "w", compression=ZIP_DEFLATED, allowZip64=True) as output:
                root_name = directory.name
                output.writestr(f"{root_name}/", b"")
                for item in directory.rglob("*"):
                    if item.is_symlink():
                        continue
                    resolved = item.resolve()
                    if resolved != self.directory and self.directory not in resolved.parents:
                        continue
                    archive_name = (Path(root_name) / item.relative_to(directory)).as_posix()
                    if item.is_dir():
                        output.writestr(f"{archive_name}/", b"")
                    elif item.is_file():
                        output.write(item, archive_name)
            return archive
        except Exception:
            archive.unlink(missing_ok=True)
            raise


shared_files = SharedFilesManager()

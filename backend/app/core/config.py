"""Configurazione dell'applicazione e preferenze salvate dall'interfaccia."""

import json
import os
from pathlib import Path
import sys

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "LANDrop Pro"
    version: str = "1.2.0"
    host: str = "0.0.0.0"
    port: int = 8765
    destination: Path = Path.home() / "LANDrop"
    download_directory: Path = Path.home() / "LANDrop Shared"
    directory_root: Path | None = None
    public_url: str | None = None
    pin: str | None = None
    require_approval: bool = False
    checksum_enabled: bool = True
    max_concurrent_transfers: int = 2
    chunk_size: int = 1024 * 1024
    session_ttl_minutes: int = 30
    allow_remote_admin: bool = False
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="LANDROP_",
        extra="ignore",
    )

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Se gira dentro Docker o se impostato via env, abilita la gestione server remota
        if os.path.exists("/.dockerenv") or os.environ.get("LANDROP_CONFIG_FILE"):
            self.allow_remote_admin = True


settings = Settings()


def is_within_directory_root(path: Path) -> bool:
    """Verifica il confinamento nella radice esposta al container, quando configurata."""
    if settings.directory_root is None:
        return True
    root = settings.directory_root.expanduser().resolve()
    candidate = path.expanduser().resolve()
    return candidate == root or root in candidate.parents


def preferences_path() -> Path:
    """Percorso scrivibile usato per le impostazioni modificate dalla UI."""
    configured = os.environ.get("LANDROP_CONFIG_FILE")
    if configured:
        return Path(configured).expanduser()
    if getattr(sys, "frozen", False):
        base = Path(os.environ.get("LOCALAPPDATA", Path.home()))
        return base / "LANDrop Pro" / "settings.json"
    return Path(__file__).resolve().parents[3] / ".landrop-settings.json"


def load_preferences() -> None:
    path = preferences_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return
    if isinstance(data.get("destination"), str):
        destination = Path(data["destination"])
        if is_within_directory_root(destination):
            settings.destination = destination
    if isinstance(data.get("download_directory"), str):
        download_directory = Path(data["download_directory"])
        if is_within_directory_root(download_directory):
            settings.download_directory = download_directory
    if isinstance(data.get("pin"), str):
        settings.pin = data["pin"] or None


def save_preferences() -> None:
    """Salva atomicamente le sole opzioni gestibili dall'interfaccia."""
    path = preferences_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(f"{path.suffix}.tmp")
    temporary.write_text(
        json.dumps(
            {
                "destination": str(settings.destination),
                "download_directory": str(settings.download_directory),
                "pin": settings.pin or "",
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    os.replace(temporary, path)


load_preferences()

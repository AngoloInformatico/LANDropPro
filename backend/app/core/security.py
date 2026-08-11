"""Validazione dei nomi e dei percorsi ricevuti dal browser."""

from pathlib import Path


class UnsafePathError(ValueError):
    """Sollevata quando un percorso tenta di uscire dalla destinazione."""


def safe_relative_path(value: str) -> Path:
    """Restituisce un percorso relativo sicuro, rifiutando traversal e assoluti."""
    normalized = value.replace("\\", "/")
    candidate = Path(normalized)
    if not normalized.strip() or candidate.is_absolute() or normalized.startswith("/") or "\x00" in normalized:
        raise UnsafePathError("Percorso non valido")
    parts = candidate.parts
    if any(part in ("", ".", "..") for part in parts) or any(":" in part for part in parts):
        raise UnsafePathError("Il percorso non può uscire dalla cartella autorizzata")
    return Path(*parts)


def confined_path(destination: Path, relative: str) -> Path:
    """Costruisce il percorso finale e verifica nuovamente il confinamento."""
    relative_path = safe_relative_path(relative)
    root = destination.expanduser().resolve()
    result = (root / relative_path).resolve()
    if result != root and root not in result.parents:
        raise UnsafePathError("Il percorso non è confinato alla destinazione")
    return result

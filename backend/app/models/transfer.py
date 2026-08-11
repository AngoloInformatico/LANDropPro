"""Stati e modello del trasferimento."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum


class TransferStatus(StrEnum):
    PENDING = "pending"
    TRANSFERRING = "transferring"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


@dataclass
class Transfer:
    id: str
    total_bytes: int
    total_files: int
    status: TransferStatus = TransferStatus.PENDING
    transferred_bytes: int = 0
    completed_files: int = 0
    current_file: str | None = None
    error: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    cancel_requested: bool = False
    verified: bool = False
    speed_bps: float = 0.0
    started_at: datetime | None = None

    def snapshot(self) -> dict:
        elapsed = 0.0
        if self.started_at:
            elapsed = max((datetime.now(timezone.utc) - self.started_at).total_seconds(), 0.001)
        average = self.transferred_bytes / elapsed if elapsed else 0.0
        remaining = max(self.total_bytes - self.transferred_bytes, 0)
        return {
            "id": self.id, "status": self.status, "total_bytes": self.total_bytes,
            "transferred_bytes": self.transferred_bytes, "total_files": self.total_files,
            "completed_files": self.completed_files, "current_file": self.current_file,
            "error": self.error, "speed_bps": round(self.speed_bps),
            "average_speed_bps": round(average),
            "remaining_seconds": round(remaining / self.speed_bps) if self.speed_bps else None,
            "verified": self.verified, "updated_at": self.updated_at.isoformat(),
        }


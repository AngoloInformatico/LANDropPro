"""Gestione streaming dei file e degli eventi WebSocket."""

import asyncio
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import secrets
import shutil
import time
from typing import AsyncIterator

from fastapi import UploadFile

from app.core.config import settings
from app.core.security import confined_path
from app.models.transfer import Transfer, TransferStatus


class TransferManager:
    def __init__(self) -> None:
        self.destination = settings.destination.expanduser().resolve()
        self.transfers: dict[str, Transfer] = {}
        self._queues: dict[str, set[asyncio.Queue]] = {}

    def set_destination(self, path: Path) -> Path:
        self.destination = path.expanduser().resolve()
        self.destination.mkdir(parents=True, exist_ok=True)
        return self.destination

    def create(self, total_bytes: int, total_files: int) -> Transfer:
        transfer = Transfer(secrets.token_urlsafe(12), total_bytes, total_files)
        self.transfers[transfer.id] = transfer
        self._queues[transfer.id] = set()
        return transfer

    def get(self, transfer_id: str) -> Transfer | None:
        return self.transfers.get(transfer_id)

    def cancel(self, transfer_id: str) -> Transfer | None:
        transfer = self.get(transfer_id)
        if transfer and transfer.status in {TransferStatus.PENDING, TransferStatus.TRANSFERRING}:
            transfer.cancel_requested = True
            transfer.status = TransferStatus.CANCELLED
            self._touch(transfer)
        return transfer

    async def subscribe(self, transfer_id: str) -> AsyncIterator[dict]:
        queue: asyncio.Queue = asyncio.Queue()
        self._queues.setdefault(transfer_id, set()).add(queue)
        try:
            transfer = self.get(transfer_id)
            if transfer:
                yield transfer.snapshot()
            while True:
                yield await queue.get()
        finally:
            self._queues.get(transfer_id, set()).discard(queue)

    async def upload(self, transfer_id: str, upload: UploadFile, relative_path: str, mode: str) -> dict:
        transfer = self.get(transfer_id)
        if not transfer:
            raise ValueError("Trasferimento non trovato")
        if transfer.cancel_requested:
            raise asyncio.CancelledError
        destination = confined_path(self.destination, relative_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        final_path = self._resolve_conflict(destination, mode)
        temporary = final_path.with_name(f".{final_path.name}.{transfer.id}.part")
        transfer.status = TransferStatus.TRANSFERRING
        transfer.started_at = transfer.started_at or datetime.now(timezone.utc)
        transfer.current_file = relative_path
        self._touch(transfer)
        digest = hashlib.sha256()
        started = time.perf_counter()
        written = 0
        try:
            with temporary.open("wb") as output:
                while chunk := await upload.read(settings.chunk_size):
                    if transfer.cancel_requested:
                        raise asyncio.CancelledError
                    output.write(chunk)
                    written += len(chunk)
                    digest.update(chunk)
                    transfer.transferred_bytes += len(chunk)
                    elapsed = max(time.perf_counter() - started, 0.001)
                    transfer.speed_bps = written / elapsed
                    self._touch(transfer)
                    await asyncio.sleep(0)
            os.replace(temporary, final_path)
            transfer.completed_files += 1
            transfer.current_file = None
            self._touch(transfer)
            return {"path": str(final_path), "bytes": written, "sha256": digest.hexdigest()}
        except asyncio.CancelledError:
            temporary.unlink(missing_ok=True)
            transfer.status = TransferStatus.CANCELLED
            transfer.current_file = None
            self._touch(transfer)
            raise
        except Exception as exc:
            temporary.unlink(missing_ok=True)
            transfer.status = TransferStatus.FAILED
            transfer.error = str(exc)
            transfer.current_file = None
            self._touch(transfer)
            raise

    def finish(self, transfer_id: str, verified: bool = False) -> Transfer:
        transfer = self.transfers[transfer_id]
        if transfer.status not in {TransferStatus.CANCELLED, TransferStatus.FAILED}:
            transfer.status = TransferStatus.COMPLETED
            transfer.verified = verified
            transfer.current_file = None
            self._touch(transfer)
        return transfer

    def free_space(self) -> int:
        self.destination.mkdir(parents=True, exist_ok=True)
        return shutil.disk_usage(self.destination).free

    def _resolve_conflict(self, path: Path, mode: str) -> Path:
        if not path.exists() or mode == "overwrite":
            return path
        if mode == "skip":
            raise FileExistsError("SKIP_EXISTING")
        if mode != "rename":
            raise FileExistsError("CONFLICT_REQUIRES_CHOICE")
        for index in range(1, 10000):
            candidate = path.with_name(f"{path.stem} ({index}){path.suffix}")
            if not candidate.exists():
                return candidate
        raise FileExistsError("Impossibile generare un nome alternativo")

    def _touch(self, transfer: Transfer) -> None:
        transfer.updated_at = datetime.now(timezone.utc)
        snapshot = transfer.snapshot()
        for queue in self._queues.get(transfer.id, set()).copy():
            queue.put_nowait(snapshot)


manager = TransferManager()

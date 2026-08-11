from io import BytesIO
from pathlib import Path
import pytest
from starlette.datastructures import Headers
from starlette.formparsers import UploadFile
from app.services.transfers import TransferManager

@pytest.mark.asyncio
async def test_stream_upload_and_checksum(tmp_path: Path):
    manager = TransferManager(); manager.set_destination(tmp_path); transfer = manager.create(10, 1)
    upload = UploadFile(BytesIO(b"ciao mondo"), filename="saluto.txt", headers=Headers())
    result = await manager.upload(transfer.id, upload, "cartella/saluto.txt", "rename")
    assert (tmp_path / "cartella" / "saluto.txt").read_text() == "ciao mondo"
    assert result["bytes"] == 10 and len(result["sha256"]) == 64

@pytest.mark.asyncio
async def test_rename_conflict(tmp_path: Path):
    manager = TransferManager(); manager.set_destination(tmp_path); (tmp_path / "file.txt").write_text("old")
    transfer = manager.create(3, 1); upload = UploadFile(BytesIO(b"new"), filename="file.txt", headers=Headers())
    await manager.upload(transfer.id, upload, "file.txt", "rename")
    assert (tmp_path / "file (1).txt").read_text() == "new"

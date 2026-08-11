"""API pubblica del server locale."""

from base64 import b64encode
from datetime import datetime, timedelta, timezone
import ipaddress
from pathlib import Path
import secrets
import tkinter as tk
from tkinter import filedialog

import qrcode
from fastapi import APIRouter, File, Form, Header, HTTPException, Request, Response, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
from starlette.background import BackgroundTask

from app.core.config import save_preferences, settings
from app.core.security import UnsafePathError
from app.services.network import local_addresses
from app.services.shared_files import shared_files
from app.services.transfers import manager


router = APIRouter(prefix="/api")


class TransferCreate(BaseModel):
    total_bytes: int = Field(ge=0)
    total_files: int = Field(gt=0)


class DestinationChange(BaseModel):
    path: str = Field(min_length=1)


class PinVerify(BaseModel):
    pin: str = Field(min_length=1, max_length=32)


class PinChange(BaseModel):
    pin: str = Field(default="", max_length=12)

    @field_validator("pin")
    @classmethod
    def validate_pin(cls, value: str) -> str:
        value = value.strip()
        if value and (len(value) < 4 or not value.isdigit()):
            raise ValueError("Il PIN deve contenere da 4 a 12 cifre")
        return value


_sessions: dict[str, datetime] = {}


def _state(app) -> dict:
    return app.state.landrop


def _authorized(token: str | None) -> bool:
    if not settings.pin:
        return True
    if not token:
        return False
    expires_at = _sessions.get(token)
    if not expires_at or expires_at <= datetime.now(timezone.utc):
        _sessions.pop(token, None)
        return False
    return True


def _request_token(request: Request, header_token: str | None = None) -> str | None:
    return header_token or request.cookies.get("landrop_session")


def _require_client_authorization(request: Request, header_token: str | None = None) -> None:
    if not _authorized(_request_token(request, header_token)):
        raise HTTPException(401, "Inserisci il PIN del server")


def _client_ip(request: Request) -> str:
    host = request.client.host if request.client else ""
    try:
        parsed = ipaddress.ip_address(host)
        if isinstance(parsed, ipaddress.IPv6Address) and parsed.ipv4_mapped:
            return str(parsed.ipv4_mapped)
        return str(parsed)
    except ValueError:
        return host


def _is_server_request(request: Request) -> bool:
    client_ip = _client_ip(request)
    server_ips = {"127.0.0.1", "::1", *(item.ip for item in local_addresses(settings.port))}
    return client_ip in server_ips


def _require_server_request(request: Request) -> None:
    if not _is_server_request(request):
        raise HTTPException(403, "Configurazione disponibile soltanto sul PC server")


@router.get("/status")
async def status(request: Request) -> dict:
    is_server = _is_server_request(request)
    return {
        "name": settings.app_name,
        "running": True,
        "port": settings.port,
        "destination": str(manager.destination),
        "free_space": manager.free_space(),
        "addresses": [item.__dict__ for item in local_addresses(settings.port)],
        "pin_required": bool(settings.pin),
        "authorized": is_server or _authorized(_request_token(request)),
        "require_approval": settings.require_approval,
        "device_role": "server" if is_server else "client",
        "client_ip": _client_ip(request),
        "download_directory": str(shared_files.directory) if is_server else None,
        "active_transfers": [item.snapshot() for item in manager.transfers.values() if item.status.value in {"pending", "transferring"}],
        "events": list(_state(request.app).get("events", [])),
    }


@router.get("/network")
async def network() -> dict:
    return {"addresses": [item.__dict__ for item in local_addresses(settings.port)]}


@router.post("/auth/verify")
async def verify_pin(payload: PinVerify, response: Response) -> dict:
    if not settings.pin:
        return {"token": "", "required": False}
    if not secrets.compare_digest(payload.pin, settings.pin):
        raise HTTPException(401, "PIN non valido")
    token = secrets.token_urlsafe(32)
    ttl = timedelta(minutes=settings.session_ttl_minutes)
    _sessions[token] = datetime.now(timezone.utc) + ttl
    response.set_cookie(
        "landrop_session",
        token,
        max_age=int(ttl.total_seconds()),
        httponly=True,
        samesite="strict",
    )
    return {"token": token, "required": True}


@router.get("/qr")
async def qr(url: str | None = None) -> dict:
    address = url or (local_addresses(settings.port)[0].url if local_addresses(settings.port) else f"http://127.0.0.1:{settings.port}")
    image = qrcode.make(address)
    output = __import__("io").BytesIO()
    image.save(output, format="PNG")
    return {"url": address, "data_url": f"data:image/png;base64,{b64encode(output.getvalue()).decode()}"}


@router.post("/config/destination")
async def change_destination(request: Request, payload: DestinationChange) -> dict:
    _require_server_request(request)
    path = Path(payload.path).expanduser()
    try:
        manager.set_destination(path)
    except OSError as exc:
        raise HTTPException(400, f"Cartella non disponibile: {exc}") from exc
    settings.destination = manager.destination
    save_preferences()
    return {"destination": str(manager.destination), "free_space": manager.free_space()}


async def _choose_directory(request: Request, title: str, initial_directory: Path) -> str:
    picker = getattr(request.app.state, "directory_picker", None)
    if picker:
        return await run_in_threadpool(picker, title, str(initial_directory))
    root = None
    try:
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        root.update()
        return filedialog.askdirectory(
            parent=root,
            title=title,
            initialdir=str(initial_directory),
        )
    except Exception as exc:
        raise HTTPException(501, f"Dialogo nativo non disponibile: {exc}") from exc
    finally:
        if root is not None:
            root.destroy()


@router.post("/config/destination/choose")
async def choose_destination(request: Request) -> dict:
    """Apre un dialogo nativo quando il server dispone di una sessione grafica."""
    _require_server_request(request)
    selected = await _choose_directory(
        request,
        "Scegli la cartella per i file ricevuti dai client",
        manager.destination,
    )
    if not selected:
        raise HTTPException(400, "Selezione annullata")
    try:
        manager.set_destination(Path(selected).expanduser())
    except OSError as exc:
        raise HTTPException(400, f"Cartella non disponibile: {exc}") from exc
    settings.destination = manager.destination
    save_preferences()
    return {"destination": str(manager.destination), "free_space": manager.free_space()}


@router.post("/config/download-directory/choose")
async def choose_download_directory(request: Request) -> dict:
    _require_server_request(request)
    selected = await _choose_directory(
        request,
        "Scegli la cartella con i file disponibili per i client",
        shared_files.directory,
    )
    if not selected:
        raise HTTPException(400, "Selezione annullata")
    try:
        directory = shared_files.set_directory(Path(selected))
    except OSError as exc:
        raise HTTPException(400, f"Cartella non disponibile: {exc}") from exc
    settings.download_directory = directory
    save_preferences()
    return {"download_directory": str(directory)}


@router.post("/config/pin")
async def change_pin(request: Request, payload: PinChange, response: Response) -> dict:
    _require_server_request(request)
    settings.pin = payload.pin or None
    _sessions.clear()
    response.delete_cookie("landrop_session")
    save_preferences()
    return {"pin_required": bool(settings.pin)}


@router.get("/files")
async def list_shared_files(
    request: Request,
    path: str = "",
    x_landrop_token: str | None = Header(default=None),
) -> dict:
    _require_client_authorization(request, x_landrop_token)
    try:
        return shared_files.list(path)
    except (UnsafePathError, FileNotFoundError, NotADirectoryError) as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("/files/download")
async def download_shared_file(
    request: Request,
    path: str,
    x_landrop_token: str | None = Header(default=None),
):
    _require_client_authorization(request, x_landrop_token)
    try:
        item = shared_files.resolve(path)
    except UnsafePathError as exc:
        raise HTTPException(404, str(exc)) from exc
    if not item.exists():
        raise HTTPException(404, "File o cartella non trovato")
    if item.is_file():
        return FileResponse(item, filename=item.name)
    if not item.is_dir():
        raise HTTPException(400, "Elemento non scaricabile")
    archive = await run_in_threadpool(shared_files.make_archive, item)
    return FileResponse(
        archive,
        media_type="application/zip",
        filename=f"{item.name}.zip",
        background=BackgroundTask(archive.unlink, missing_ok=True),
    )


@router.post("/transfers")
async def create_transfer(request: Request, payload: TransferCreate, x_landrop_token: str | None = Header(default=None)) -> dict:
    _require_client_authorization(request, x_landrop_token)
    if payload.total_bytes > manager.free_space():
        raise HTTPException(507, "Spazio libero insufficiente")
    transfer = manager.create(payload.total_bytes, payload.total_files)
    return transfer.snapshot()


@router.get("/transfers/{transfer_id}")
async def transfer_status(transfer_id: str) -> dict:
    transfer = manager.get(transfer_id)
    if not transfer:
        raise HTTPException(404, "Trasferimento non trovato")
    return transfer.snapshot()


@router.post("/transfers/{transfer_id}/upload")
async def upload_file(
    request: Request,
    transfer_id: str,
    upload: UploadFile = File(...),
    relative_path: str = Form(...),
    mode: str = Form("rename"),
    x_landrop_token: str | None = Header(default=None),
) -> dict:
    _require_client_authorization(request, x_landrop_token)
    try:
        return await manager.upload(transfer_id, upload, relative_path, mode)
    except FileExistsError as exc:
        raise HTTPException(409, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc
    except Exception as exc:
        raise HTTPException(400, f"Upload non riuscito: {exc}") from exc


@router.post("/transfers/{transfer_id}/complete")
async def complete_transfer(transfer_id: str, verified: bool = False) -> dict:
    try:
        return manager.finish(transfer_id, verified).snapshot()
    except KeyError as exc:
        raise HTTPException(404, "Trasferimento non trovato") from exc


@router.delete("/transfers/{transfer_id}")
async def cancel_transfer(transfer_id: str) -> dict:
    transfer = manager.cancel(transfer_id)
    if not transfer:
        raise HTTPException(404, "Trasferimento non trovato")
    return transfer.snapshot()


@router.websocket("/ws/{transfer_id}")
async def transfer_events(websocket: WebSocket, transfer_id: str) -> None:
    await websocket.accept()
    token = websocket.query_params.get("token") or websocket.cookies.get("landrop_session")
    if not _authorized(token):
        await websocket.close(code=1008)
        return
    try:
        async for event in manager.subscribe(transfer_id):
            await websocket.send_json(event)
            if event["status"] in {"completed", "cancelled", "failed"}:
                break
    except WebSocketDisconnect:
        return

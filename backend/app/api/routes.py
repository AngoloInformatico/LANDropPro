"""API pubblica del server locale."""

from base64 import b64encode
from datetime import datetime, timedelta, timezone
import ipaddress
from pathlib import Path
import secrets
import tkinter as tk
from tkinter import filedialog
from urllib.parse import urlsplit

import qrcode
from fastapi import APIRouter, File, Form, Header, HTTPException, Request, Response, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
from starlette.background import BackgroundTask

from app.core.config import is_within_directory_root, save_preferences, settings
from app.core.security import UnsafePathError, confined_path, safe_relative_path
from app.services.network import local_addresses
from app.services.shared_files import shared_files
from app.services.transfers import manager


router = APIRouter(prefix="/api")


class TransferCreate(BaseModel):
    total_bytes: int = Field(ge=0)
    total_files: int = Field(gt=0)


class DestinationChange(BaseModel):
    path: str = Field(min_length=1)


class DirectoryCreate(BaseModel):
    path: str = ""
    name: str = Field(min_length=1, max_length=128)


class PinVerify(BaseModel):
    pin: str = Field(min_length=1, max_length=64)


class PinChange(BaseModel):
    pin: str = Field(default="", max_length=64)

    @field_validator("pin")
    @classmethod
    def validate_pin(cls, value: str) -> str:
        value = value.strip()
        if value and len(value) < 4:
            raise ValueError("Il PIN / Password deve contenere almeno 4 caratteri")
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
    if settings.allow_remote_admin:
        return True
    client_ip = _client_ip(request)
    server_ips = {"127.0.0.1", "::1", *(item.ip for item in local_addresses(settings.port))}
    return client_ip in server_ips


def _require_server_request(request: Request) -> None:
    if not _is_server_request(request):
        raise HTTPException(403, "Configurazione disponibile soltanto sul PC server")
    if not _authorized(_request_token(request)):
        raise HTTPException(401, "Inserisci il PIN del server")


def _public_url(request: Request) -> str:
    """Restituisce l'URL visibile dal browser, evitando l'IP interno del container."""
    if settings.public_url:
        return settings.public_url.rstrip("/")
    forwarded_host = request.headers.get("x-forwarded-host", "").split(",", 1)[0].strip()
    forwarded_proto = request.headers.get("x-forwarded-proto", "").split(",", 1)[0].strip()
    host = forwarded_host or request.headers.get("host", "").strip()
    scheme = forwarded_proto or request.url.scheme
    return f"{scheme}://{host}".rstrip("/") if host else str(request.base_url).rstrip("/")


@router.get("/status")
async def status(request: Request) -> dict:
    is_server = _is_server_request(request)
    authorized = _authorized(_request_token(request))
    addresses = [item.__dict__ for item in local_addresses(settings.port)]
    public_url = _public_url(request)
    public_port = settings.port
    if settings.directory_root:
        try:
            parsed_url = urlsplit(public_url)
            public_port = parsed_url.port or (443 if parsed_url.scheme == "https" else 80)
            addresses = [{
                "interface": "Accesso al server",
                "ip": parsed_url.hostname or "",
                "url": public_url,
            }]
        except ValueError:
            public_url = str(request.base_url).rstrip("/")
    return {
        "name": settings.app_name,
        "running": True,
        "port": settings.port,
        "public_port": public_port,
        "public_url": public_url,
        "destination": str(manager.destination),
        "free_space": manager.free_space(),
        "addresses": addresses,
        "pin_required": bool(settings.pin),
        "authorized": authorized,
        "require_approval": settings.require_approval,
        "device_role": "server" if is_server else "client",
        "client_ip": _client_ip(request),
        "download_directory": str(shared_files.directory) if is_server and authorized else None,
        "directory_browser_enabled": bool(settings.directory_root) and is_server and authorized,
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
    if not is_within_directory_root(path):
        raise HTTPException(400, "La cartella deve trovarsi nell'area autorizzata")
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
    if not is_within_directory_root(Path(selected)):
        raise HTTPException(400, "La cartella deve trovarsi nell'area autorizzata")
    try:
        manager.set_destination(Path(selected).expanduser())
    except OSError as exc:
        raise HTTPException(400, f"Cartella non disponibile: {exc}") from exc
    settings.destination = manager.destination
    save_preferences()
    return {"destination": str(manager.destination), "free_space": manager.free_space()}


@router.post("/config/download-directory")
async def change_download_directory(request: Request, payload: DestinationChange) -> dict:
    _require_server_request(request)
    path = Path(payload.path).expanduser()
    if not is_within_directory_root(path):
        raise HTTPException(400, "La cartella deve trovarsi nell'area autorizzata")
    try:
        directory = shared_files.set_directory(path)
    except OSError as exc:
        raise HTTPException(400, f"Cartella non disponibile: {exc}") from exc
    settings.download_directory = directory
    save_preferences()
    return {"download_directory": str(directory)}


def _directory_root() -> Path:
    if settings.directory_root is None:
        raise HTTPException(404, "Selettore cartelle web non configurato")
    root = settings.directory_root.expanduser().resolve()
    try:
        root.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise HTTPException(500, f"Area cartelle non disponibile: {exc}") from exc
    return root


def _browser_directory(relative: str) -> tuple[Path, str]:
    root = _directory_root()
    normalized = relative.strip().replace("\\", "/").strip("/")
    try:
        directory = root if not normalized else confined_path(root, normalized)
    except UnsafePathError as exc:
        raise HTTPException(400, str(exc)) from exc
    if not directory.exists():
        raise HTTPException(404, "Cartella non trovata")
    if not directory.is_dir() or directory.is_symlink():
        raise HTTPException(400, "Percorso non valido")
    relative_path = "" if directory == root else directory.relative_to(root).as_posix()
    return directory, relative_path


@router.get("/config/directories")
async def list_config_directories(request: Request, path: str = "") -> dict:
    """Elenca soltanto le sottocartelle della radice montata nel container."""
    _require_server_request(request)
    directory, relative_path = _browser_directory(path)
    root = _directory_root()
    try:
        children = sorted(
            (
                item
                for item in directory.iterdir()
                if item.is_dir() and not item.is_symlink()
            ),
            key=lambda item: item.name.casefold(),
        )
    except OSError as exc:
        raise HTTPException(400, f"Impossibile leggere la cartella: {exc}") from exc
    return {
        "root": str(root),
        "path": relative_path,
        "absolute_path": str(directory),
        "entries": [
            {
                "name": item.name,
                "path": item.relative_to(root).as_posix(),
            }
            for item in children
        ],
    }


@router.post("/config/directories")
async def create_config_directory(request: Request, payload: DirectoryCreate) -> dict:
    """Crea una sottocartella senza consentire l'uscita dalla radice autorizzata."""
    _require_server_request(request)
    parent, _ = _browser_directory(payload.path)
    try:
        name = safe_relative_path(payload.name.strip())
    except UnsafePathError as exc:
        raise HTTPException(400, str(exc)) from exc
    if len(name.parts) != 1:
        raise HTTPException(400, "Inserire un solo nome di cartella")
    directory = (parent / name).resolve()
    if not is_within_directory_root(directory):
        raise HTTPException(400, "La cartella deve trovarsi nell'area autorizzata")
    try:
        directory.mkdir()
    except FileExistsError as exc:
        raise HTTPException(409, "Esiste già una cartella con questo nome") from exc
    except OSError as exc:
        raise HTTPException(400, f"Impossibile creare la cartella: {exc}") from exc
    root = _directory_root()
    return {
        "name": directory.name,
        "path": directory.relative_to(root).as_posix(),
        "absolute_path": str(directory),
    }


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
    if not is_within_directory_root(Path(selected)):
        raise HTTPException(400, "La cartella deve trovarsi nell'area autorizzata")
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

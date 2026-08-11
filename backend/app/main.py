"""Punto di ingresso FastAPI e launcher desktop di LANDrop Pro."""

from contextlib import asynccontextmanager
from pathlib import Path
import sys


if __package__ in (None, ""):
    import_root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
    if str(import_root) not in sys.path:
        sys.path.insert(0, str(import_root))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.core.config import settings
from app.services.shared_files import shared_files
from app.services.transfers import manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    manager.destination.mkdir(parents=True, exist_ok=True)
    shared_files.directory.mkdir(parents=True, exist_ok=True)
    app.state.landrop = {"events": []}
    yield


app = FastAPI(title=settings.app_name, version=settings.version, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)

if getattr(sys, "frozen", False):
    bundle_root = Path(sys._MEIPASS)
    static_dir = bundle_root / "frontend-dist"
    fallback_dir = bundle_root / "static"
else:
    project_root = Path(__file__).resolve().parents[2]
    static_dir = project_root / "frontend" / "dist"
    fallback_dir = Path(__file__).parent / "static"
if not static_dir.exists():
    static_dir = fallback_dir
app.mount("/", StaticFiles(directory=static_dir, html=True), name="frontend")


if __name__ == "__main__":
    from app.desktop import run_desktop

    run_desktop(app)

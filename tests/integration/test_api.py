from fastapi.testclient import TestClient
from app.main import app

def test_status_endpoint(tmp_path):
    from app.services.transfers import manager
    manager.set_destination(tmp_path)
    with TestClient(app) as client:
        response = client.get("/api/status")
    assert response.status_code == 200
    assert response.json()["name"] == "LANDrop Pro"
    assert response.json()["device_role"] in {"server", "client"}
    assert "client_ip" in response.json()


def test_mobile_style_upload_flow(tmp_path):
    from app.services.transfers import manager

    manager.set_destination(tmp_path)
    with TestClient(app) as client:
        created = client.post("/api/transfers", json={"total_bytes": 11, "total_files": 1})
        assert created.status_code == 200
        transfer_id = created.json()["id"]
        uploaded = client.post(
            f"/api/transfers/{transfer_id}/upload",
            files={"upload": ("telefono.txt", b"ciao mobile", "text/plain")},
            data={"relative_path": "telefono.txt", "mode": "rename"},
        )
        assert uploaded.status_code == 200
        completed = client.post(f"/api/transfers/{transfer_id}/complete?verified=true")
        assert completed.status_code == 200
        assert completed.json()["status"] == "completed"

    assert (tmp_path / "telefono.txt").read_bytes() == b"ciao mobile"


def test_remote_client_cannot_change_server_destination(tmp_path):
    with TestClient(app) as client:
        response = client.post("/api/config/destination", json={"path": str(tmp_path)})
    assert response.status_code == 403


def test_client_can_browse_and_download_shared_files(tmp_path):
    from app.services.shared_files import shared_files

    shared = tmp_path / "shared"
    (shared / "Documenti").mkdir(parents=True)
    (shared / "leggimi.txt").write_text("ciao", encoding="utf-8")
    (shared / "Documenti" / "nota.txt").write_text("nota", encoding="utf-8")
    shared_files.set_directory(shared)

    with TestClient(app) as client:
        listing = client.get("/api/files")
        assert listing.status_code == 200
        assert [entry["name"] for entry in listing.json()["entries"]] == ["Documenti", "leggimi.txt"]

        downloaded = client.get("/api/files/download", params={"path": "leggimi.txt"})
        assert downloaded.status_code == 200
        assert downloaded.content == b"ciao"

        archive = client.get("/api/files/download", params={"path": "Documenti"})
        assert archive.status_code == 200
        assert archive.headers["content-type"] == "application/zip"
        assert archive.content.startswith(b"PK")


def test_pin_protects_shared_files_and_creates_session(tmp_path):
    from app.api.routes import _sessions
    from app.core.config import settings
    from app.services.shared_files import shared_files

    previous_pin = settings.pin
    shared_files.set_directory(tmp_path)
    (tmp_path / "privato.txt").write_text("segreto", encoding="utf-8")
    settings.pin = "2468"
    _sessions.clear()
    try:
        with TestClient(app) as client:
            status = client.get("/api/status").json()
            assert status["pin_required"] is True
            assert status["authorized"] is False
            assert client.get("/api/files").status_code == 401
            assert client.post("/api/auth/verify", json={"pin": "0000"}).status_code == 401

            authorized = client.post("/api/auth/verify", json={"pin": "2468"})
            assert authorized.status_code == 200
            assert authorized.json()["token"] != "2468"
            assert client.get("/api/files").status_code == 200
            assert client.get("/api/files/download", params={"path": "privato.txt"}).content == b"segreto"
    finally:
        settings.pin = previous_pin
        _sessions.clear()


def test_shared_files_reject_path_traversal(tmp_path):
    from app.services.shared_files import shared_files

    shared_files.set_directory(tmp_path)
    with TestClient(app) as client:
        response = client.get("/api/files/download", params={"path": "../segreto.txt"})
    assert response.status_code == 404

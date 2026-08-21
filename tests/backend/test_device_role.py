from fastapi import HTTPException, Request
import pytest

from app.api.routes import _client_ip, _is_server_request, _require_server_request


def request_from(host: str) -> Request:
    return Request({
        "type": "http",
        "method": "GET",
        "path": "/api/status",
        "headers": [],
        "client": (host, 12345),
        "server": ("127.0.0.1", 8765),
        "scheme": "http",
    })


def test_loopback_request_is_the_server_device():
    request = request_from("127.0.0.1")
    assert _client_ip(request) == "127.0.0.1"
    assert _is_server_request(request) is True


def test_remote_lan_request_is_a_client_device():
    request = request_from("192.0.2.50")
    assert _is_server_request(request) is False
    with pytest.raises(HTTPException) as error:
        _require_server_request(request)
    assert error.value.status_code == 403


def test_ipv4_mapped_loopback_is_normalized():
    assert _client_ip(request_from("::ffff:127.0.0.1")) == "127.0.0.1"


def test_allow_remote_admin_enables_server_role_for_remote_ip(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "allow_remote_admin", True)
    request = request_from("192.168.1.100")
    assert _is_server_request(request) is True

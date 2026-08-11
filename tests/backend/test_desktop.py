import socket

from app.desktop import DesktopConsole


def test_port_check_detects_an_occupied_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("0.0.0.0", 0))
        listener.listen(1)
        port = listener.getsockname()[1]
        assert DesktopConsole._port_available(port) is False


def test_port_fallback_skips_an_occupied_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("0.0.0.0", 0))
        listener.listen(1)
        occupied = listener.getsockname()[1]
        selected = DesktopConsole._find_available_port(occupied)
        assert selected > occupied
        assert selected <= occupied + 99

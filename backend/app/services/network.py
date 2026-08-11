"""Rilevamento degli indirizzi IPv4 utilizzabili nella LAN."""

from dataclasses import dataclass
import ipaddress
import socket

try:
    import psutil
except ImportError:  # pragma: no cover
    psutil = None


@dataclass(frozen=True)
class NetworkAddress:
    interface: str
    ip: str
    url: str


def local_addresses(port: int) -> list[NetworkAddress]:
    """Ritorna gli IP non-loopback, preferendo interfacce attive."""
    found: list[NetworkAddress] = []
    if psutil:
        for interface, addresses in psutil.net_if_addrs().items():
            for address in addresses:
                if address.family != socket.AF_INET:
                    continue
                parsed = ipaddress.ip_address(address.address)
                if parsed.is_loopback or parsed.is_link_local or parsed.is_multicast or parsed.is_unspecified:
                    continue
                lowered = interface.lower()
                if any(marker in lowered for marker in ("vpn", "virtual", "loopback", "docker", "wsl", "tailscale")):
                    continue
                if address.address not in {item.ip for item in found}:
                    found.append(NetworkAddress(interface, address.address, f"http://{address.address}:{port}"))
    if not found:
        try:
            for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
                parsed = ipaddress.ip_address(ip)
                if not (parsed.is_loopback or parsed.is_link_local or parsed.is_multicast or parsed.is_unspecified):
                    found.append(NetworkAddress("auto", ip, f"http://{ip}:{port}"))
        except OSError:
            pass
    return sorted(found, key=lambda item: (item.interface.lower(), item.ip))

"""Wake-on-LAN magic packet builder and UDP broadcaster for Samsung TVs."""

from __future__ import annotations

import ipaddress
import re
import socket
import time

_MAC_HEX_RE = re.compile(r"^[0-9a-fA-F]{12}$")


def normalize_mac(mac: str) -> str:
    """Normalize a MAC address to 12 lowercase hex chars."""
    clean = re.sub(r"[^0-9a-fA-F]", "", mac or "")
    if not _MAC_HEX_RE.match(clean):
        raise ValueError(f"Invalid MAC address: {mac!r}")
    return clean.lower()


def build_magic_packet(mac: str) -> bytes:
    """Build a standard 102-byte Wake-on-LAN magic packet."""
    clean = normalize_mac(mac)
    return b"\xff" * 6 + bytes.fromhex(clean) * 16


def _broadcast_targets(ip_hint: str | None) -> list[tuple[str, int]]:
    targets: list[tuple[str, int]] = [
        ("255.255.255.255", 9),
        ("255.255.255.255", 7),
    ]
    if ip_hint:
        try:
            net = ipaddress.IPv4Network(f"{ip_hint}/24", strict=False)
            bcast = str(net.broadcast_address)
            if bcast != "255.255.255.255":
                targets.append((bcast, 9))
                targets.append((bcast, 7))
        except ValueError:
            pass
    return targets


def send_wol(
    mac: str,
    ip_hint: str | None = None,
    burst: int = 5,
    interval: float = 0.35,
) -> list[str]:
    """Broadcast Wake-on-LAN magic packets to wake a standby Samsung TV."""
    packet = build_magic_packet(mac)
    targets = _broadcast_targets(ip_hint)
    sent_to: list[str] = []

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for i in range(max(1, burst)):
            for host, port in targets:
                try:
                    sock.sendto(packet, (host, port))
                    label = f"{host}:{port}"
                    if label not in sent_to:
                        sent_to.append(label)
                except OSError:
                    continue
            if i + 1 < burst and interval > 0:
                time.sleep(interval)

    return sent_to

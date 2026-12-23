"""Samsung Smart TV auto-discovery via SSDP M-SEARCH and REST API v2 probe."""

from __future__ import annotations

import asyncio
import ipaddress
import json
import re
import socket
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from urllib.parse import urlparse

from snaptv.config import get_lan_ip

SSDP_ADDR = "239.255.255.250"
SSDP_PORT = 1900
SSDP_TARGETS = (
    "urn:samsung.com:device:RemoteControlReceiver:1",
    "urn:dial-multiscreen-org:service:dial:1",
)
_LOCATION_RE = re.compile(r"(?im)^LOCATION:\s*(\S+)")


@dataclass
class DiscoveredTV:
    """Metadata returned by a Samsung Tizen TV on port 8001/api/v2/."""

    ip: str
    name: str
    model: str = ""
    mac: str = ""
    os: str = "Tizen"
    power_state: str = "unknown"
    token_auth_support: bool = True
    device_id: str = ""
    port: int = 8002
    use_ssl: bool = True

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def probe_samsung_rest(ip: str, port: int = 8001, timeout: float = 1.5) -> DiscoveredTV | None:
    """Query Samsung TV REST info endpoint http://{ip}:{port}/api/v2/."""
    url = f"http://{ip}:{port}/api/v2/"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        data = json.loads(raw)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return None

    device = data.get("device") if isinstance(data, dict) else None
    if not isinstance(device, dict):
        return None

    token_support_raw = device.get("TokenAuthSupport", "true")
    if isinstance(token_support_raw, str):
        token_support = token_support_raw.strip().lower() == "true"
    else:
        token_support = bool(token_support_raw)

    mac = str(device.get("wifiMac") or device.get("mac") or "").strip()
    if mac.lower() == "none":
        mac = ""

    return DiscoveredTV(
        ip=ip,
        name=str(device.get("name") or data.get("name") or "Samsung TV"),
        model=str(device.get("modelName") or device.get("model") or ""),
        mac=mac,
        os=str(device.get("OS") or "Tizen"),
        power_state=str(device.get("PowerState") or "unknown").lower(),
        token_auth_support=token_support,
        device_id=str(data.get("id") or device.get("id") or ""),
        port=8002 if token_support else port,
        use_ssl=token_support,
    )


def _ssdp_search_sync(timeout: float = 2.0) -> list[str]:
    ips: set[str] = set()
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    except OSError:
        return []

    try:
        sock.settimeout(0.35)
        for target in SSDP_TARGETS:
            msg = (
                "M-SEARCH * HTTP/1.1\r\n"
                f"HOST: {SSDP_ADDR}:{SSDP_PORT}\r\n"
                'MAN: "ssdp:discover"\r\n'
                "MX: 2\r\n"
                f"ST: {target}\r\n"
                "\r\n"
            ).encode("ascii")
            try:
                sock.sendto(msg, (SSDP_ADDR, SSDP_PORT))
            except OSError:
                continue

        loop = asyncio.get_event_loop() if False else None
        _ = loop
        import time

        deadline = time.monotonic() + max(0.5, timeout)
        while time.monotonic() < deadline:
            try:
                payload, addr = sock.recvfrom(4096)
            except socket.timeout:
                continue
            except OSError:
                break
            text = payload.decode("utf-8", errors="ignore")
            if "samsung" in text.lower() or "tizen" in text.lower() or "dial" in text.lower():
                match = _LOCATION_RE.search(text)
                if match:
                    host = urlparse(match.group(1)).hostname
                    if host:
                        ips.add(host)
                        continue
                if addr and addr[0]:
                    ips.add(addr[0])
    finally:
        sock.close()

    return sorted(ips)


async def discover_samsung_tvs(
    timeout: float = 2.5,
    subnet_scan: bool = True,
    max_concurrency: int = 32,
) -> list[DiscoveredTV]:
    """Discover Samsung TVs on the LAN via SSDP with optional /24 fallback scan."""
    found: dict[str, DiscoveredTV] = {}

    ssdp_ips = await asyncio.to_thread(_ssdp_search_sync, timeout)
    if ssdp_ips:
        results = await asyncio.gather(
            *(asyncio.to_thread(probe_samsung_rest, ip, 8001, 1.2) for ip in ssdp_ips),
            return_exceptions=False,
        )
        for tv in results:
            if tv is not None:
                found[tv.ip] = tv

    if not found and subnet_scan:
        lan_ip = get_lan_ip()
        if not lan_ip.startswith("127."):
            try:
                net = ipaddress.IPv4Network(f"{lan_ip}/24", strict=False)
                candidates = [str(host) for host in net.hosts() if str(host) != lan_ip]
            except ValueError:
                candidates = []

            sem = asyncio.Semaphore(max_concurrency)

            async def _probe(candidate_ip: str) -> DiscoveredTV | None:
                async with sem:
                    return await asyncio.to_thread(probe_samsung_rest, candidate_ip, 8001, 0.45)

            results = await asyncio.gather(*(_probe(ip) for ip in candidates))
            for tv in results:
                if tv is not None:
                    found[tv.ip] = tv

    return list(found.values())

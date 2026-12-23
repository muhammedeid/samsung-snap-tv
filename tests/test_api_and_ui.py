"""End-to-end REST API, WebSocket, QR SVG, media upload, and HTML page tests."""

from __future__ import annotations

import json
import urllib.request
from io import BytesIO

from PIL import Image

from snaptv.server.qr import encode_qr_matrix, generate_qr_svg


def _req(url: str, method: str = "GET", body: dict | None = None) -> tuple[int, str]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=5.0) as resp:
        return resp.status, resp.read().decode("utf-8")


def test_qr_matrix_structure_and_svg() -> None:
    mat = encode_qr_matrix("http://192.168.1.24:8765/remote")
    n = len(mat)
    assert n in (21, 25, 29, 33)
    # Check 7x7 finder corners are dark borders
    for (r0, c0) in ((0, 0), (0, n - 7), (n - 7, 0)):
        assert all(mat[r0][c0 + i] for i in range(7))
        assert all(mat[r0 + 6][c0 + i] for i in range(7))
        assert all(mat[r0 + 3][c0 + i] for i in (0, 2, 3, 4, 6))
    svg = generate_qr_svg("http://192.168.1.24:8765/remote")
    assert "<svg" in svg and "<path" in svg and "</svg>" in svg


def test_all_pages_and_apis(live_snaptv_server) -> None:
    base, _state = live_snaptv_server

    # HTML pages
    for path in ("/", "/remote", "/tv/prayer", "/tv/slideshow", "/tv/ambient"):
        code, html = _req(base + path)
        assert code == 200
        assert "<!DOCTYPE html>" in html

    # Status & demo snap simulate
    code, raw = _req(base + "/api/status")
    assert code == 200
    st = json.loads(raw)
    assert st["tv"]["demo_mode"] is True

    code, raw = _req(base + "/api/audio/simulate", "POST", {"count": 1})
    assert code == 200
    assert json.loads(raw)["tv"]["is_paused"] is True

    code, raw = _req(base + "/api/audio/simulate", "POST", {"count": 3})
    assert code == 200
    assert json.loads(raw)["tv"]["is_muted"] is True

    # Apps, text, cast, scenes
    code, raw = _req(base + "/api/tv/app", "POST", {"app": "youtube"})
    assert code == 200 and json.loads(raw)["result"]["app_id"] == "111299001912"

    code, raw = _req(base + "/api/tv/text", "POST", {"text": "Cairo live", "press_enter": True})
    assert code == 200 and json.loads(raw)["tv"]["last_text"] == "Cairo live"

    code, raw = _req(base + "/api/tv/open-url", "POST", {"url": "https://youtu.be/dQw4w9WgXcQ"})
    assert code == 200 and json.loads(raw)["result"]["mode"] == "youtube_deep_link"

    code, raw = _req(base + "/api/scenes/prayer_screen/run", "POST", {})
    assert code == 200 and "/tv/prayer" in json.loads(raw)["url"]

    # QR and MCP config endpoints
    code, raw = _req(base + "/api/qr?path=/remote")
    assert code == 200 and "<svg" in json.loads(raw)["svg"]
    code, raw = _req(base + "/api/mcp-config")
    assert code == 200 and "samsung-snaptv" in json.loads(raw)["claude_desktop_config"]["mcpServers"]

    # Photo list (seed artwork generated!) + upload + delete
    code, raw = _req(base + "/api/media/photos")
    assert code == 200
    items = json.loads(raw)["items"]
    assert len(items) == 3

    buf = BytesIO()
    Image.new("RGB", (64, 64), (200, 150, 80)).save(buf, format="PNG")
    boundary = "----SnapTVTestBoundary"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="test_pic.png"\r\n'
        f"Content-Type: image/png\r\n\r\n"
    ).encode("utf-8") + buf.getvalue() + f"\r\n--{boundary}--\r\n".encode("utf-8")
    up_req = urllib.request.Request(
        base + "/api/media/photos/upload",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    with urllib.request.urlopen(up_req, timeout=5.0) as resp:
        uploaded = json.loads(resp.read().decode("utf-8"))["item"]
    assert uploaded["name"].endswith("test_pic.png")

    code, raw = _req(base + f"/api/media/photos/{uploaded['name']}", "DELETE")
    assert code == 200 and json.loads(raw)["ok"] is True

"""Tests for SamsungTVClient, discovery, auto-reconnect, explicit play/pause, text, cast, and WoL."""

from __future__ import annotations

import asyncio
import base64

import pytest

from snaptv.config import TVConfig
from snaptv.samsung.client import SamsungTVClient
from snaptv.samsung.discovery import probe_samsung_rest
from snaptv.samsung.keys import extract_youtube_video_id, get_app_by_alias
from snaptv.samsung.wol import build_magic_packet


def test_wol_magic_packet_exact_bytes() -> None:
    pkt = build_magic_packet("AA:BB:CC:DD:EE:FF")
    assert len(pkt) == 102
    assert pkt[:6] == b"\xff" * 6
    assert pkt[6:] == bytes.fromhex("aabbccddeeff") * 16

    pkt_dash = build_magic_packet("aa-bb-cc-dd-ee-ff")
    assert pkt_dash == pkt

    with pytest.raises(ValueError):
        build_magic_packet("not-a-mac")


def test_youtube_id_and_app_aliases() -> None:
    assert extract_youtube_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ") == "dQw4w9WgXcQ"
    assert extract_youtube_video_id("https://youtu.be/dQw4w9WgXcQ?t=10") == "dQw4w9WgXcQ"
    assert extract_youtube_video_id("https://m.youtube.com/shorts/abc123DEF45") == "abc123DEF45"
    assert extract_youtube_video_id("https://example.com/page") is None

    assert get_app_by_alias("يوتيوب").id == "111299001912"
    assert get_app_by_alias("netflix").id == "3201907018807"
    assert get_app_by_alias("شاهد").id == "3201704012147"


def test_probe_samsung_rest(mock_tv) -> None:
    info = probe_samsung_rest("127.0.0.1", port=mock_tv.port, timeout=2.0)
    assert info is not None
    assert info.name == "Living Room QLED"
    assert info.model == "QN65Q70D"
    assert info.mac == "11:22:33:44:55:66"
    assert info.power_state == "on"


def test_samsung_client_token_reconnect_and_commands(mock_tv) -> None:
    saved_tokens: list[str] = []

    def on_save(cfg: TVConfig) -> None:
        if cfg.token:
            saved_tokens.append(cfg.token)

    async def _run() -> None:
        cfg = TVConfig(ip="127.0.0.1", port=mock_tv.port, use_ssl=False, demo_mode=False)
        client = SamsungTVClient(cfg, on_config_update=on_save, rest_port=mock_tv.port)
        st = await client.connect(timeout=5.0)
        assert st["connected"] is True
        assert cfg.token == "MOCK_TOKEN_98765"
        assert "MOCK_TOKEN_98765" in saved_tokens
        assert cfg.mac == "11:22:33:44:55:66"

        async def _wait_msgs(count: int) -> None:
            for _ in range(40):
                if len(mock_tv.received_messages) >= count:
                    return
                await asyncio.sleep(0.025)

        # Play/Pause must send explicit KEY_PAUSE then KEY_PLAY (never KEY_ENTER)
        await client.play_pause()
        await client.play_pause()
        await _wait_msgs(2)
        keys = [m["params"]["DataOfCmd"] for m in mock_tv.received_messages if m["method"] == "ms.remote.control"]
        assert keys == ["KEY_PAUSE", "KEY_PLAY"]
        assert "KEY_ENTER" not in keys

        # Force drop socket (simulating Samsung 60s silent timeout) -> next command MUST auto-reconnect & succeed
        before_connects = mock_tv.connect_count
        mock_tv.force_drop_sockets()
        for _ in range(20):
            if not client.is_connected:
                break
            await asyncio.sleep(0.02)
        assert not client.is_connected
        await client.volume_action("mute")
        await _wait_msgs(3)
        assert mock_tv.connect_count >= before_connects + 1
        keys = [m["params"]["DataOfCmd"] for m in mock_tv.received_messages if m["method"] == "ms.remote.control"]
        assert keys[-1] == "KEY_MUTE"

        # Keyboard UTF-8 text typing (Arabic included!)
        await client.send_text("مسلسل رمضان")
        await _wait_msgs(4)
        last = mock_tv.received_messages[-1]
        assert last["params"]["TypeOfRemote"] == "SendInputString"
        assert base64.b64decode(last["params"]["Cmd"]).decode("utf-8") == "مسلسل رمضان"

        # YouTube deep-link cast & browser URL cast
        res_yt = await client.open_url("https://youtu.be/dQw4w9WgXcQ")
        await _wait_msgs(5)
        assert res_yt["mode"] == "youtube_deep_link"
        launch_yt = mock_tv.received_messages[-1]["params"]["data"]
        assert launch_yt["appId"] == "111299001912"
        assert launch_yt["metaTag"] == "v=dQw4w9WgXcQ"

        res_web = await client.open_url("http://192.168.1.5:8765/tv/prayer")
        await _wait_msgs(6)
        assert res_web["mode"] == "samsung_browser"
        launch_web = mock_tv.received_messages[-1]["params"]["data"]
        assert launch_web["appId"] == "org.tizen.browser"
        assert launch_web["metaTag"] == "http://192.168.1.5:8765/tv/prayer"

        await client.disconnect()

    asyncio.run(_run())

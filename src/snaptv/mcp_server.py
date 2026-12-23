"""Pure-Python MCP (Model Context Protocol) JSON-RPC 2.0 stdio server for SnapTV Studio."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from typing import Any

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "samsung-snaptv", "version": "1.0.0"}

TOOLS: list[dict[str, Any]] = [
    {
        "name": "tv_status",
        "description": "Get current Samsung TV, snap listener, bedtime fade, screen-time, Cairo prayer, and meeting guard status.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "tv_discover",
        "description": "Scan the local Wi-Fi network for Samsung Smart TVs using SSDP and REST API v2.",
        "inputSchema": {
            "type": "object",
            "properties": {"subnet_scan": {"type": "boolean", "default": True}},
        },
    },
    {
        "name": "tv_power",
        "description": "Turn the Samsung TV on (Wake-on-LAN), off, or toggle power state.",
        "inputSchema": {
            "type": "object",
            "properties": {"action": {"type": "string", "enum": ["on", "off", "toggle"]}},
            "required": ["action"],
        },
    },
    {
        "name": "tv_media",
        "description": "Control playback explicitly using Play/Pause keys (never OK/Enter): play, pause, play_pause, stop, rewind, ff.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["play", "pause", "play_pause", "stop", "rewind", "ff"],
                }
            },
            "required": ["action"],
        },
    },
    {
        "name": "tv_volume",
        "description": "Change TV volume up/down by steps or toggle mute.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["up", "down", "mute"]},
                "steps": {"type": "integer", "minimum": 1, "maximum": 20, "default": 2},
            },
            "required": ["action"],
        },
    },
    {
        "name": "tv_send_key",
        "description": "Send a raw Samsung Tizen remote key such as KEY_HOME, KEY_RETURN, KEY_SOURCE, KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT, KEY_ENTER.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "key": {"type": "string"},
                "times": {"type": "integer", "minimum": 1, "maximum": 10, "default": 1},
            },
            "required": ["key"],
        },
    },
    {
        "name": "tv_type_text",
        "description": "Type text from the laptop directly into the focused input field on the Samsung TV (e.g. YouTube search).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "press_enter": {"type": "boolean", "default": False},
            },
            "required": ["text"],
        },
    },
    {
        "name": "tv_launch_app",
        "description": "Launch a Samsung TV app by name (YouTube, Netflix, Shahid, Prime Video, Spotify, Disney+, Apple TV, Watch It, Browser) or Tizen app ID.",
        "inputSchema": {
            "type": "object",
            "properties": {"app": {"type": "string"}},
            "required": ["app"],
        },
    },
    {
        "name": "tv_open_url",
        "description": "Cast a YouTube video link directly into the TV YouTube app, or open any URL in Samsung Internet.",
        "inputSchema": {
            "type": "object",
            "properties": {"url": {"type": "string"}},
            "required": ["url"],
        },
    },
    {
        "name": "tv_run_scene",
        "description": "Run a curated SnapTV scene: movie_night, youtube_chill, bedtime, prayer_screen, family_slideshow, ambient_frame, kids_mode, goodnight.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "scene_id": {
                    "type": "string",
                    "enum": [
                        "movie_night",
                        "youtube_chill",
                        "bedtime",
                        "prayer_screen",
                        "family_slideshow",
                        "ambient_frame",
                        "kids_mode",
                        "goodnight",
                    ],
                }
            },
            "required": ["scene_id"],
        },
    },
    {
        "name": "tv_bedtime_fade",
        "description": "Start or cancel a gradual bedtime volume fade-out followed by automatic power off.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["start", "cancel"]},
                "steps": {"type": "integer", "minimum": 1, "maximum": 30, "default": 10},
                "interval_seconds": {"type": "number", "minimum": 1, "maximum": 300, "default": 60},
                "power_off_after": {"type": "boolean", "default": True},
            },
            "required": ["action"],
        },
    },
    {
        "name": "tv_screen_time",
        "description": "Check today's TV viewing time or extend today's daily limit.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["status", "extend", "reset"]},
                "minutes": {"type": "integer", "minimum": 5, "maximum": 180, "default": 30},
            },
            "required": ["action"],
        },
    },
    {
        "name": "tv_prayer_times",
        "description": "Get Cairo prayer times, next prayer countdown, and Maghrib (Iftar) countdown.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "tv_cast_screen",
        "description": "Open one of SnapTV's full-screen web displays on the Samsung TV browser (prayer, slideshow, or ambient).",
        "inputSchema": {
            "type": "object",
            "properties": {"screen": {"type": "string", "enum": ["prayer", "slideshow", "ambient"]}},
            "required": ["screen"],
        },
    },
]


class SnapTVMCPServer:
    """Handles MCP JSON-RPC 2.0 requests proxying to a running SnapTV HTTP server."""

    def __init__(self, api_url: str) -> None:
        self.api_url = api_url.rstrip("/")

    def _http(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{self.api_url}{path}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Accept": "application/json"}
        if data is not None:
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=15.0) as resp:
                return json.loads(resp.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"SnapTV API error HTTP {exc.code}: {err_body}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(
                f"Cannot reach SnapTV Studio at {self.api_url}. Start SnapTV first (start.bat). ({exc})"
            ) from exc

    def _call_tool(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name == "tv_status":
            return self._http("GET", "/api/status")
        if name == "tv_discover":
            flag = "true" if args.get("subnet_scan", True) else "false"
            return self._http("POST", f"/api/tv/discover?subnet_scan={flag}", {})
        if name == "tv_power":
            return self._http("POST", "/api/tv/power", {"action": args["action"]})
        if name == "tv_media":
            return self._http("POST", "/api/tv/media", {"action": args["action"]})
        if name == "tv_volume":
            return self._http(
                "POST",
                "/api/tv/volume",
                {"action": args["action"], "steps": int(args.get("steps", 2))},
            )
        if name == "tv_send_key":
            return self._http(
                "POST",
                "/api/tv/key",
                {"key": args["key"], "times": int(args.get("times", 1))},
            )
        if name == "tv_type_text":
            return self._http(
                "POST",
                "/api/tv/text",
                {"text": args["text"], "press_enter": bool(args.get("press_enter", False))},
            )
        if name == "tv_launch_app":
            return self._http("POST", "/api/tv/app", {"app": args["app"]})
        if name == "tv_open_url":
            return self._http("POST", "/api/tv/open-url", {"url": args["url"]})
        if name == "tv_run_scene":
            return self._http("POST", f"/api/scenes/{args['scene_id']}/run", {})
        if name == "tv_bedtime_fade":
            if args["action"] == "cancel":
                return self._http("POST", "/api/automations/bedtime/cancel", {})
            return self._http(
                "POST",
                "/api/automations/bedtime/start",
                {
                    "steps": int(args.get("steps", 10)),
                    "interval_seconds": float(args.get("interval_seconds", 60)),
                    "power_off_after": bool(args.get("power_off_after", True)),
                },
            )
        if name == "tv_screen_time":
            act = args["action"]
            if act == "extend":
                return self._http(
                    "POST",
                    "/api/automations/screentime/extend",
                    {"minutes": int(args.get("minutes", 30))},
                )
            if act == "reset":
                return self._http("POST", "/api/automations/screentime/reset", {})
            return self._http("GET", "/api/automations/screentime")
        if name == "tv_prayer_times":
            return self._http("GET", "/api/automations/prayer")
        if name == "tv_cast_screen":
            mapping = {
                "prayer": "prayer_screen",
                "slideshow": "family_slideshow",
                "ambient": "ambient_frame",
            }
            sid = mapping.get(str(args.get("screen", "")))
            if not sid:
                raise ValueError(f"Unknown screen: {args.get('screen')}")
            return self._http("POST", f"/api/scenes/{sid}/run", {})
        raise ValueError(f"Unknown tool: {name}")

    def handle_request(self, msg: dict[str, Any]) -> dict[str, Any] | None:
        method = msg.get("method", "")
        msg_id = msg.get("id")
        params = msg.get("params") or {}

        # Notifications have no id and expect no response
        if msg_id is None:
            return None

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": SERVER_INFO,
                },
            }
        if method == "ping":
            return {"jsonrpc": "2.0", "id": msg_id, "result": {}}
        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}}
        if method == "tools/call":
            tool_name = str(params.get("name") or "")
            tool_args = params.get("arguments") or {}
            try:
                result = self._call_tool(tool_name, tool_args)
                return {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": json.dumps(result, ensure_ascii=False, indent=2),
                            }
                        ],
                        "isError": False,
                    },
                }
            except Exception as exc:
                return {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "content": [{"type": "text", "text": str(exc)}],
                        "isError": True,
                    },
                }

        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }


def run_stdio_server(api_url: str | None = None) -> None:
    """Run line-delimited JSON-RPC 2.0 MCP server on stdin/stdout."""
    url = api_url or os.environ.get("SNAPTV_API_URL", "http://127.0.0.1:8765")
    server = SnapTVMCPServer(url)
    for line in sys.stdin:
        text = line.strip()
        if not text:
            continue
        try:
            msg = json.loads(text)
        except ValueError:
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": "Parse error"},
            }
            sys.stdout.write(json.dumps(err) + "\n")
            sys.stdout.flush()
            continue
        resp = server.handle_request(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()

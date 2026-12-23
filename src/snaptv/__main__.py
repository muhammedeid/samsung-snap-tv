"""Command-line entry point for SnapTV Studio."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import threading
import time
import webbrowser

import uvicorn

from snaptv.config import ConfigStore, TVConfig
from snaptv.mcp_server import run_stdio_server
from snaptv.samsung.client import SamsungTVClient
from snaptv.samsung.discovery import discover_samsung_tvs
from snaptv.server.app import create_app


def _cmd_serve(args: argparse.Namespace) -> None:
    app = create_app(demo_mode=True if args.demo else None, port_override=args.port)
    if args.open_browser:
        url = f"http://127.0.0.1:{args.port}/"

        def _open() -> None:
            time.sleep(1.2)
            webbrowser.open(url)

        threading.Thread(target=_open, daemon=True).start()
    uvicorn.run(app, host=args.host, port=args.port, log_level=args.log_level)


def _cmd_discover(args: argparse.Namespace) -> None:
    tvs = asyncio.run(discover_samsung_tvs(timeout=args.timeout, subnet_scan=not args.no_scan))
    print(json.dumps([t.to_dict() for t in tvs], ensure_ascii=False, indent=2))


def _cmd_test_tv(args: argparse.Namespace) -> None:
    async def _run() -> None:
        store = ConfigStore()
        cfg = TVConfig(ip=args.ip, remote_name="SnapTV Test")
        if store.config.tv.ip == args.ip and store.config.tv.token:
            cfg.token = store.config.tv.token
        client = SamsungTVClient(cfg, on_config_update=lambda c: store.save(store.config.model_copy(update={"tv": c})))
        print(f"Connecting to Samsung TV at {args.ip}... Press 'Allow' on the TV if prompted.")
        await client.connect(timeout=20.0)
        print("Connected! Sending KEY_PAUSE test...")
        res = await client.pause()
        print("Result:", json.dumps(res, ensure_ascii=False))
        await client.disconnect()

    asyncio.run(_run())


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="snaptv", description="SnapTV Studio for Samsung Smart TV")
    sub = parser.add_subparsers(dest="command", required=True)

    p_serve = sub.add_parser("serve", help="Run SnapTV web studio, API, and audio listener")
    p_serve.add_argument("--host", default="0.0.0.0")
    p_serve.add_argument("--port", type=int, default=8765)
    p_serve.add_argument("--demo", action="store_true", help="Run with simulated Samsung QLED TV")
    p_serve.add_argument("--open-browser", action="store_true")
    p_serve.add_argument("--log-level", default="info")
    p_serve.set_defaults(func=_cmd_serve)

    p_mcp = sub.add_parser("mcp", help="Run MCP JSON-RPC stdio server for Claude / AI clients")
    p_mcp.add_argument("--api-url", default=None, help="SnapTV API URL (default http://127.0.0.1:8765)")
    p_mcp.set_defaults(func=lambda a: run_stdio_server(a.api_url))

    p_disc = sub.add_parser("discover", help="Scan Wi-Fi for Samsung Smart TVs")
    p_disc.add_argument("--timeout", type=float, default=2.5)
    p_disc.add_argument("--no-scan", action="store_true", help="Skip /24 fallback scan")
    p_disc.set_defaults(func=_cmd_discover)

    p_test = sub.add_parser("test-tv", help="Connect to a Samsung TV IP and send KEY_PAUSE")
    p_test.add_argument("--ip", required=True)
    p_test.set_defaults(func=_cmd_test_tv)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main(sys.argv[1:])

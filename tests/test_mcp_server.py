"""Subprocess stdio JSON-RPC 2.0 tests for the SnapTV MCP Server."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

SRC_DIR = str(Path(__file__).resolve().parents[1] / "src")


def test_mcp_server_stdio_roundtrip(live_snaptv_server) -> None:
    base_url, _ = live_snaptv_server
    env = dict(os.environ)
    env["PYTHONPATH"] = SRC_DIR
    env["SNAPTV_API_URL"] = base_url

    proc = subprocess.Popen(
        [sys.executable, "-m", "snaptv", "mcp", "--api-url", base_url],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
    )
    assert proc.stdin is not None and proc.stdout is not None

    def _rpc(msg: dict) -> dict:
        proc.stdin.write(json.dumps(msg) + "\n")
        proc.stdin.flush()
        line = proc.stdout.readline()
        assert line, f"MCP exited early; stderr={proc.stderr.read() if proc.stderr else ''}"
        return json.loads(line)

    try:
        init_res = _rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        assert init_res["result"]["protocolVersion"] == "2024-11-05"
        assert init_res["result"]["serverInfo"]["name"] == "samsung-snaptv"

        list_res = _rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        names = [t["name"] for t in list_res["result"]["tools"]]
        assert len(names) == 14
        assert "tv_media" in names and "tv_prayer_times" in names and "tv_launch_app" in names

        st_res = _rpc(
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "tv_status", "arguments": {}}}
        )
        assert st_res["result"]["isError"] is False
        st_json = json.loads(st_res["result"]["content"][0]["text"])
        assert st_json["tv"]["demo_mode"] is True

        app_res = _rpc(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "tv_launch_app", "arguments": {"app": "netflix"}},
            }
        )
        assert app_res["result"]["isError"] is False
        assert "Netflix" in app_res["result"]["content"][0]["text"]

        pr_res = _rpc(
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {"name": "tv_prayer_times", "arguments": {}},
            }
        )
        assert pr_res["result"]["isError"] is False
        assert "Maghrib" in pr_res["result"]["content"][0]["text"]
    finally:
        proc.terminate()
        proc.wait(timeout=3.0)

"""Minimal client for DuckStation's built-in MCP server (Streamable HTTP, /mcp).

Enable it in the portable settings.ini: [Debug] EnableMCPServer = true, MCPServerPort.
    python tools/test/duckstation_mcp.py get_status
    python tools/test/duckstation_mcp.py read_memory '{"address": "0x8005D2C4", "length": 4}'
"""
from __future__ import annotations

import argparse
import json
import urllib.request

DEFAULT_URL = "http://127.0.0.1:2347/mcp"


class DuckMcp:
    def __init__(self, url: str = DEFAULT_URL, timeout: float = 30.0):
        self.url, self.timeout, self.session, self._id = url, timeout, None, 0
        self._rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                 "clientInfo": {"name": "bag2jp-test", "version": "1"}})
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def _post(self, body: dict) -> dict | None:
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if self.session:
            headers["MCP-Session-Id"] = self.session
        req = urllib.request.Request(self.url, json.dumps(body).encode(), headers)
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            self.session = resp.headers.get("MCP-Session-Id") or self.session
            text = resp.read().decode("utf-8", "replace")
        if not text.strip():
            return None
        if "text/event-stream" in (resp.headers.get("Content-Type") or ""):
            datas = [line[5:].strip() for line in text.splitlines() if line.startswith("data:")]
            text = datas[-1] if datas else "{}"
        return json.loads(text)

    def _rpc(self, method: str, params: dict) -> dict:
        self._id += 1
        reply = self._post({"jsonrpc": "2.0", "id": self._id, "method": method, "params": params}) or {}
        if "error" in reply:
            raise RuntimeError(f"{method}: {reply['error']}")
        return reply.get("result", {})

    def call(self, tool: str, **arguments) -> object:
        result = self._rpc("tools/call", {"name": tool, "arguments": arguments})
        texts = [c.get("text", "") for c in result.get("content", []) if c.get("type") == "text"]
        if result.get("isError"):
            raise RuntimeError(f"{tool}: {' '.join(texts)}")
        if "structuredContent" in result:
            return result["structuredContent"]
        joined = "\n".join(texts)
        try:
            return json.loads(joined)
        except ValueError:
            return joined


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("tool")
    parser.add_argument("arguments", nargs="?", default="{}")
    parser.add_argument("--url", default=DEFAULT_URL)
    args = parser.parse_args()
    print(json.dumps(DuckMcp(args.url).call(args.tool, **json.loads(args.arguments)), indent=1))


if __name__ == "__main__":
    main()

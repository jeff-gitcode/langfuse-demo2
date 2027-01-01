#!/usr/bin/env python3
"""Local proxy for GitNexus wiki against OpenCode Go.

Injects `x-opencode-session` + Authorization, converts streaming requests to a
non-streaming upstream call (reasoning models return empty streaming chunks),
enforces a max_tokens floor, and retries empty content.

Usage:
    python scripts/opencode_proxy.py [--port 8787]
"""

from __future__ import annotations

import argparse
import json
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_env() -> dict[str, str]:
    env: dict[str, str] = {}
    path = ROOT / ".env"
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                key, value = line.split("=", 1)
                env[key.strip()] = value.strip()
    import os

    for key in ("OPENCODE_BASE_URL", "OPENCODE_API_KEY", "OPENCODE_MODEL", "OPENCODE_SESSION_ID"):
        if os.environ.get(key):
            env[key] = os.environ[key]
    return env


class ProxyHandler(BaseHTTPRequestHandler):
    env: dict[str, str] = {}

    def log_message(self, *args: object) -> None:
        return

    def _forward(self, payload: bytes) -> tuple[int, bytes, dict]:
        upstream = self.env["OPENCODE_BASE_URL"].rstrip("/")
        path = self.path[3:] if self.path.startswith("/v1") else self.path
        request = urllib.request.Request(upstream + path, data=payload, method="POST")
        for key, value in self.headers.items():
            if key.lower() in {"host", "content-length", "connection", "accept-encoding", "authorization"}:
                continue
            request.add_header(key, value)
        request.add_header("x-opencode-session", self.env.get("OPENCODE_SESSION_ID", "langfuse-demo2"))
        request.add_header("Authorization", f"Bearer {self.env['OPENCODE_API_KEY']}")
        with urllib.request.urlopen(request, timeout=600) as response:
            return response.status, response.read(), dict(response.headers)

    def _reply(self, status: int, body: bytes, content_type: str = "application/json") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length)
        try:
            payload = json.loads(body.decode("utf-8"))
        except Exception:
            payload = None
        wants_stream = isinstance(payload, dict) and bool(payload.get("stream"))
        if not wants_stream:
            try:
                status, data, headers = self._forward(body)
                self._reply(status, data, headers.get("Content-Type", "application/json"))
            except Exception as exc:  # noqa: BLE001
                self._reply(502, f"{type(exc).__name__}: {exc}".encode())
            return

        payload["stream"] = False
        payload["max_tokens"] = max(int(payload.get("max_tokens") or 0), 6000)
        encoded = json.dumps(payload).encode("utf-8")
        content = ""
        parsed: dict = {}
        try:
            for _attempt in range(3):
                _, data, _ = self._forward(encoded)
                parsed = json.loads(data.decode("utf-8"))
                content = parsed["choices"][0]["message"].get("content") or ""
                if content.strip():
                    break
            if not content.strip():
                self._reply(502, b"empty content from upstream")
                return
            chunk = {
                "id": parsed.get("id", "chatcmpl-proxy"),
                "object": "chat.completion.chunk",
                "model": parsed.get("model", ""),
                "choices": [{"index": 0, "delta": {"content": content}, "finish_reason": None}],
            }
            done = {
                "id": parsed.get("id", "chatcmpl-proxy"),
                "object": "chat.completion.chunk",
                "model": parsed.get("model", ""),
                "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
            }
            sse = (
                f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
                f"data: {json.dumps(done, ensure_ascii=False)}\n\n"
                "data: [DONE]\n\n"
            ).encode("utf-8")
            self._reply(200, sse, "text/event-stream")
        except Exception as exc:  # noqa: BLE001
            self._reply(502, f"{type(exc).__name__}: {exc}".encode())


def main() -> int:
    parser = argparse.ArgumentParser(description="OpenCode proxy for gitnexus wiki.")
    parser.add_argument("--port", type=int, default=8787)
    args = parser.parse_args()
    env = _load_env()
    missing = [k for k in ("OPENCODE_BASE_URL", "OPENCODE_API_KEY") if not env.get(k)]
    if missing:
        print(f"missing env: {missing} (check .env)")
        return 1
    ProxyHandler.env = env
    print(f"opencode proxy listening on http://127.0.0.1:{args.port} -> {env['OPENCODE_BASE_URL']}")
    ThreadingHTTPServer(("127.0.0.1", args.port), ProxyHandler).serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

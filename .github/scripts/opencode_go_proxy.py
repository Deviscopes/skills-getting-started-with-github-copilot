#!/usr/bin/env python3
"""Local OpenAI & Anthropic-Messages compatible proxy for OpenCode Go.

Forwards requests from GitHub Actions tools (gh-aw Copilot BYOK, DeepSeek CR,
DeepSeek Harness for GitHub) to https://opencode.ai/zen/go/v1 using the
repository OPENCODE_API_KEY secret and required x-opencode-session header.
"""

import http.server
import json
import os
import socketserver
import sys
import urllib.error
import urllib.request
import uuid

UPSTREAM_BASE = os.environ.get("OPENCODE_GO_BASE_URL", "https://opencode.ai/zen/go/v1").rstrip("/")
API_KEY = os.environ.get("OPENCODE_API_KEY", "")
DEFAULT_MODEL = os.environ.get("OPENCODE_GO_MODEL", "deepseek-v4.1-flash")
SESSION_ID = os.environ.get("OPENCODE_SESSION_ID", f"ses_{uuid.uuid4().hex}")
PORT = int(os.environ.get("OPENCODE_PROXY_PORT", "4141"))
HOST = os.environ.get("OPENCODE_PROXY_HOST", "0.0.0.0")

MODEL_ALIASES = {
    "deepseek-chat": DEFAULT_MODEL,
    "deepseek-reasoner": DEFAULT_MODEL,
    "deepseek-flash": DEFAULT_MODEL,
    "deepseek-v4-flash": DEFAULT_MODEL,
    "deepseek-v4.1": DEFAULT_MODEL,
    "deepseek-v4": DEFAULT_MODEL,
    "opencode-go/deepseek-v4.1-flash": DEFAULT_MODEL,
}


class ReusableTCPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    allow_reuse_address = True
    daemon_threads = True


class OpenCodeGoProxyHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args: object) -> None:
        sys.stderr.write(f"[opencode-go-proxy] {self.address_string()} {fmt % args}\n")
        sys.stderr.flush()

    def _send_json(self, status: int, payload: dict) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path in ("/health", "/healthz", "/"):
            self._send_json(200, {"status": "ok", "model": DEFAULT_MODEL, "upstream": UPSTREAM_BASE})
            return
        if path in ("/models", "/v1/models"):
            self._send_json(
                200,
                {
                    "object": "list",
                    "data": [
                        {
                            "id": DEFAULT_MODEL,
                            "object": "model",
                            "created": 1765000000,
                            "owned_by": "opencode-go",
                        },
                        {
                            "id": "deepseek-flash",
                            "object": "model",
                            "created": 1765000000,
                            "owned_by": "opencode-go",
                        },
                    ],
                },
            )
            return
        self._send_json(404, {"error": {"message": f"Not found: {path}"}})

    def _normalize_path(self, raw_path: str) -> str:
        path = raw_path.split("?", 1)[0]
        if path.startswith("/anthropic/"):
            path = path[len("/anthropic"):]
        while path.startswith("/v1/"):
            path = path[3:]
        if not path.startswith("/"):
            path = "/" + path
        return path

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length) if length > 0 else b"{}"
        upstream_path = self._normalize_path(self.path)

        try:
            data = json.loads(body.decode("utf-8"))
            if isinstance(data, dict):
                m = data.get("model")
                if not m or m in MODEL_ALIASES:
                    data["model"] = MODEL_ALIASES.get(m, DEFAULT_MODEL)
                body = json.dumps(data).encode("utf-8")
        except Exception:
            pass

        key = API_KEY
        if not key:
            auth = self.headers.get("Authorization", "")
            if auth.lower().startswith("bearer "):
                key = auth[7:].strip()
            elif self.headers.get("x-api-key"):
                key = self.headers.get("x-api-key", "").strip()

        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Accept": self.headers.get("Accept", "*/*"),
            "User-Agent": "opencode/2.5.1",
            "x-opencode-session": SESSION_ID,
            "x-opencode-request": f"req_{uuid.uuid4().hex}",
        }
        if upstream_path == "/messages":
            headers["x-api-key"] = key
            headers["anthropic-version"] = self.headers.get("anthropic-version", "2023-06-01")
            if self.headers.get("anthropic-beta"):
                headers["anthropic-beta"] = self.headers["anthropic-beta"]

        req = urllib.request.Request(
            f"{UPSTREAM_BASE}{upstream_path}",
            data=body,
            method="POST",
            headers=headers,
        )
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                self.send_response(resp.status)
                ct = resp.headers.get("Content-Type", "application/json")
                self.send_header("Content-Type", ct)
                is_stream = "text/event-stream" in ct.lower()
                if is_stream:
                    self.send_header("Cache-Control", "no-cache")
                    self.send_header("Connection", "close")
                    self.end_headers()
                    while True:
                        chunk = resp.read(4096)
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        self.wfile.flush()
                else:
                    raw = resp.read()
                    self.send_header("Content-Length", str(len(raw)))
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.wfile.write(raw)
        except urllib.error.HTTPError as err:
            raw = err.read()
            self.send_response(err.code)
            self.send_header("Content-Type", err.headers.get("Content-Type", "application/json"))
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(raw)
        except Exception as exc:
            self._send_json(502, {"error": {"message": f"Proxy error: {exc}"}})


def main() -> None:
    if not API_KEY:
        sys.stderr.write(
            "[opencode-go-proxy] WARNING: OPENCODE_API_KEY env var is empty; relying on request headers.\n"
        )
    server = ReusableTCPServer((HOST, PORT), OpenCodeGoProxyHandler)
    sys.stderr.write(
        f"[opencode-go-proxy] Listening on http://{HOST}:{PORT} -> {UPSTREAM_BASE} (model={DEFAULT_MODEL})\n"
    )
    sys.stderr.flush()
    server.serve_forever()


if __name__ == "__main__":
    main()

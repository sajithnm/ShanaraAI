"""Small standard-library HTTP server for local Shanara render jobs."""

from __future__ import annotations

import json
import select
import socket
import tempfile
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from .manifest import validate_manifest
from .render import RenderError, render_manifest_to_mp4
from .backgrounds import BackgroundError, generate_background, BackgroundLibraryStore


BACKGROUND_STORE = BackgroundLibraryStore()


class RenderRequestHandler(BaseHTTPRequestHandler):
    server_version = "ShanaraRenderServer/0.1"

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/health":
            self._send_json(HTTPStatus.OK, {"status": "ok"})
            return
        if self.path.startswith("/thumbnails/"):
            parts = self.path.split("/", 3)
            if len(parts) < 4:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})
                return
            project_id = parts[2]
            filename = parts[3]
            from .projects import _safe_project_id

            try:
                _safe_project_id(project_id)
            except Exception:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid project id"})
                return
            path = Path("render_cache") / project_id / filename
            if not path.is_file():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "thumbnail not found"})
                return
            data = path.read_bytes()
            content_type = "image/png" if filename.endswith(".png") else "application/octet-stream"
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            try:
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass
            return
        if self.path == "/backgrounds":
            self._send_json(HTTPStatus.OK, {"backgrounds": BACKGROUND_STORE.list_ids()})
            return
        if self.path.startswith("/backgrounds/"):
            background_id = self.path.split("/", 2)[-1]
            try:
                path = BACKGROUND_STORE.get(background_id)
            except FileNotFoundError:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "background not found"})
                return
            data = path.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            try:
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass
            return
        self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path == "/backgrounds/generate":
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            try:
                payload = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid JSON"})
                return
            prompt = payload.get("prompt", "")
            width = int(payload.get("width", 1280))
            height = int(payload.get("height", 720))
            background_id = payload.get("id") or f"bg-{len(BACKGROUND_STORE.list_ids()) + 1}"
            try:
                output = Path(tempfile.mkdtemp()) / f"{background_id}.png"
                generate_background(prompt, width, height, output)
                BACKGROUND_STORE.save(background_id, output)
            except (BackgroundError, ValueError) as error:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
                return
            self._send_json(HTTPStatus.OK, {"id": background_id, "width": width, "height": height})
            return

        if self.path != "/render":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})
            return

        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        try:
            manifest = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid JSON"})
            return

        force_scene_ids = manifest.pop("regenerateSceneIds", None)
        if not isinstance(force_scene_ids, list):
            force_scene_ids = []
        force_scene_ids = [str(item) for item in force_scene_ids if str(item).strip()]

        errors = validate_manifest(manifest)
        if errors:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid manifest", "details": errors})
            return

        def client_disconnected() -> bool:
            try:
                readable, _, _ = select.select([self.request], [], [], 0)
                if not readable:
                    return False
                peeked = self.request.recv(1, socket.MSG_PEEK)
                return peeked == b""
            except (OSError, ValueError):
                return True

        try:
            with tempfile.TemporaryDirectory(prefix="shanara-job-") as temp_dir:
                output = Path(temp_dir) / "output.mp4"
                render_manifest_to_mp4(
                    manifest,
                    output,
                    is_cancelled=client_disconnected,
                    cache_root=Path("render_cache"),
                    force_scene_ids=set(force_scene_ids),
                    project_id=manifest.get("projectId"),
                )
                data = output.read_bytes()
        except RenderError as error:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(error)})
            return
        except Exception as error:  # pragma: no cover - defensive
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(error)})
            return

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Content-Disposition", 'attachment; filename="shanara-output.mp4"')
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A003
        return

    def _send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass


def run_server(host: str = "0.0.0.0", port: int = 8000) -> None:
    with ThreadingHTTPServer((host, port), RenderRequestHandler) as httpd:
        httpd.serve_forever()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Shanara local render server")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    run_server(args.host, args.port)

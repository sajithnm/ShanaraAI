import json
import socket
import tempfile
import threading
import time
import unittest
from http.server import ThreadingHTTPServer

from shanara.server import RenderRequestHandler
from shanara.render import RenderError, render_manifest_to_mp4


def _manifest(duration_ms=10000):
    return {
        "schemaVersion": 2,
        "projectId": "project-1",
        "title": "Demo",
        "settings": {"resolution": "720p", "fps": 30, "aspectRatio": "16:9"},
        "assets": [],
        "story": "Scene one.",
        "scenes": [
            {
                "id": "scene-1",
                "name": "Scene 1",
                "durationMs": duration_ms,
                "backgroundAssetId": None,
                "lightingPreset": "studio",
                "camera": {"preset": "medium", "position": [0, 0, 5], "target": [0, 0, 0]},
                "entities": [],
                "audioTracks": [],
                "textTracks": [],
                "transitionOut": {"type": "cut", "durationMs": 0},
            }
        ],
        "timeline": {"sceneOrder": ["scene-1"], "transitions": [], "markers": [], "tracks": []},
    }


class ServerTests(unittest.TestCase):
    def test_cancelled_render_raises_render_error(self):
        manifest = _manifest(1000)
        with tempfile.TemporaryDirectory() as temp_dir:
            output = temp_dir + "/out.mp4"
            with self.assertRaises(RenderError):
                render_manifest_to_mp4(manifest, output, is_cancelled=lambda: True)

    def test_non_cancelled_render_succeeds(self):
        manifest = _manifest(1000)
        with tempfile.TemporaryDirectory() as temp_dir:
            output = temp_dir + "/out.mp4"
            result = render_manifest_to_mp4(manifest, output, is_cancelled=lambda: False)
            self.assertTrue(result.is_file())

    def test_disconnected_client_does_not_crash_server(self):
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), RenderRequestHandler)
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            manifest = _manifest(10000)
            body = json.dumps(manifest).encode("utf-8")
            request = (
                "POST /render HTTP/1.1\r\n"
                "Host: localhost\r\n"
                "Content-Type: application/json\r\n"
                "Content-Length: %d\r\n"
                "Connection: close\r\n\r\n" % len(body)
            ).encode("utf-8") + body
            sock = socket.create_connection(("127.0.0.1", port), timeout=5)
            sock.sendall(request)
            time.sleep(0.5)
            sock.close()

            # Give the server time to notice the disconnect and finish.
            time.sleep(3)

            health = socket.create_connection(("127.0.0.1", port), timeout=5)
            health.sendall(b"GET /health HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n")
            response = health.recv(1024).decode("utf-8", "replace")
            health.close()
            self.assertIn("200", response)
        finally:
            httpd.shutdown()
            httpd.server_close()
            thread.join(timeout=5)


if __name__ == "__main__":
    unittest.main()

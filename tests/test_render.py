import json
import os
import shutil
import tempfile
import unittest

from shanara.render import RenderError, render_manifest_to_mp4


def _manifest(scenes):
    return {
        "schemaVersion": 2,
        "projectId": "project-1",
        "title": "Demo",
        "settings": {"resolution": "720p", "fps": 30, "aspectRatio": "16:9"},
        "assets": [],
        "story": "Scene one.\nScene two.",
        "scenes": scenes,
        "timeline": {"sceneOrder": [s["id"] for s in scenes], "transitions": [], "markers": [], "tracks": []},
    }


class RenderTests(unittest.TestCase):
    def test_renders_valid_mp4(self):
        scene = {
            "id": "scene-1",
            "name": "Scene 1",
            "durationMs": 1000,
            "backgroundAssetId": None,
            "lightingPreset": "studio",
            "camera": {"preset": "medium", "position": [0, 0, 5], "target": [0, 0, 0]},
            "entities": [],
            "audioTracks": [],
            "textTracks": [],
            "transitionOut": {"type": "cut", "durationMs": 0},
        }
        manifest = _manifest([scene])
        with tempfile.TemporaryDirectory() as temp_dir:
            output = os.path.join(temp_dir, "out.mp4")
            result = render_manifest_to_mp4(manifest, output)
            self.assertTrue(result.is_file())
            self.assertGreater(result.stat().st_size, 0)
            self.assertEqual(result, __import__("pathlib").Path(output))

    def test_rejects_empty_scenes(self):
        manifest = _manifest([])
        with tempfile.TemporaryDirectory() as temp_dir:
            output = os.path.join(temp_dir, "out.mp4")
            with self.assertRaises(RenderError):
                render_manifest_to_mp4(manifest, output)

    def test_ffmpeg_output_is_mp4(self):
        scene = {
            "id": "scene-1",
            "name": "Scene 1",
            "durationMs": 1000,
            "backgroundAssetId": None,
            "lightingPreset": "studio",
            "camera": {"preset": "medium", "position": [0, 0, 5], "target": [0, 0, 0]},
            "entities": [],
            "audioTracks": [],
            "textTracks": [],
            "transitionOut": {"type": "cut", "durationMs": 0},
        }
        manifest = _manifest([scene])
        with tempfile.TemporaryDirectory() as temp_dir:
            output = os.path.join(temp_dir, "out.mp4")
            render_manifest_to_mp4(manifest, output)
            with open(output, "rb") as file:
                header = file.read(12)
            self.assertIn(b"ftyp", header)


if __name__ == "__main__":
    unittest.main()

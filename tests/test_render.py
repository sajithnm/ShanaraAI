import json
import os
import shutil
import subprocess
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

    def test_render_has_video_and_audio_streams(self):
        scene = {
            "id": "scene-1",
            "name": "Scene 1",
            "durationMs": 2000,
            "backgroundAssetId": None,
            "backgroundPrompt": "Mimi finds a red ball",
            "lightingPreset": "studio",
            "character": "Mimi",
            "characterId": "mimi",
            "characterProfile": {
                "id": "mimi",
                "name": "Mimi",
                "skinColor": "#fde68a",
                "shirtColor": "#6366f1",
                "pantsColor": "#1e40af",
                "eyeColor": "#111827",
                "mouthColor": "#7f1d1d",
            },
            "action": "Wave",
            "expression": "happy",
            "dialogue": "Mimi finds a red ball.",
            "camera": {"preset": "medium", "position": [0, 0, 5], "target": [0, 0, 0]},
            "entities": [],
            "audioTracks": [],
            "textTracks": [],
            "transitionOut": {"type": "cut", "durationMs": 0},
        }
        manifest = _manifest([scene])
        manifest["characters"] = [
            {"id": "mimi", "name": "Mimi", "skinColor": "#fde68a", "shirtColor": "#6366f1", "pantsColor": "#1e40af", "eyeColor": "#111827", "mouthColor": "#7f1d1d"}
        ]
        with tempfile.TemporaryDirectory() as temp_dir:
            output = os.path.join(temp_dir, "out.mp4")
            result = render_manifest_to_mp4(manifest, output)
            self.assertTrue(result.is_file())
            probe = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name", "-of", "json", str(result)],
                capture_output=True,
                text=True,
                check=True,
            )
            data = json.loads(probe.stdout)
            streams = data.get("streams", [])
            types = [stream.get("codec_type") for stream in streams]
            self.assertIn("video", types)
            self.assertIn("audio", types)
            # Decode the whole file to catch corrupt output.
            decode = subprocess.run(
                ["ffmpeg", "-v", "error", "-i", str(result), "-f", "null", "-"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(decode.returncode, 0, decode.stderr)


if __name__ == "__main__":
    unittest.main()

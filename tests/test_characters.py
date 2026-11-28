import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from shanara.characters import (
    CharacterLibraryError,
    CharacterLibraryStore,
    validate_character_definition,
)
from shanara.manifest import (
    get_referenced_animation_clip_ids,
    get_referenced_asset_ids,
    get_referenced_character_ids,
    validate_animation_clip_references,
    validate_asset_references,
    validate_character_references,
)
from shanara.projects import ProjectStore


class CharacterLibraryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.library = CharacterLibraryStore(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def valid_definition(self, character_id="char-1"):
        return {
            "id": character_id,
            "name": "Demo Character",
            "version": "1.0",
            "modelUri": "characters/demo.glb",
            "rigType": "humanoid",
            "expressions": ["smile", "blink"],
            "visemes": {"A": "viseme_A"},
            "animationClipIds": ["clip-idle"],
            "defaultVoiceAssetId": "voice-1",
            "tags": ["demo"],
            "license": {
                "source": "local",
                "licenseType": "CC0",
                "attribution": "none",
                "commercialUse": True,
            },
            "futureField": {"nested": True},
        }

    def test_create_and_get_character(self):
        definition = self.valid_definition()
        created = self.library.create_character(definition)
        self.assertEqual(created["id"], "char-1")
        loaded = self.library.get_character("char-1")
        self.assertEqual(loaded["name"], "Demo Character")
        self.assertEqual(loaded["futureField"], {"nested": True})

    def test_list_characters(self):
        self.library.create_character(self.valid_definition("char-1"))
        self.library.create_character(self.valid_definition("char-2"))
        ids = self.library.list_character_ids()
        self.assertEqual(ids, ["char-1", "char-2"])
        self.assertEqual(len(self.library.list_characters()), 2)

    def test_duplicate_character_rejected(self):
        self.library.create_character(self.valid_definition())
        with self.assertRaises(CharacterLibraryError):
            self.library.create_character(self.valid_definition())

    def test_invalid_character_rejected(self):
        with self.assertRaises(CharacterLibraryError):
            self.library.create_character({"id": "bad", "name": "No model"})

    def test_update_character_preserves_and_changes_fields(self):
        self.library.create_character(self.valid_definition())
        updated = self.library.update_character(
            "char-1",
            {"name": "Updated", "tags": ["updated"], "newFutureField": 42},
        )
        self.assertEqual(updated["name"], "Updated")
        self.assertEqual(updated["tags"], ["updated"])
        self.assertEqual(updated["newFutureField"], 42)
        self.assertEqual(updated["futureField"], {"nested": True})

    def test_delete_unused_character(self):
        self.library.create_character(self.valid_definition())
        result = self.library.delete_character("char-1")
        self.assertTrue(result["deleted"])
        self.assertEqual(result["references"], [])
        with self.assertRaises(FileNotFoundError):
            self.library.get_character("char-1")

    def test_delete_used_character_is_blocked(self):
        self.library.create_character(self.valid_definition())
        result = self.library.delete_character("char-1", referenced_by=["project-1"])
        self.assertFalse(result["deleted"])
        self.assertEqual(result["references"], ["project-1"])
        self.library.get_character("char-1")

    def test_validate_character_definition_with_available_refs(self):
        assets = {
            "voice-1": {"id": "voice-1", "type": "voice"},
            "model-1": {"id": "model-1", "type": "character"},
        }
        definition = self.valid_definition()
        definition["modelAssetId"] = "model-1"
        definition["animationClipIds"] = ["clip-missing"]
        errors = validate_character_definition(
            definition, available_asset_ids=assets, available_clip_ids={"clip-idle"}
        )
        self.assertTrue(any("animationClipIds references missing clip" in error for error in errors))

    def test_safe_project_id_validation(self):
        with self.assertRaises(CharacterLibraryError):
            self.library.create_character(self.valid_definition("../escape"))


class AssetReferenceValidationTests(unittest.TestCase):
    def test_asset_references_detect_missing_and_incorrect_type(self):
        manifest = {
            "schemaVersion": 2,
            "projectId": "project-1",
            "title": "Refs",
            "settings": {"resolution": "1080p", "fps": 30, "aspectRatio": "16:9"},
            "assets": [
                {"id": "bg-1", "type": "background", "uri": "bg.png", "hash": "0" * 64, "size": 1},
                {"id": "char-1", "type": "character", "uri": "char.glb", "hash": "0" * 64, "size": 1},
                {"id": "audio-1", "type": "music", "uri": "music.mp3", "hash": "0" * 64, "size": 1},
                {"id": "subtitle-1", "type": "subtitle", "uri": "sub.srt", "hash": "0" * 64, "size": 1},
                {"id": "anim-1", "type": "animation", "uri": "anim.glb", "hash": "0" * 64, "size": 1},
            ],
            "scenes": [
                {
                    "id": "scene-1",
                    "name": "Scene 1",
                    "durationMs": 1000,
                    "backgroundAssetId": "missing-bg",
                    "lightingPreset": "studio",
                    "camera": {"preset": "wide", "position": [0, 0, 5], "target": [0, 0, 0]},
                    "entities": [
                        {
                            "id": "entity-1",
                            "type": "character",
                            "assetId": "audio-1",
                            "characterId": "missing-char",
                            "transform": {"position": [0, 0, 0], "rotation": [0, 0, 0], "scale": 1},
                            "animationClip": "idle",
                            "expressionTrack": [],
                            "actions": [],
                            "movementTrack": [
                                {"timeMs": 0, "clipId": "missing-clip", "interpolation": "linear"}
                            ],
                            "voiceTrack": {"audioAssetId": "missing-audio", "startMs": 0},
                            "lipSyncTrack": {"visemeAssetId": "missing-viseme"},
                        }
                    ],
                    "audioTracks": [
                        {"id": "track-1", "kind": "music", "assetId": "char-1", "startMs": 0, "volume": 1, "fadeInMs": 0, "fadeOutMs": 0}
                    ],
                    "textTracks": [
                        {
                            "id": "subtitle-track-1",
                            "kind": "subtitle",
                            "text": "Hello",
                            "assetId": "char-1",
                            "startMs": 0,
                            "endMs": 1000,
                            "position": "bottom",
                            "style": "subtitle",
                        }
                    ],
                    "transitionOut": {"type": "cut", "durationMs": 0},
                }
            ],
            "timeline": {"sceneOrder": ["scene-1"], "transitions": [], "markers": [], "tracks": []},
        }
        available_assets = {asset["id"]: asset for asset in manifest["assets"]}
        errors = validate_asset_references(manifest, available_assets)
        self.assertTrue(any("backgroundAssetId references missing asset: missing-bg" in error for error in errors))
        self.assertTrue(any("assetId references asset with incorrect type: audio-1" in error for error in errors))
        self.assertTrue(any("audioAssetId references missing asset: missing-audio" in error for error in errors))
        self.assertTrue(any("visemeAssetId references missing asset: missing-viseme" in error for error in errors))
        self.assertTrue(any("clipId references missing asset: missing-clip" in error for error in errors))
        self.assertTrue(any("audioTracks[0].assetId references asset with incorrect type: char-1" in error for error in errors))
        self.assertTrue(any("textTracks[0].assetId references asset with incorrect type: char-1" in error for error in errors))

        character_errors = validate_character_references(manifest, {"char-library-1"})
        self.assertTrue(any("characterId references missing character: missing-char" in error for error in character_errors))

        clip_errors = validate_animation_clip_references(manifest, {"clip-idle"})
        self.assertTrue(any("clipId references missing animation clip: missing-clip" in error for error in clip_errors))

    def test_get_referenced_helpers(self):
        manifest = {
            "scenes": [
                {
                    "backgroundAssetId": "bg-1",
                    "entities": [
                        {
                            "assetId": "char-1",
                            "characterId": "char-lib-1",
                            "voiceTrack": {"audioAssetId": "voice-1"},
                            "lipSyncTrack": {"visemeAssetId": "viseme-1"},
                            "movementTrack": [{"clipId": "clip-1"}],
                        }
                    ],
                    "audioTracks": [{"assetId": "music-1"}],
                    "textTracks": [{"assetId": "subtitle-1"}],
                }
            ]
        }
        self.assertEqual(
            get_referenced_asset_ids(manifest),
            {"bg-1", "char-1", "voice-1", "viseme-1", "music-1", "subtitle-1"},
        )
        self.assertEqual(get_referenced_character_ids(manifest), {"char-lib-1"})
        self.assertEqual(get_referenced_animation_clip_ids(manifest), {"clip-1"})


class ProjectReferenceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.project_store = ProjectStore(self.temp_dir.name)
        self.library = CharacterLibraryStore(self.temp_dir.name + "/library")
        self.project_store.character_library = self.library

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_project_reference_validation_and_safe_deletion(self):
        manifest = self.project_store.create_project("Demo", project_id="project-1")
        asset = {
            "id": "asset-char-1",
            "type": "character",
            "uri": "characters/demo.glb",
            "hash": "0" * 64,
            "size": 1,
        }
        self.project_store.register_asset("project-1", asset)
        self.library.create_character(
            {
                "id": "char-lib-1",
                "name": "Lib Character",
                "modelUri": "characters/lib.glb",
                "rigType": "humanoid",
            }
        )
        manifest = self.project_store.load_project("project-1")
        manifest["scenes"].append(
            {
                "id": "scene-1",
                "name": "Scene 1",
                "durationMs": 1000,
                "backgroundAssetId": None,
                "lightingPreset": "studio",
                "camera": {"preset": "wide", "position": [0, 0, 5], "target": [0, 0, 0]},
                "entities": [
                    {
                        "id": "entity-1",
                        "type": "character",
                        "assetId": "asset-char-1",
                        "characterId": "char-lib-1",
                        "transform": {"position": [0, 0, 0], "rotation": [0, 0, 0], "scale": 1},
                        "animationClip": "idle",
                        "expressionTrack": [],
                        "actions": [],
                        "movementTrack": [],
                    }
                ],
                "audioTracks": [],
                "textTracks": [],
                "transitionOut": {"type": "cut", "durationMs": 0},
            }
        )
        manifest["timeline"]["sceneOrder"].append("scene-1")
        self.project_store.save_project("project-1", manifest)

        self.assertEqual(self.project_store.find_missing_references("project-1"), [])
        self.assertEqual(self.project_store.find_character_references("char-lib-1"), ["project-1"])

        result = self.project_store.delete_character_safely("char-lib-1")
        self.assertFalse(result["deleted"])
        self.assertEqual(result["references"], ["project-1"])
        self.library.get_character("char-lib-1")

        self.library.get_character("char-lib-1")


if __name__ == "__main__":
    unittest.main()


import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from shanara.manifest import (
    MANIFEST_SCHEMA_VERSION,
    ManifestValidationError,
    migrate_manifest,
    validate_manifest,
    validate_manifest_file,
    validate_manifest_or_raise,
)

FIXTURES = ROOT / "tests" / "fixtures"


class ManifestValidationTests(unittest.TestCase):
    def test_valid_manifest_has_no_errors(self):
        with (FIXTURES / "valid_manifest.json").open(encoding="utf-8") as file:
            manifest = json.load(file)
        self.assertEqual(validate_manifest(manifest), [])

    def test_invalid_manifest_has_errors(self):
        with (FIXTURES / "invalid_manifest.json").open(encoding="utf-8") as file:
            manifest = json.load(file)
        errors = validate_manifest(manifest)
        self.assertGreater(len(errors), 10)

    def test_missing_top_level_fields_fail(self):
        errors = validate_manifest({})
        self.assertIn("schemaVersion must be 2", errors)
        self.assertIn("projectId must be a non-empty string", errors)
        self.assertIn("title must be a non-empty string", errors)

    def test_non_object_manifest_fails(self):
        self.assertEqual(validate_manifest([]), ["manifest must be a JSON object"])

    def test_validate_or_raise_raises(self):
        with self.assertRaises(ManifestValidationError):
            validate_manifest_or_raise({})

    def test_file_validation_valid(self):
        self.assertEqual(validate_manifest_file(FIXTURES / "valid_manifest.json"), [])

    def test_file_validation_invalid(self):
        errors = validate_manifest_file(FIXTURES / "invalid_manifest.json")
        self.assertTrue(errors)

    def test_file_validation_missing_file(self):
        errors = validate_manifest_file(FIXTURES / "does_not_exist.json")
        self.assertTrue(errors)
        self.assertTrue(errors[0].startswith("unable to read manifest"))

    def test_migrate_supported_version(self):
        manifest = {"schemaVersion": MANIFEST_SCHEMA_VERSION}
        migrated = migrate_manifest(manifest)
        self.assertEqual(migrated, manifest)
        self.assertIsNot(migrated, manifest)

    def test_migrate_unsupported_version_fails(self):
        with self.assertRaises(ManifestValidationError):
            migrate_manifest({"schemaVersion": 99})

    def test_migrate_v1_to_v2(self):
        v1_manifest = {
            "schemaVersion": 1,
            "projectId": "project-1",
            "title": "Legacy",
            "settings": {"resolution": "1080p", "fps": 30, "aspectRatio": "16:9"},
            "assets": [],
            "scenes": [
                {
                    "id": "scene-1",
                    "durationMs": 1000,
                    "backgroundAssetId": None,
                    "lightingPreset": "studio",
                    "camera": {"preset": "wide", "position": [0, 0, 5], "target": [0, 0, 0]},
                    "entities": [
                        {
                            "id": "entity-1",
                            "type": "character",
                            "assetId": "asset-1",
                            "transform": {"position": [0, 0, 0], "rotation": [0, 0, 0], "scale": 1},
                            "animationClip": "idle",
                            "expressionTrack": [],
                        }
                    ],
                    "audioTracks": [
                        {
                            "assetId": "asset-audio-1",
                            "startMs": 0,
                            "volume": 1.0,
                            "fadeInMs": 0,
                            "fadeOutMs": 0,
                        }
                    ],
                    "textTracks": [
                        {
                            "id": "subtitle-1",
                            "text": "Hello",
                            "startMs": 0,
                            "endMs": 1000,
                            "position": "bottom",
                            "style": "subtitle",
                        }
                    ],
                    "transitionOut": {"type": "cut", "durationMs": 0},
                }
            ],
            "timeline": {"sceneOrder": ["scene-1"], "transitions": ["fade"]},
        }
        migrated = migrate_manifest(v1_manifest)
        self.assertEqual(migrated["schemaVersion"], 2)
        self.assertEqual(migrated["scenes"][0]["name"], "Scene 1")
        self.assertEqual(migrated["scenes"][0]["audioTracks"][0]["kind"], "ambient")
        self.assertEqual(migrated["scenes"][0]["textTracks"][0]["kind"], "subtitle")
        self.assertEqual(migrated["scenes"][0]["entities"][0]["actions"], [])
        self.assertEqual(migrated["timeline"]["markers"], [])
        self.assertEqual(migrated["timeline"]["tracks"], [])
        self.assertEqual(migrated["timeline"]["transitions"][0]["type"], "fade")
        self.assertEqual(validate_manifest(migrated), [])


if __name__ == "__main__":
    unittest.main()


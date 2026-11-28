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
        self.assertIn("schemaVersion must be 1", errors)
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
        self.assertIs(migrate_manifest(manifest), manifest)

    def test_migrate_unsupported_version_fails(self):
        with self.assertRaises(ManifestValidationError):
            migrate_manifest({"schemaVersion": 99})


if __name__ == "__main__":
    unittest.main()


import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from shanara.projects import ProjectError, ProjectStore

VALID_ASSET = {
    "id": "asset-1",
    "type": "character",
    "uri": "characters/demo.glb",
    "hash": "0" * 64,
    "size": 1024,
}


class ProjectStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = ProjectStore(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_create_and_load_project(self):
        manifest = self.store.create_project("Demo Project")
        self.assertEqual(manifest["title"], "Demo Project")
        self.assertEqual(manifest["assets"], [])
        loaded = self.store.load_project(manifest["projectId"])
        self.assertEqual(loaded["projectId"], manifest["projectId"])
        self.assertEqual(loaded["title"], "Demo Project")

    def test_list_projects(self):
        first = self.store.create_project("First")
        second = self.store.create_project("Second")
        projects = self.store.list_projects()
        self.assertEqual({p["projectId"] for p in projects}, {first["projectId"], second["projectId"]})

    def test_update_project_title_and_settings(self):
        manifest = self.store.create_project("Original")
        updated = self.store.update_project(
            manifest["projectId"],
            title="Updated",
            settings={"resolution": "720p", "fps": 24, "aspectRatio": "9:16"},
        )
        self.assertEqual(updated["title"], "Updated")
        self.assertEqual(updated["settings"]["resolution"], "720p")
        loaded = self.store.load_project(manifest["projectId"])
        self.assertEqual(loaded["title"], "Updated")

    def test_save_project_rejects_invalid_manifest(self):
        manifest = self.store.create_project("Demo")
        manifest["title"] = ""
        with self.assertRaises(Exception):
            self.store.save_project(manifest["projectId"], manifest)
        loaded = self.store.load_project(manifest["projectId"])
        self.assertEqual(loaded["title"], "Demo")

    def test_delete_project(self):
        manifest = self.store.create_project("Demo")
        self.store.delete_project(manifest["projectId"])
        with self.assertRaises(FileNotFoundError):
            self.store.load_project(manifest["projectId"])
        self.assertEqual(self.store.list_projects(), [])

    def test_delete_missing_project_fails(self):
        with self.assertRaises(FileNotFoundError):
            self.store.delete_project("missing-project")

    def test_invalid_project_id_rejected(self):
        with self.assertRaises(ProjectError):
            self.store.create_project("Demo", project_id="../escape")
        with self.assertRaises(ProjectError):
            self.store.load_project("../escape")

    def test_register_list_get_asset(self):
        manifest = self.store.create_project("Demo")
        asset = self.store.register_asset(manifest["projectId"], VALID_ASSET)
        self.assertEqual(asset["id"], "asset-1")
        self.assertEqual(self.store.list_assets(manifest["projectId"]), [VALID_ASSET])
        self.assertEqual(self.store.get_asset(manifest["projectId"], "asset-1"), VALID_ASSET)

    def test_duplicate_asset_rejected(self):
        manifest = self.store.create_project("Demo")
        self.store.register_asset(manifest["projectId"], VALID_ASSET)
        with self.assertRaises(ProjectError):
            self.store.register_asset(manifest["projectId"], VALID_ASSET)

    def test_update_and_remove_asset(self):
        manifest = self.store.create_project("Demo")
        self.store.register_asset(manifest["projectId"], VALID_ASSET)
        updated = self.store.update_asset(
            manifest["projectId"],
            "asset-1",
            {"uri": "characters/updated.glb", "size": 2048},
        )
        self.assertEqual(updated["uri"], "characters/updated.glb")
        self.assertEqual(updated["size"], 2048)
        self.store.remove_asset(manifest["projectId"], "asset-1")
        self.assertEqual(self.store.list_assets(manifest["projectId"]), [])

    def test_remove_missing_asset_fails(self):
        manifest = self.store.create_project("Demo")
        with self.assertRaises(KeyError):
            self.store.remove_asset(manifest["projectId"], "missing")

    def test_register_invalid_asset_rejected(self):
        manifest = self.store.create_project("Demo")
        with self.assertRaises(Exception):
            self.store.register_asset(manifest["projectId"], {"id": "bad"})
        self.assertEqual(self.store.list_assets(manifest["projectId"]), [])

    def test_create_custom_project_id(self):
        manifest = self.store.create_project("Demo", project_id="project-42")
        self.assertEqual(manifest["projectId"], "project-42")
        self.assertTrue((Path(self.temp_dir.name) / "project-42" / "manifest.json").is_file())

    def test_create_duplicate_project_id_fails(self):
        self.store.create_project("Demo", project_id="project-42")
        with self.assertRaises(ProjectError):
            self.store.create_project("Second", project_id="project-42")

    def test_load_project_migrates_v1_manifest(self):
        project_id = "legacy-project"
        project_dir = Path(self.temp_dir.name) / project_id
        project_dir.mkdir()
        v1_manifest = {
            "schemaVersion": 1,
            "projectId": project_id,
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
                    "audioTracks": [],
                    "textTracks": [],
                    "transitionOut": {"type": "cut", "durationMs": 0},
                }
            ],
            "timeline": {"sceneOrder": ["scene-1"], "transitions": []},
        }
        with (project_dir / "manifest.json").open("w", encoding="utf-8") as file:
            json.dump(v1_manifest, file)

        loaded = self.store.load_project(project_id)
        self.assertEqual(loaded["schemaVersion"], 2)
        self.assertEqual(loaded["scenes"][0]["name"], "Scene 1")

        with (project_dir / "manifest.json").open(encoding="utf-8") as file:
            persisted = json.load(file)
        self.assertEqual(persisted["schemaVersion"], 2)


if __name__ == "__main__":
    unittest.main()


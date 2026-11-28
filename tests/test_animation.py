import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from shanara.animation import (
    CANONICAL_RIG_BONES,
    RUBARB_TO_SHANARA_VISEMES,
    VALID_EXPRESSIONS,
    VALID_VISEMES,
    validate_animation_clip,
    validate_canonical_rig,
    validate_character_package,
)
from shanara.animation_clips import AnimationClipLibraryError, AnimationClipStore
from shanara.characters import CharacterLibraryStore


class AnimationFoundationTests(unittest.TestCase):
    def test_canonical_rig_hierarchy_is_valid(self):
        names = {bone["name"] for bone in CANONICAL_RIG_BONES}
        parents = {bone["name"]: bone["parent"] for bone in CANONICAL_RIG_BONES}
        for bone in CANONICAL_RIG_BONES:
            parent = bone["parent"]
            if parent is not None:
                self.assertIn(parent, names)
        self.assertEqual(parents["Head"], "Neck")
        self.assertEqual(parents["Hand_L"], "LowerArm_L")
        self.assertTrue(any(bone["name"] == "Hips" and bone["parent"] == "Root" for bone in CANONICAL_RIG_BONES))

    def test_canonical_rig_validation(self):
        self.assertEqual(validate_canonical_rig("humanoid"), [])
        self.assertTrue(validate_canonical_rig("unknown"))

    def test_rhubarb_mapping_is_subset(self):
        self.assertEqual(RUBARB_TO_SHANARA_VISEMES["A"], "viseme_A")
        self.assertEqual(RUBARB_TO_SHANARA_VISEMES["X"], "viseme_X")
        self.assertTrue(set(RUBARB_TO_SHANARA_VISEMES.values()).issubset(VALID_VISEMES))

    def test_valid_animation_clip(self):
        clip = {
            "id": "clip-walk",
            "name": "Walk",
            "durationMs": 1000,
            "fps": 30,
            "loop": True,
            "rootMotion": False,
            "tracks": [
                {
                    "target": "Hips",
                    "property": "transform",
                    "keyframes": [
                        {"timeMs": 0, "position": [0, 0, 0], "rotation": [0, 0, 0], "scale": 1, "interpolation": "linear"},
                        {"timeMs": 500, "position": [1, 0, 0], "rotation": [0, 0.5, 0], "scale": 1, "interpolation": "cubic"},
                    ],
                },
                {
                    "target": "smile",
                    "property": "blendshape",
                    "keyframes": [
                        {"timeMs": 0, "weights": {"smile": 1.0}, "interpolation": "step"},
                    ],
                },
            ],
            "sourceUri": "animations/walk.glb",
            "license": {
                "source": "local",
                "licenseType": "CC0",
                "attribution": "none",
                "commercialUse": True,
            },
        }
        self.assertEqual(validate_animation_clip(clip), [])

    def test_invalid_animation_clip(self):
        clip = {
            "id": "",
            "name": "",
            "durationMs": 0,
            "fps": 0,
            "tracks": "bad",
        }
        errors = validate_animation_clip(clip)
        self.assertGreater(len(errors), 3)

    def test_character_package_preserves_unknown_fields(self):
        definition = {
            "id": "char-1",
            "name": "Demo",
            "rigType": "humanoid",
            "modelUri": "characters/demo.glb",
            "format": "glb",
            "canonicalRigVersion": "Shanara Humanoid Rig v1",
            "previewUri": "previews/demo.png",
            "polygonCount": 1200,
            "boundingBox": {"min": [-1, 0, -1], "max": [1, 2, 1]},
            "lodUris": ["characters/demo_lod1.glb"],
            "expressions": ["smile", "blink_left"],
            "visemes": ["viseme_A", "viseme_X"],
            "animationClipIds": ["clip-idle"],
            "tags": ["demo"],
            "futureField": {"nested": True},
        }
        self.assertEqual(validate_character_package(definition), [])
        self.assertEqual(definition["futureField"], {"nested": True})

    def test_character_package_invalid_fields(self):
        definition = {
            "id": "bad",
            "name": "",
            "rigType": "unknown",
            "format": "fbx",
            "expressions": ["not-an-expression"],
            "visemes": ["not-a-viseme"],
            "polygonCount": -1,
            "boundingBox": {"min": [0, 0], "max": [1, 1, 1]},
            "lodUris": [""],
        }
        errors = validate_character_package(definition)
        self.assertGreater(len(errors), 5)

    def test_animation_clip_store_crud(self):
        temp_dir = tempfile.TemporaryDirectory()
        store = AnimationClipStore(temp_dir.name)
        clip = {
            "id": "clip-idle",
            "name": "Idle",
            "durationMs": 1000,
            "tracks": [],
        }
        created = store.create_clip(clip)
        self.assertEqual(created["id"], "clip-idle")
        self.assertEqual(store.get_clip("clip-idle")["name"], "Idle")
        updated = store.update_clip("clip-idle", {"name": "Idle Updated"})
        self.assertEqual(updated["name"], "Idle Updated")
        store.delete_clip("clip-idle")
        with self.assertRaises(FileNotFoundError):
            store.get_clip("clip-idle")
        temp_dir.cleanup()

    def test_animation_clip_store_rejects_invalid(self):
        temp_dir = tempfile.TemporaryDirectory()
        store = AnimationClipStore(temp_dir.name)
        with self.assertRaises(AnimationClipLibraryError):
            store.create_clip({"id": "bad", "name": "Bad", "durationMs": 0})
        temp_dir.cleanup()

    def test_character_package_store_integration(self):
        temp_dir = tempfile.TemporaryDirectory()
        library = CharacterLibraryStore(temp_dir.name + "/characters")
        definition = {
            "id": "char-1",
            "name": "Demo",
            "rigType": "humanoid",
            "modelUri": "characters/demo.glb",
            "format": "glb",
            "canonicalRigVersion": "Shanara Humanoid Rig v1",
            "expressions": ["smile"],
            "visemes": ["viseme_A"],
            "animationClipIds": ["clip-idle"],
            "futureField": {"nested": True},
        }
        created = library.create_character(definition)
        self.assertEqual(created["id"], "char-1")
        loaded = library.get_character("char-1")
        self.assertEqual(loaded["futureField"], {"nested": True})
        self.assertEqual(loaded["canonicalRigVersion"], "Shanara Humanoid Rig v1")
        temp_dir.cleanup()


if __name__ == "__main__":
    unittest.main()

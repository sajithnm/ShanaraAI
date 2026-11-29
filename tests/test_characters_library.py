import json
import os
import tempfile
import unittest

from shanara.characters import CharacterLibraryStore, validate_character_definition


class CharacterLibraryTests(unittest.TestCase):
    def test_create_and_get_character(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            store = CharacterLibraryStore(temp_dir)
            definition = {
                "id": "mimi",
                "name": "Mimi",
                "modelUri": "mimi.glb",
                "rigType": "humanoid",
                "skinColor": "#fde68a",
            }
            store.create_character(definition)
            loaded = store.get_character("mimi")
            self.assertEqual(loaded["name"], "Mimi")

    def test_duplicate_character_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            store = CharacterLibraryStore(temp_dir)
            definition = {
                "id": "mimi",
                "name": "Mimi",
                "modelUri": "mimi.glb",
                "rigType": "humanoid",
            }
            store.create_character(definition)
            with self.assertRaises(Exception):
                store.create_character(definition)

    def test_invalid_character(self):
        errors = validate_character_definition({"id": "x", "name": "X"})
        self.assertTrue(errors)


if __name__ == "__main__":
    unittest.main()

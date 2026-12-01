"""Reusable character definitions for Shanara AI Studio."""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

from .animation import validate_character_package

_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")


class CharacterLibraryError(ValueError):
    """Raised for invalid character-library operations."""


def _safe_character_id(character_id: str) -> str:
    if not isinstance(character_id, str) or not _SAFE_ID_RE.fullmatch(character_id):
        raise CharacterLibraryError("invalid character id")
    return character_id


def _atomic_write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2, ensure_ascii=False)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary_path, path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def validate_character_definition(
    definition: Any,
    available_asset_ids: set[str] | None = None,
    available_clip_ids: set[str] | None = None,
) -> list[str]:
    """Return validation errors for a character definition."""
    errors: list[str] = []
    if not isinstance(definition, dict):
        return ["character definition must be a JSON object"]

    character_id = definition.get("id")
    if not isinstance(character_id, str) or not character_id.strip() or not _SAFE_ID_RE.fullmatch(character_id):
        errors.append("id must be a safe non-empty string")

    name = definition.get("name")
    if not isinstance(name, str) or not name.strip():
        errors.append("name must be a non-empty string")

    model_uri = definition.get("modelUri")
    model_asset_id = definition.get("modelAssetId")
    if model_uri is None and model_asset_id is None:
        errors.append("character definition must include modelUri or modelAssetId")
    if model_uri is not None and (not isinstance(model_uri, str) or not model_uri.strip()):
        errors.append("modelUri must be a non-empty string")
    if model_asset_id is not None and (not isinstance(model_asset_id, str) or not model_asset_id.strip()):
        errors.append("modelAssetId must be a non-empty string")

    rig_type = definition.get("rigType")
    if not isinstance(rig_type, str) or not rig_type.strip():
        errors.append("rigType must be a non-empty string")

    for field in ("expressions", "visemes"):
        value = definition.get(field)
        if value is not None and not isinstance(value, (list, dict)):
            errors.append(f"{field} must be an array or object")
        if isinstance(value, list):
            for item in value:
                if not isinstance(item, (str, dict)):
                    errors.append(f"{field} items must be strings or objects")

    animation_clip_ids = definition.get("animationClipIds")
    if animation_clip_ids is not None:
        if not isinstance(animation_clip_ids, list) or not all(
            isinstance(item, str) and item.strip() for item in animation_clip_ids
        ):
            errors.append("animationClipIds must be an array of non-empty strings")
        elif available_clip_ids is not None:
            available = set(available_clip_ids)
            for clip_id in animation_clip_ids:
                if clip_id not in available:
                    errors.append(f"animationClipIds references missing clip: {clip_id}")

    default_voice_asset_id = definition.get("defaultVoiceAssetId")
    if default_voice_asset_id is not None:
        if not isinstance(default_voice_asset_id, str) or not default_voice_asset_id.strip():
            errors.append("defaultVoiceAssetId must be a non-empty string")
        elif available_asset_ids is not None:
            asset = available_asset_ids.get(default_voice_asset_id)
            if asset is None:
                errors.append(f"defaultVoiceAssetId references missing asset: {default_voice_asset_id}")
            elif asset.get("type") not in {"voice", "audio", "music", "sfx"}:
                errors.append(f"defaultVoiceAssetId references asset with incorrect type: {default_voice_asset_id}")

    if model_asset_id is not None and available_asset_ids is not None:
        asset = available_asset_ids.get(model_asset_id)
        if asset is None:
            errors.append(f"modelAssetId references missing asset: {model_asset_id}")
        elif asset.get("type") not in {"character", "prop"}:
            errors.append(f"modelAssetId references asset with incorrect type: {model_asset_id}")

    tags = definition.get("tags")
    if tags is not None:
        if not isinstance(tags, list) or not all(isinstance(item, str) for item in tags):
            errors.append("tags must be an array of strings")

    license_info = definition.get("license")
    if license_info is not None:
        if not isinstance(license_info, dict):
            errors.append("license must be an object")
        else:
            if not isinstance(license_info.get("source"), str):
                errors.append("license.source must be a string")
            if not isinstance(license_info.get("licenseType"), str):
                errors.append("license.licenseType must be a string")
            if not isinstance(license_info.get("attribution"), str):
                errors.append("license.attribution must be a string")
            if not isinstance(license_info.get("commercialUse"), bool):
                errors.append("license.commercialUse must be a boolean")

    version = definition.get("version")
    if version is not None and not isinstance(version, (str, int)):
        errors.append("version must be a string or integer")

    return errors


class CharacterLibraryStore:
    """Filesystem-backed reusable character definitions."""

    def __init__(self, root: str | Path = "character_library"):
        self.root = Path(root)

    def _character_path(self, character_id: str) -> Path:
        return self.root / f"{_safe_character_id(character_id)}.json"

    def list_character_ids(self) -> list[str]:
        if not self.root.exists():
            return []
        ids: list[str] = []
        for path in sorted(self.root.glob("*.json")):
            try:
                with path.open("r", encoding="utf-8") as file:
                    definition = json.load(file)
                if isinstance(definition, dict) and isinstance(definition.get("id"), str):
                    ids.append(definition["id"])
            except (OSError, json.JSONDecodeError):
                continue
        return ids

    def list_characters(self) -> list[dict[str, Any]]:
        characters: list[dict[str, Any]] = []
        for character_id in self.list_character_ids():
            try:
                characters.append(self.get_character(character_id))
            except (OSError, KeyError, ValueError):
                continue
        return characters

    def get_character(self, character_id: str) -> dict[str, Any]:
        path = self._character_path(character_id)
        if not path.is_file():
            raise FileNotFoundError(f"character not found: {character_id}")
        with path.open("r", encoding="utf-8") as file:
            definition = json.load(file)
        if not isinstance(definition, dict) or definition.get("id") != _safe_character_id(character_id):
            raise ValueError(f"character file does not match id: {character_id}")
        return definition

    def create_character(self, definition: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(definition, dict):
            raise CharacterLibraryError("character definition must be a JSON object")
        character_id = definition.get("id")
        _safe_character_id(character_id)
        errors = validate_character_package(definition)
        if errors:
            raise CharacterLibraryError("; ".join(errors))
        path = self._character_path(character_id)
        if path.exists():
            raise CharacterLibraryError(f"character already exists: {character_id}")
        _atomic_write_json(path, definition)
        return dict(definition)

    def update_character(
        self,
        character_id: str,
        updates: dict[str, Any],
        available_asset_ids: set[str] | None = None,
        available_clip_ids: set[str] | None = None,
    ) -> dict[str, Any]:
        character_id = _safe_character_id(character_id)
        if not isinstance(updates, dict):
            raise CharacterLibraryError("updates must be a JSON object")
        if "id" in updates and updates["id"] != character_id:
            raise CharacterLibraryError("character id cannot be changed")
        existing = self.get_character(character_id)
        updated = dict(existing)
        updated.update(updates)
        updated["id"] = character_id
        errors = validate_character_package(updated)
        if errors:
            raise CharacterLibraryError("; ".join(errors))
        _atomic_write_json(self._character_path(character_id), updated)
        return updated

    def search_characters(self, query: str = "") -> list[dict[str, Any]]:
        """Return characters whose name or tags match query (case-insensitive)."""
        needle = str(query or "").strip().lower()
        characters = self.list_characters()
        if not needle:
            return characters
        result = []
        for character in characters:
            haystack = " ".join(
                [
                    str(character.get("name", "")),
                    " ".join(str(tag) for tag in character.get("tags", []) or []),
                    str(character.get("type", "")),
                ]
            ).lower()
            if needle in haystack:
                result.append(character)
        return result

    def find_character_by_name(self, name: str) -> dict[str, Any] | None:
        needle = str(name or "").strip().lower()
        for character in self.list_characters():
            if str(character.get("name", "")).strip().lower() == needle:
                return character
        return None

    def delete_character(
        self, character_id: str, referenced_by: list[str] | None = None
    ) -> dict[str, Any]:
        character_id = _safe_character_id(character_id)
        references = list(referenced_by or [])
        if references:
            return {"deleted": False, "references": references}
        path = self._character_path(character_id)
        if not path.is_file():
            raise FileNotFoundError(f"character not found: {character_id}")
        path.unlink()
        return {"deleted": True, "references": []}

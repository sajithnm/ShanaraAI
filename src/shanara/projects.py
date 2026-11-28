"""Local project storage and basic asset management for Shanara AI Studio."""

from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
import uuid
from pathlib import Path
from typing import Any

from .characters import CharacterLibraryStore
from .manifest import (
    MANIFEST_SCHEMA_VERSION,
    get_referenced_animation_clip_ids,
    get_referenced_asset_ids,
    get_referenced_character_ids,
    migrate_manifest,
    validate_animation_clip_references,
    validate_asset_references,
    validate_character_references,
    validate_manifest_or_raise,
)

_PROJECT_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
_DEFAULT_SETTINGS = {
    "resolution": "1080p",
    "fps": 30,
    "aspectRatio": "16:9",
}


class ProjectError(ValueError):
    """Raised for invalid project operations."""


def _safe_project_id(project_id: str) -> str:
    if not isinstance(project_id, str) or not _PROJECT_ID_RE.fullmatch(project_id):
        raise ProjectError("invalid project id")
    return project_id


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


class ProjectStore:
    """Filesystem-backed local project store."""

    def __init__(self, root: str | Path = "projects", character_library: CharacterLibraryStore | None = None):
        self.root = Path(root)
        self.character_library = character_library

    def _project_dir(self, project_id: str) -> Path:
        return self.root / _safe_project_id(project_id)

    def _manifest_path(self, project_id: str) -> Path:
        return self._project_dir(project_id) / "manifest.json"

    def list_projects(self) -> list[dict[str, str]]:
        if not self.root.exists():
            return []
        projects: list[dict[str, str]] = []
        for directory in sorted(self.root.iterdir()):
            if not directory.is_dir():
                continue
            manifest_path = directory / "manifest.json"
            if not manifest_path.is_file():
                continue
            try:
                with manifest_path.open("r", encoding="utf-8") as file:
                    manifest = json.load(file)
                validate_manifest_or_raise(manifest)
            except (OSError, ValueError, KeyError, TypeError):
                continue
            projects.append(
                {
                    "projectId": manifest["projectId"],
                    "title": manifest["title"],
                }
            )
        return projects

    def create_project(
        self,
        title: str,
        settings: dict[str, Any] | None = None,
        project_id: str | None = None,
    ) -> dict[str, Any]:
        if not isinstance(title, str) or not title.strip():
            raise ProjectError("title must be a non-empty string")
        pid = project_id if project_id is not None else uuid.uuid4().hex
        pid = _safe_project_id(pid)
        project_dir = self._project_dir(pid)
        if project_dir.exists():
            raise ProjectError(f"project already exists: {pid}")

        manifest = {
            "schemaVersion": 2,
            "projectId": pid,
            "title": title.strip(),
            "settings": dict(settings or _DEFAULT_SETTINGS),
            "assets": [],
            "scenes": [],
            "timeline": {
                "sceneOrder": [],
                "transitions": [],
                "markers": [],
                "tracks": [],
            },
        }
        validate_manifest_or_raise(manifest)

        project_dir.mkdir(parents=True, exist_ok=False)
        try:
            _atomic_write_json(project_dir / "manifest.json", manifest)
        except Exception:
            shutil.rmtree(project_dir, ignore_errors=True)
            raise
        return manifest

    def load_project(self, project_id: str) -> dict[str, Any]:
        pid = _safe_project_id(project_id)
        manifest_path = self._manifest_path(pid)
        if not manifest_path.is_file():
            raise FileNotFoundError(f"project not found: {pid}")
        with manifest_path.open("r", encoding="utf-8") as file:
            original = json.load(file)
        original_version = original.get("schemaVersion") if isinstance(original, dict) else None
        manifest = migrate_manifest(original)
        validate_manifest_or_raise(manifest)
        if manifest.get("projectId") != pid:
            raise ProjectError("manifest projectId does not match project directory")
        if original_version != MANIFEST_SCHEMA_VERSION:
            _atomic_write_json(manifest_path, manifest)
        return manifest

    def save_project(self, project_id: str, manifest: dict[str, Any]) -> dict[str, Any]:
        pid = _safe_project_id(project_id)
        if not isinstance(manifest, dict):
            raise ProjectError("manifest must be a JSON object")
        if manifest.get("projectId") != pid:
            raise ProjectError("manifest projectId does not match project directory")
        validate_manifest_or_raise(manifest)
        _atomic_write_json(self._manifest_path(pid), manifest)
        return manifest

    def update_project(
        self,
        project_id: str,
        *,
        title: str | None = None,
        settings: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        manifest = self.load_project(project_id)
        if title is not None:
            if not isinstance(title, str) or not title.strip():
                raise ProjectError("title must be a non-empty string")
            manifest["title"] = title.strip()
        if settings is not None:
            manifest["settings"] = dict(settings)
        return self.save_project(project_id, manifest)

    def delete_project(self, project_id: str) -> None:
        pid = _safe_project_id(project_id)
        project_dir = self._project_dir(pid)
        if not project_dir.exists():
            raise FileNotFoundError(f"project not found: {pid}")
        if not project_dir.is_dir():
            raise ProjectError(f"project path is not a directory: {pid}")
        shutil.rmtree(project_dir)

    def list_assets(self, project_id: str) -> list[dict[str, Any]]:
        manifest = self.load_project(project_id)
        return list(manifest.get("assets", []))

    def get_asset(self, project_id: str, asset_id: str) -> dict[str, Any]:
        for asset in self.list_assets(project_id):
            if asset.get("id") == asset_id:
                return asset
        raise KeyError(f"asset not found: {asset_id}")

    def register_asset(self, project_id: str, asset: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(asset, dict):
            raise ProjectError("asset must be a JSON object")
        asset_id = asset.get("id")
        if not isinstance(asset_id, str) or not asset_id.strip():
            raise ProjectError("asset.id must be a non-empty string")

        manifest = self.load_project(project_id)
        assets = manifest.setdefault("assets", [])
        if any(existing.get("id") == asset_id for existing in assets):
            raise ProjectError(f"asset already exists: {asset_id}")
        assets.append(asset)
        self.save_project(project_id, manifest)
        return asset

    def update_asset(
        self,
        project_id: str,
        asset_id: str,
        updates: dict[str, Any],
    ) -> dict[str, Any]:
        if not isinstance(updates, dict):
            raise ProjectError("updates must be a JSON object")
        manifest = self.load_project(project_id)
        assets = manifest.get("assets", [])
        for index, asset in enumerate(assets):
            if asset.get("id") == asset_id:
                updated = dict(asset)
                updated.update(updates)
                updated["id"] = asset_id
                assets[index] = updated
                self.save_project(project_id, manifest)
                return updated
        raise KeyError(f"asset not found: {asset_id}")

    def remove_asset(self, project_id: str, asset_id: str) -> None:
        manifest = self.load_project(project_id)
        assets = manifest.get("assets", [])
        new_assets = [asset for asset in assets if asset.get("id") != asset_id]
        if len(new_assets) == len(assets):
            raise KeyError(f"asset not found: {asset_id}")
        manifest["assets"] = new_assets
        self.save_project(project_id, manifest)

    def validate_asset_references(self, project_id: str) -> list[str]:
        manifest = self.load_project(project_id)
        available_assets = {
            asset["id"]: asset
            for asset in manifest.get("assets", [])
            if isinstance(asset, dict) and isinstance(asset.get("id"), str)
        }
        return validate_asset_references(manifest, available_assets)

    def validate_character_references(
        self, project_id: str, character_library: CharacterLibraryStore | None = None
    ) -> list[str]:
        manifest = self.load_project(project_id)
        library = character_library if character_library is not None else self.character_library
        available_ids = set(library.list_character_ids()) if library is not None else set()
        return validate_character_references(manifest, available_ids)

    def validate_animation_clip_references(
        self,
        project_id: str,
        available_clip_ids: set[str] | None = None,
    ) -> list[str]:
        manifest = self.load_project(project_id)
        if available_clip_ids is None:
            available_clip_ids = {
                asset["id"]
                for asset in manifest.get("assets", [])
                if isinstance(asset, dict)
                and asset.get("type") == "animation"
                and isinstance(asset.get("id"), str)
            }
            if not available_clip_ids:
                return []
        return validate_animation_clip_references(manifest, available_clip_ids)

    def find_missing_references(
        self,
        project_id: str,
        character_library: CharacterLibraryStore | None = None,
        available_clip_ids: set[str] | None = None,
    ) -> list[str]:
        errors = self.validate_asset_references(project_id)
        errors.extend(self.validate_character_references(project_id, character_library))
        errors.extend(self.validate_animation_clip_references(project_id, available_clip_ids))
        return errors

    def find_character_references(self, character_id: str) -> list[str]:
        from .characters import _safe_character_id

        _safe_character_id(character_id)
        references: list[str] = []
        if not self.root.exists():
            return references
        for directory in sorted(self.root.iterdir()):
            if not directory.is_dir():
                continue
            manifest_path = directory / "manifest.json"
            if not manifest_path.is_file():
                continue
            try:
                with manifest_path.open("r", encoding="utf-8") as file:
                    manifest = json.load(file)
                if not isinstance(manifest, dict):
                    continue
                if character_id in get_referenced_character_ids(manifest):
                    references.append(directory.name)
            except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
                continue
        return references

    def delete_character_safely(
        self,
        character_id: str,
        library: CharacterLibraryStore | None = None,
    ) -> dict[str, Any]:
        library = library if library is not None else self.character_library
        references = self.find_character_references(character_id)
        if references:
            return {"deleted": False, "references": references}
        if library is None:
            from .characters import CharacterLibraryError

            raise CharacterLibraryError("character library is not configured")
        return library.delete_character(character_id, referenced_by=references)


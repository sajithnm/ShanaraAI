"""Reusable animation clip definitions for Shanara AI Studio."""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

from .animation import validate_animation_clip

_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")


class AnimationClipLibraryError(ValueError):
    """Raised for invalid animation-clip operations."""


def _safe_clip_id(clip_id: str) -> str:
    if not isinstance(clip_id, str) or not _SAFE_ID_RE.fullmatch(clip_id):
        raise AnimationClipLibraryError("invalid animation clip id")
    return clip_id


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


class AnimationClipStore:
    """Filesystem-backed reusable animation clips."""

    def __init__(self, root: str | Path = "animation_clips"):
        self.root = Path(root)

    def _clip_path(self, clip_id: str) -> Path:
        return self.root / f"{_safe_clip_id(clip_id)}.json"

    def list_clip_ids(self) -> list[str]:
        if not self.root.exists():
            return []
        ids: list[str] = []
        for path in sorted(self.root.glob("*.json")):
            try:
                with path.open("r", encoding="utf-8") as file:
                    clip = json.load(file)
                if isinstance(clip, dict) and isinstance(clip.get("id"), str):
                    ids.append(clip["id"])
            except (OSError, json.JSONDecodeError):
                continue
        return ids

    def list_clips(self) -> list[dict[str, Any]]:
        clips: list[dict[str, Any]] = []
        for clip_id in self.list_clip_ids():
            try:
                clips.append(self.get_clip(clip_id))
            except (OSError, ValueError, KeyError):
                continue
        return clips

    def get_clip(self, clip_id: str) -> dict[str, Any]:
        path = self._clip_path(clip_id)
        if not path.is_file():
            raise FileNotFoundError(f"animation clip not found: {clip_id}")
        with path.open("r", encoding="utf-8") as file:
            clip = json.load(file)
        if not isinstance(clip, dict) or clip.get("id") != _safe_clip_id(clip_id):
            raise ValueError(f"animation clip file does not match id: {clip_id}")
        return clip

    def create_clip(self, clip: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(clip, dict):
            raise AnimationClipLibraryError("animation clip must be a JSON object")
        clip_id = clip.get("id")
        _safe_clip_id(clip_id)
        errors = validate_animation_clip(clip)
        if errors:
            raise AnimationClipLibraryError("; ".join(errors))
        path = self._clip_path(clip_id)
        if path.exists():
            raise AnimationClipLibraryError(f"animation clip already exists: {clip_id}")
        _atomic_write_json(path, clip)
        return dict(clip)

    def update_clip(self, clip_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        clip_id = _safe_clip_id(clip_id)
        if not isinstance(updates, dict):
            raise AnimationClipLibraryError("updates must be a JSON object")
        if "id" in updates and updates["id"] != clip_id:
            raise AnimationClipLibraryError("animation clip id cannot be changed")
        existing = self.get_clip(clip_id)
        updated = dict(existing)
        updated.update(updates)
        updated["id"] = clip_id
        errors = validate_animation_clip(updated)
        if errors:
            raise AnimationClipLibraryError("; ".join(errors))
        _atomic_write_json(self._clip_path(clip_id), updated)
        return updated

    def delete_clip(self, clip_id: str) -> None:
        clip_id = _safe_clip_id(clip_id)
        path = self._clip_path(clip_id)
        if not path.is_file():
            raise FileNotFoundError(f"animation clip not found: {clip_id}")
        path.unlink()

"""Shanara AI Studio foundation package."""

from .characters import (
    CharacterLibraryError,
    CharacterLibraryStore,
    validate_character_definition,
)
from .manifest import (
    MANIFEST_SCHEMA_VERSION,
    ManifestValidationError,
    get_referenced_animation_clip_ids,
    get_referenced_asset_ids,
    get_referenced_character_ids,
    validate_animation_clip_references,
    validate_asset_references,
    validate_character_references,
    validate_manifest,
)
from .projects import ProjectError, ProjectStore

__all__ = [
    "CharacterLibraryError",
    "CharacterLibraryStore",
    "MANIFEST_SCHEMA_VERSION",
    "ManifestValidationError",
    "ProjectError",
    "ProjectStore",
    "get_referenced_animation_clip_ids",
    "get_referenced_asset_ids",
    "get_referenced_character_ids",
    "validate_animation_clip_references",
    "validate_asset_references",
    "validate_character_definition",
    "validate_character_references",
    "validate_manifest",
]
__version__ = "0.1.0"


"""Shanara AI Studio foundation package."""

from .animation import (
    CANONICAL_RIG_VERSION,
    RUBARB_TO_SHANARA_VISEMES,
    VALID_EXPRESSIONS,
    VALID_VISEMES,
    validate_animation_clip,
    validate_canonical_rig,
    validate_character_package,
)
from .animation_clips import AnimationClipLibraryError, AnimationClipStore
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
    "AnimationClipLibraryError",
    "AnimationClipStore",
    "CANONICAL_RIG_VERSION",
    "CharacterLibraryError",
    "CharacterLibraryStore",
    "MANIFEST_SCHEMA_VERSION",
    "ManifestValidationError",
    "ProjectError",
    "ProjectStore",
    "RUBARB_TO_SHANARA_VISEMES",
    "VALID_EXPRESSIONS",
    "VALID_VISEMES",
    "get_referenced_animation_clip_ids",
    "get_referenced_asset_ids",
    "get_referenced_character_ids",
    "validate_animation_clip",
    "validate_animation_clip_references",
    "validate_asset_references",
    "validate_canonical_rig",
    "validate_character_definition",
    "validate_character_package",
    "validate_character_references",
    "validate_manifest",
]
__version__ = "0.1.0"


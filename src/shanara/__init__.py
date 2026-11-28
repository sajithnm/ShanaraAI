"""Shanara AI Studio foundation package."""

from .manifest import MANIFEST_SCHEMA_VERSION, ManifestValidationError, validate_manifest
from .projects import ProjectError, ProjectStore

__all__ = [
    "MANIFEST_SCHEMA_VERSION",
    "ManifestValidationError",
    "ProjectError",
    "ProjectStore",
    "validate_manifest",
]
__version__ = "0.1.0"


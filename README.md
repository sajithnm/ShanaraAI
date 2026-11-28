# Shanara AI Studio

Android-first AI video creation studio. Current status: Milestone 4 asset management and character library foundation.

## Milestone 4 scope
- Reusable asset references with missing/incorrect-type detection.
- Filesystem-backed character library with reusable definitions.
- Character reference validation and safe deletion checks.
- Extensible character metadata for future 3D animation.
- Automated tests for assets, references, and character libraries.

No AI generation, rendering, or video export are implemented yet.

## Development
```sh
PYTHONPATH=src python -m unittest discover -s tests
```

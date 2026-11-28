# Shanara AI Studio

Android-first AI video creation studio. Current status: Milestone 5 3D character and animation foundation.

## Milestone 5 scope
- Canonical humanoid rig specification and validation.
- Character package metadata with proxy/LOD and future-extension support.
- Reusable animation clip definitions using the existing keyframe structure.
- Documented Rhubarb-to-Shanara viseme mapping.
- Automated tests for rig, clips, packages, and compatibility.

No AI generation, rendering, or video export are implemented yet.

## Development
```sh
PYTHONPATH=src python -m unittest discover -s tests
```

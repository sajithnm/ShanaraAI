# Shanara AI Studio

Android-first AI video creation studio. Current status: Milestone 2 local project and asset management.

## Milestone 2 scope
- Filesystem-backed local project creation, loading, updating, and deletion.
- Validated manifest persistence with atomic writes.
- Basic asset registration, update, lookup, and removal.
- Automated tests for project and asset workflows.

No AI generation, rendering, or video export are implemented yet.

## Development
```sh
PYTHONPATH=src python -m unittest discover -s tests
```

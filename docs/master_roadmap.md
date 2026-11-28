# Master Development Roadmap — Shanara AI Studio

Version: 1.1 (zero-budget revised)  
Status: Planning only. No Milestone 6 implementation has started.

## 0. Budget and operating rules
- Budget: strictly **LKR 0/month**.
- No paid subscriptions, paid APIs, paid hosting, paid GPU, or paid storage.
- No automatic upgrade or fallback to paid services.
- Free Mode must work without payment using free/open-source resources.
- Optional Upgrade Mode may contain disabled-by-default adapters for paid providers, but these must never be required.
- Free cloud providers are optional, replaceable, and quota-aware.
- Do not assume any free quota is permanent or guaranteed.
- Hard limits, quota checks, and user-visible warnings are required.
- Never lose user projects or silently charge for processing.
- Android-phone-only development workflow; no PC, Docker, Blender installation, heavy AI inference, or rendering on Android.

## 1. Product and architecture target
- Android-first Flutter app; Windows support later from the same codebase.
- Local-first project editing with versioned manifests.
- Reusable character, background, animation, voice, music, SFX, and subtitle assets.
- Remote, asynchronous processing for AI, 3D rendering, and MP4 export.
- Free/open-source stack: Flutter, FastAPI, PostgreSQL, Redis, Celery, S3-compatible storage, Blender, FFmpeg, Piper, Rhubarb.
- No on-device AI inference, 3D rendering, or video encoding.

## 2. Free Mode and Optional Upgrade Mode
### Free Mode
- Uses only free/open-source tools and genuinely free quotas.
- Must remain usable if every optional cloud provider is disabled.
- Uses deterministic parsers/templates and curated assets when free AI/render capacity is unavailable.
- Uses free CPU compute only, with queueing and retry.

### Optional Upgrade Mode
- Disabled by default.
- Contains adapters for future paid providers.
- Must be explicitly enabled by the user.
- Must never be required for core functionality.
- Must not create charges automatically.

## 3. Free provider policy
- Free providers are optional and replaceable.
- Every provider adapter must expose quota status and failure states.
- The app must degrade gracefully when a provider is unavailable.
- No provider may be treated as permanent.
- User data must remain safe when a provider fails or disappears.

## 4. Real limitations at LKR 0/month
- Unlimited cloud AI generation cannot be guaranteed.
- Reliable, high-throughput 1080p remote rendering cannot be guaranteed.
- Free compute may sleep, throttle, or expire.
- Free storage and egress are capped.
- Free databases and caches have connection and storage limits.
- Quality is preserved through architecture, caching, proxy previews, and optimization, but throughput and latency are limited by free infrastructure.

## 5. Android-phone-only development workflow
- Development happens in Termux plus free cloud IDEs or CI.
- Git, Bun, Python, tests, and documentation run on Android.
- Flutter development and APK builds must be verified through free cloud build environments or CI, not a PC.
- No local Docker, Blender, heavy AI inference, or rendering on Android.
- All heavy work remains remote and asynchronous.

## 6. Completed milestones (unchanged)
- Milestone 0: Environment stabilization.
- Milestone 1: Manifest schema and validation.
- Milestone 2: Local project and asset management.
- Milestone 3: Editable video structure and manifest v2.
- Milestone 3 gap fix: Movement keyframes and optional subtitle assets.
- Milestone 4: Asset references and character library foundation.
- Milestone 5: 3D character and animation foundation.

Existing projects, character definitions, manifests, tests, and `exports/test.mp4` remain preserved.

## 7. Master roadmap

### Milestone 6 — Flutter Android App Foundation and Offline Project Editor
Dependencies: M1–M5

Deliverables:
- Flutter app shell, routing, themes, state management, error handling.
- Offline project list, create, open, save, update, delete.
- Local Drift/SQLite database and manifest persistence.
- Asset registration/import UI using Android file picker.
- Sync queue and conflict preservation.
- Proxy preview placeholders.

Completion criteria:
- App runs on Android.
- Projects survive app restart.
- Offline edits are preserved.
- Invalid manifests are rejected with user-facing errors.
- No heavy processing on device.

Risks:
- Flutter/plugin compatibility on Android.
- Local storage migration complexity.

Tests:
- Widget tests for project flows.
- Integration tests for offline save/reopen.
- Manifest validation tests.

### Milestone 7 — Character Library and 3D Preview Integration
Dependencies: M4, M5, M6

Deliverables:
- Character library browser.
- Character definition import/export.
- Low-poly proxy preview.
- Expression/viseme preview metadata.
- Asset license display.

Completion criteria:
- Reusable characters can be browsed and assigned.
- Proxy preview loads without OOM on low-memory devices.
- Missing/invalid character references are detected.

Risks:
- Mobile 3D preview performance.
- Proxy asset size.

Tests:
- Library CRUD UI tests.
- Preview memory/performance tests.
- Reference validation tests.

### Milestone 8 — Manual Timeline and Scene Editor
Dependencies: M3, M6

Deliverables:
- Multi-scene editor.
- Scene duration, background, camera, transitions.
- Entity transform, animation clip, action timing, movement keyframes.
- Audio/music/SFX/subtitle track editing.
- Manual ordering and transition editing.
- Undo/redo for manifest edits.

Completion criteria:
- Users can manually construct and edit a complete timeline.
- All edits persist offline.
- Manifest validation prevents invalid timelines.

Risks:
- Editor complexity.
- Large manifest editing performance.

Tests:
- Timeline operation tests.
- Undo/redo tests.
- Persistence and validation tests.

### Milestone 9 — Rhubarb Lip-Sync Proof of Concept and Viseme Runtime
Dependencies: M5

Deliverables:
- Isolated PoC using a minimal 3D head with viseme morph targets.
- Rhubarb timing parser.
- Viseme keyframe generator.
- Documented mapping results and fallback decision.
- Viseme runtime metadata in manifests.

Completion criteria:
- PoC demonstrates coherent 3D mouth motion or documents fallback.
- Timing is within approximately one frame at 30 fps.
- No production dependency is added unless PoC passes.

Risks:
- Rhubarb-to-3D compatibility may fail.
- CPU render timing.

Tests:
- Parser unit tests.
- Timing accuracy tests.
- Fallback path tests.

### Milestone 10 — Story Understanding and Automatic Scene Generation
Dependencies: M8, M9

Deliverables:
- Deterministic story parser for characters, actions, scenes, and dialogue.
- Optional small open-source LLM adapter on free CPU only.
- Automatic scene generation from story input.
- Consistent character/background/camera/action selection.
- Generated manifest with editable output.

Completion criteria:
- A text story produces a valid multi-scene manifest.
- Output is fully editable.
- Generation works without paid AI.
- Fallback parser works when LLM is unavailable.

Risks:
- Free LLM quality and latency.
- Story ambiguity.

Tests:
- Parser tests.
- Generated manifest validation tests.
- Golden-file regression tests.

### Milestone 11 — Audio Pipeline
Dependencies: M8

Deliverables:
- Piper TTS integration on remote worker.
- Voice selection and caching.
- Music/SFX track mixing.
- Subtitle generation and timing.
- Audio asset registration and license metadata.

Completion criteria:
- Dialogue becomes synchronized audio.
- Subtitles match dialogue timing.
- Music/SFX mix into final audio.
- Missing audio references are detected.

Risks:
- TTS quality variation.
- Audio sync drift.

Tests:
- TTS output tests.
- Subtitle timing tests.
- Audio mix tests.

### Milestone 12 — Consistency Engine
Dependencies: M7, M8, M10, M11

Deliverables:
- Character identity consistency across scenes.
- Background/camera/action consistency rules.
- Reusable scene templates.
- Asset and license validation.
- Automatic repair suggestions for missing references.

Completion criteria:
- Same character remains consistent across scenes.
- Missing/invalid references are reported before render.
- Templates produce valid manifests.

Risks:
- Over-constraining generated scenes.
- Reference graph complexity.

Tests:
- Consistency rule tests.
- Template validation tests.
- Reference repair tests.

### Milestone 13 — Remote Render Worker and Job System
Dependencies: M3, M4

Deliverables:
- FastAPI job API.
- Celery workers and Redis queue.
- Blender headless render scripts.
- FFmpeg encoding.
- Presigned upload/download URLs.
- Job progress, cancellation, retry, recovery.
- Idempotency and duplicate prevention.

Completion criteria:
- Render job can be submitted, monitored, cancelled, and retried.
- Worker failures do not corrupt outputs.
- No partial exports are exposed.

Risks:
- Free compute availability.
- Queue operational complexity.

Tests:
- Job lifecycle tests.
- Cancellation/retry tests.
- Worker recovery tests.

### Milestone 14 — 720p Render and Export Reliability
Dependencies: M13, M8

Deliverables:
- End-to-end 720p MP4 export.
- Audio muxing.
- Subtitle burn-in or sidecar export.
- Progress reporting to client.
- Secure expiring download links.

Completion criteria:
- A complete project exports a playable 720p MP4.
- Audio and subtitles are synchronized.
- Failed jobs can be retried safely.

Risks:
- Free worker throughput.
- Network interruptions.

Tests:
- End-to-end 720p tests.
- Playback validation.
- Retry/idempotency tests.

### Milestone 15 — 1080p Verification and Performance Optimization
Dependencies: M14

Deliverables:
- 1080p render preset.
- Scene optimization guidelines.
- Proxy/LOD usage in preview and render.
- Memory and render-time benchmarks.
- Verified 1080p MP4 output.

Completion criteria:
- Actual 1920×1080 MP4 is generated and validated.
- Render settings are documented.
- Low-end Android preview remains within memory budget.

Risks:
- CPU render time.
- Free quota exhaustion.

Tests:
- Resolution metadata tests.
- Performance benchmark tests.
- Memory profiling.

### Milestone 16 — Security, Authentication, Backups, and Monitoring
Dependencies: M6 and later

Deliverables:
- JWT access tokens and rotating refresh tokens.
- Ownership checks.
- Input validation and rate limiting.
- Private storage and expiring URLs.
- Backup scripts for PostgreSQL and manifests.
- Job monitoring and health checks.

Completion criteria:
- Unauthorized access is blocked.
- Backups can be restored.
- Monitoring detects failed jobs.
- Rate limits protect free infrastructure.

Risks:
- Auth complexity.
- Backup restore not tested.

Tests:
- Auth tests.
- Authorization tests.
- Backup/restore tests.

### Milestone 17 — Quality Assurance, Device Testing, and Release
Dependencies: M15, M16

Deliverables:
- Unit, integration, and end-to-end test suites.
- Android device matrix testing.
- Performance budgets.
- Release build and signing process.
- Documentation and user guide.

Completion criteria:
- All critical tests pass.
- App installs and runs on target Android devices.
- 1080p export works in a clean environment.
- Release artifacts are reproducible.

Risks:
- Device fragmentation.
- Free CI minute limits.

Tests:
- Full regression suite.
- Device smoke tests.
- Release verification.

### Milestone 18 — Future Scalability Without Paid Infrastructure Now
Dependencies: M17

Deliverables:
- Documented upgrade paths to paid GPU, managed databases, and CDN.
- Optional self-hosted scaling guide.
- Cost monitoring and quota alerts.
- Plugin/module extension points.

Completion criteria:
- Roadmap clearly separates free MVP from future paid scale.
- No paid dependency is required for current functionality.

Risks:
- Free-tier service changes.
- Account verification requirements.

## 8. Persistence, queues and data safety
- Persistent job state in PostgreSQL.
- Resumable uploads and downloads.
- Safe queues with retry and dead-letter handling.
- Atomic manifest writes.
- Conflict preservation.
- Backup and restore procedures.
- No silent data loss when free compute is unavailable.

## 9. Cross-milestone parallel work
- M9 PoC can run alongside M6/M7.
- M10 and M11 can run alongside M8/M9.
- M13 worker can start after M3/M4.
- Tests and documentation should run continuously.
- M16 security work can begin after M6.

## 10. Essential quality features not to skip
- Manifest validation and migration.
- Conflict preservation.
- Atomic writes and resumable transfers.
- Reference validation.
- Job retry/cancellation/recovery.
- 1080p verification.
- Backup and restore testing.
- Performance and memory testing.

## 11. Final note
This roadmap preserves all approved milestones and existing data. It documents free-only operation and clearly identifies free-tier limitations. It does not implement anything.

Please approve, revise, or reject this revised master roadmap before starting Milestone 6.

echo "written"
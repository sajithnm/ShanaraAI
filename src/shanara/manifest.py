"""Versioned project manifest validation for Shanara AI Studio."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

MANIFEST_SCHEMA_VERSION = 2
VALID_RESOLUTIONS = {"720p", "1080p"}
VALID_ASPECT_RATIOS = {"16:9", "9:16", "1:1", "4:3"}
VALID_ASSET_TYPES = {
    "character",
    "audio",
    "animation",
    "background",
    "music",
    "prop",
    "subtitle",
    "voice",
    "sfx",
}
VALID_ENTITY_TYPES = {"character", "prop"}
VALID_TRANSITIONS = {"cut", "fade", "dissolve"}
VALID_AUDIO_TRACK_KINDS = {"voice", "music", "sfx", "ambient"}
VALID_TEXT_TRACK_KINDS = {"subtitle", "title", "caption"}
VALID_TIMELINE_TRACK_TYPES = {"scene", "character", "audio", "text", "marker"}
VALID_INTERPOLATIONS = {"linear", "step", "cubic", "bezier"}


class ManifestValidationError(ValueError):
    """Raised when a manifest contains validation errors."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


def _is_int(value: Any, *, allow_bool: bool = False) -> bool:
    return isinstance(value, int) and (allow_bool or not isinstance(value, bool))


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _optional_nonempty_string(value: Any, label: str, errors: list[str]) -> None:
    if value is not None and (not isinstance(value, str) or not value.strip()):
        errors.append(f"{label} must be a non-empty string or null")


def validate_manifest(manifest: Any) -> list[str]:
    """Return a list of validation errors for a manifest."""
    errors: list[str] = []

    if not isinstance(manifest, dict):
        return ["manifest must be a JSON object"]

    if manifest.get("schemaVersion") != MANIFEST_SCHEMA_VERSION:
        errors.append("schemaVersion must be 2")

    project_id = manifest.get("projectId")
    if not isinstance(project_id, str) or not project_id.strip():
        errors.append("projectId must be a non-empty string")

    title = manifest.get("title")
    if not isinstance(title, str) or not title.strip():
        errors.append("title must be a non-empty string")

    story = manifest.get("story")
    if story is not None and not isinstance(story, str):
        errors.append("story must be a string or null")

    settings = manifest.get("settings")
    if not isinstance(settings, dict):
        errors.append("settings must be an object")
    else:
        resolution = settings.get("resolution")
        if resolution not in VALID_RESOLUTIONS:
            errors.append("settings.resolution must be one of: 720p, 1080p")
        fps = settings.get("fps")
        if not _is_int(fps) or not 1 <= fps <= 60:
            errors.append("settings.fps must be an integer from 1 to 60")
        aspect_ratio = settings.get("aspectRatio")
        if aspect_ratio not in VALID_ASPECT_RATIOS:
            errors.append("settings.aspectRatio must be a supported aspect ratio")

    assets = manifest.get("assets")
    if not isinstance(assets, list):
        errors.append("assets must be an array")
    else:
        for index, asset in enumerate(assets):
            prefix = f"assets[{index}]"
            if not isinstance(asset, dict):
                errors.append(f"{prefix} must be an object")
                continue
            if not isinstance(asset.get("id"), str) or not asset["id"].strip():
                errors.append(f"{prefix}.id must be a non-empty string")
            if asset.get("type") not in VALID_ASSET_TYPES:
                errors.append(f"{prefix}.type must be a valid asset type")
            if not isinstance(asset.get("uri"), str) or not asset["uri"].strip():
                errors.append(f"{prefix}.uri must be a non-empty string")
            if not isinstance(asset.get("hash"), str):
                errors.append(f"{prefix}.hash must be a string")
            if not _is_int(asset.get("size")) or asset["size"] < 0:
                errors.append(f"{prefix}.size must be a non-negative integer")
            license_info = asset.get("license")
            if license_info is not None:
                if not isinstance(license_info, dict):
                    errors.append(f"{prefix}.license must be an object")
                else:
                    if not isinstance(license_info.get("source"), str):
                        errors.append(f"{prefix}.license.source must be a string")
                    if not isinstance(license_info.get("licenseType"), str):
                        errors.append(f"{prefix}.license.licenseType must be a string")
                    if not isinstance(license_info.get("attribution"), str):
                        errors.append(f"{prefix}.license.attribution must be a string")
                    if not isinstance(license_info.get("commercialUse"), bool):
                        errors.append(f"{prefix}.license.commercialUse must be a boolean")

    scenes = manifest.get("scenes")
    if not isinstance(scenes, list):
        errors.append("scenes must be an array")
    else:
        for scene_index, scene in enumerate(scenes):
            prefix = f"scenes[{scene_index}]"
            if not isinstance(scene, dict):
                errors.append(f"{prefix} must be an object")
                continue
            if not isinstance(scene.get("id"), str) or not scene["id"].strip():
                errors.append(f"{prefix}.id must be a non-empty string")
            if not isinstance(scene.get("name"), str) or not scene["name"].strip():
                errors.append(f"{prefix}.name must be a non-empty string")
            duration = scene.get("durationMs")
            if not _is_int(duration) or duration <= 0:
                errors.append(f"{prefix}.durationMs must be a positive integer")
            if scene.get("backgroundAssetId") is not None and not isinstance(scene["backgroundAssetId"], str):
                errors.append(f"{prefix}.backgroundAssetId must be a string or null")
            if not isinstance(scene.get("lightingPreset"), str):
                errors.append(f"{prefix}.lightingPreset must be a string")

            camera = scene.get("camera")
            if not isinstance(camera, dict):
                errors.append(f"{prefix}.camera must be an object")
            else:
                if not isinstance(camera.get("preset"), str):
                    errors.append(f"{prefix}.camera.preset must be a string")
                for key in ("position", "target"):
                    value = camera.get(key)
                    if not isinstance(value, list) or len(value) != 3 or not all(_is_number(v) for v in value):
                        errors.append(f"{prefix}.camera.{key} must be a list of 3 numbers")
                fov = camera.get("fov")
                if fov is not None and (not _is_number(fov) or not 1 <= fov <= 179):
                    errors.append(f"{prefix}.camera.fov must be a number from 1 to 179")

            transition_in = scene.get("transitionIn")
            if transition_in is not None:
                if not isinstance(transition_in, dict):
                    errors.append(f"{prefix}.transitionIn must be an object or null")
                else:
                    if transition_in.get("type") not in VALID_TRANSITIONS:
                        errors.append(f"{prefix}.transitionIn.type must be a valid transition")
                    if not _is_int(transition_in.get("durationMs")) or transition_in["durationMs"] < 0:
                        errors.append(f"{prefix}.transitionIn.durationMs must be a non-negative integer")

            entities = scene.get("entities")
            if not isinstance(entities, list):
                errors.append(f"{prefix}.entities must be an array")
            else:
                for entity_index, entity in enumerate(entities):
                    eprefix = f"{prefix}.entities[{entity_index}]"
                    if not isinstance(entity, dict):
                        errors.append(f"{eprefix} must be an object")
                        continue
                    if not isinstance(entity.get("id"), str) or not entity["id"].strip():
                        errors.append(f"{eprefix}.id must be a non-empty string")
                    _optional_nonempty_string(entity.get("name"), f"{eprefix}.name", errors)
                    if entity.get("type") not in VALID_ENTITY_TYPES:
                        errors.append(f"{eprefix}.type must be a valid entity type")
                    asset_id = entity.get("assetId")
                    character_id = entity.get("characterId")
                    if asset_id is not None and (not isinstance(asset_id, str) or not asset_id.strip()):
                        errors.append(f"{eprefix}.assetId must be a non-empty string or null")
                    if character_id is not None and (not isinstance(character_id, str) or not character_id.strip()):
                        errors.append(f"{eprefix}.characterId must be a non-empty string or null")
                    if (asset_id is None or (isinstance(asset_id, str) and not asset_id.strip())) and (character_id is None or (isinstance(character_id, str) and not character_id.strip())):
                        errors.append(f"{eprefix} must include assetId or characterId")
                    _optional_nonempty_string(entity.get("action"), f"{eprefix}.action", errors)
                    transform = entity.get("transform")
                    if not isinstance(transform, dict):
                        errors.append(f"{eprefix}.transform must be an object")
                    else:
                        for key in ("position", "rotation"):
                            value = transform.get(key)
                            if not isinstance(value, list) or len(value) != 3 or not all(_is_number(v) for v in value):
                                errors.append(f"{eprefix}.transform.{key} must be a list of 3 numbers")
                        scale = transform.get("scale")
                        if not _is_number(scale) or scale <= 0:
                            errors.append(f"{eprefix}.transform.scale must be a positive number")
                    if not isinstance(entity.get("animationClip"), str) or not entity["animationClip"].strip():
                        errors.append(f"{eprefix}.animationClip must be a non-empty string")
                    if not isinstance(entity.get("expressionTrack"), list):
                        errors.append(f"{eprefix}.expressionTrack must be an array")
                    actions = entity.get("actions")
                    if not isinstance(actions, list):
                        errors.append(f"{eprefix}.actions must be an array")
                    else:
                        for action_index, action in enumerate(actions):
                            aprefix = f"{eprefix}.actions[{action_index}]"
                            if not isinstance(action, dict):
                                errors.append(f"{aprefix} must be an object")
                                continue
                            if not isinstance(action.get("id"), str) or not action["id"].strip():
                                errors.append(f"{aprefix}.id must be a non-empty string")
                            if not isinstance(action.get("type"), str) or not action["type"].strip():
                                errors.append(f"{aprefix}.type must be a non-empty string")
                            if not _is_int(action.get("startMs")) or action["startMs"] < 0:
                                errors.append(f"{aprefix}.startMs must be a non-negative integer")
                            if not _is_int(action.get("durationMs")) or action["durationMs"] <= 0:
                                errors.append(f"{aprefix}.durationMs must be a positive integer")
                            parameters = action.get("parameters")
                            if parameters is not None and not isinstance(parameters, dict):
                                errors.append(f"{aprefix}.parameters must be an object")
                    movement_track = entity.get("movementTrack")
                    if movement_track is not None:
                        if not isinstance(movement_track, list):
                            errors.append(f"{eprefix}.movementTrack must be an array")
                        else:
                            for keyframe_index, keyframe in enumerate(movement_track):
                                kprefix = f"{eprefix}.movementTrack[{keyframe_index}]"
                                if not isinstance(keyframe, dict):
                                    errors.append(f"{kprefix} must be an object")
                                    continue
                                if not _is_int(keyframe.get("timeMs")) or keyframe["timeMs"] < 0:
                                    errors.append(f"{kprefix}.timeMs must be a non-negative integer")
                                for key in ("position", "rotation"):
                                    value = keyframe.get(key)
                                    if value is not None:
                                        if not isinstance(value, list) or len(value) != 3 or not all(_is_number(v) for v in value):
                                            errors.append(f"{kprefix}.{key} must be a list of 3 numbers or null")
                                scale = keyframe.get("scale")
                                if scale is not None and (not _is_number(scale) or scale <= 0):
                                    errors.append(f"{kprefix}.scale must be a positive number or null")
                                interpolation = keyframe.get("interpolation")
                                if interpolation is not None and interpolation not in VALID_INTERPOLATIONS:
                                    errors.append(f"{kprefix}.interpolation must be a valid interpolation")
                                clip_ref = keyframe.get("clipId")
                                if clip_ref is not None and (not isinstance(clip_ref, str) or not clip_ref.strip()):
                                    errors.append(f"{kprefix}.clipId must be a non-empty string or null")
                                parameters = keyframe.get("parameters")
                                if parameters is not None and not isinstance(parameters, dict):
                                    errors.append(f"{kprefix}.parameters must be an object")

                    voice_track = entity.get("voiceTrack")
                    if voice_track is not None:
                        if not isinstance(voice_track, dict):
                            errors.append(f"{eprefix}.voiceTrack must be an object")
                        else:
                            if not isinstance(voice_track.get("audioAssetId"), str) or not voice_track["audioAssetId"].strip():
                                errors.append(f"{eprefix}.voiceTrack.audioAssetId must be a non-empty string")
                            if not _is_int(voice_track.get("startMs")) or voice_track["startMs"] < 0:
                                errors.append(f"{eprefix}.voiceTrack.startMs must be a non-negative integer")
                    lip_sync_track = entity.get("lipSyncTrack")
                    if lip_sync_track is not None:
                        if not isinstance(lip_sync_track, dict):
                            errors.append(f"{eprefix}.lipSyncTrack must be an object")
                        elif not isinstance(lip_sync_track.get("visemeAssetId"), str) or not lip_sync_track["visemeAssetId"].strip():
                            errors.append(f"{eprefix}.lipSyncTrack.visemeAssetId must be a non-empty string")

            audio_tracks = scene.get("audioTracks")
            if not isinstance(audio_tracks, list):
                errors.append(f"{prefix}.audioTracks must be an array")
            else:
                for track_index, track in enumerate(audio_tracks):
                    tprefix = f"{prefix}.audioTracks[{track_index}]"
                    if not isinstance(track, dict):
                        errors.append(f"{tprefix} must be an object")
                        continue
                    _optional_nonempty_string(track.get("id"), f"{tprefix}.id", errors)
                    if track.get("kind") not in VALID_AUDIO_TRACK_KINDS:
                        errors.append(f"{tprefix}.kind must be a valid audio track kind")
                    _optional_nonempty_string(track.get("label"), f"{tprefix}.label", errors)
                    if not isinstance(track.get("assetId"), str) or not track["assetId"].strip():
                        errors.append(f"{tprefix}.assetId must be a non-empty string")
                    if not _is_int(track.get("startMs")) or track["startMs"] < 0:
                        errors.append(f"{tprefix}.startMs must be a non-negative integer")
                    if not _is_number(track.get("volume")) or not 0 <= track["volume"] <= 1:
                        errors.append(f"{tprefix}.volume must be a number from 0 to 1")
                    for key in ("fadeInMs", "fadeOutMs"):
                        if not _is_int(track.get(key)) or track[key] < 0:
                            errors.append(f"{tprefix}.{key} must be a non-negative integer")

            text_tracks = scene.get("textTracks")
            if not isinstance(text_tracks, list):
                errors.append(f"{prefix}.textTracks must be an array")
            else:
                for track_index, track in enumerate(text_tracks):
                    tprefix = f"{prefix}.textTracks[{track_index}]"
                    if not isinstance(track, dict):
                        errors.append(f"{tprefix} must be an object")
                        continue
                    if not isinstance(track.get("id"), str) or not track["id"].strip():
                        errors.append(f"{tprefix}.id must be a non-empty string")
                    if track.get("kind") not in VALID_TEXT_TRACK_KINDS:
                        errors.append(f"{tprefix}.kind must be a valid text track kind")
                    asset_id = track.get("assetId")
                    if asset_id is not None and (not isinstance(asset_id, str) or not asset_id.strip()):
                        errors.append(f"{tprefix}.assetId must be a non-empty string or null")
                    if not isinstance(track.get("text"), str):
                        errors.append(f"{tprefix}.text must be a string")
                    if not _is_int(track.get("startMs")) or track["startMs"] < 0:
                        errors.append(f"{tprefix}.startMs must be a non-negative integer")
                    end_ms = track.get("endMs")
                    if not _is_int(end_ms) or end_ms <= track.get("startMs", 0):
                        errors.append(f"{tprefix}.endMs must be greater than startMs")
                    if not isinstance(track.get("position"), str):
                        errors.append(f"{tprefix}.position must be a string")
                    if not isinstance(track.get("style"), str):
                        errors.append(f"{tprefix}.style must be a string")

            transition = scene.get("transitionOut")
            if not isinstance(transition, dict):
                errors.append(f"{prefix}.transitionOut must be an object")
            else:
                if transition.get("type") not in VALID_TRANSITIONS:
                    errors.append(f"{prefix}.transitionOut.type must be a valid transition")
                if not _is_int(transition.get("durationMs")) or transition["durationMs"] < 0:
                    errors.append(f"{prefix}.transitionOut.durationMs must be a non-negative integer")
            transition_in = scene.get("transitionIn")
            if transition_in is not None and not isinstance(transition_in, dict):
                errors.append(f"{prefix}.transitionIn must be an object or null")

    timeline = manifest.get("timeline")
    if not isinstance(timeline, dict):
        errors.append("timeline must be an object")
    else:
        scene_order = timeline.get("sceneOrder")
        if not isinstance(scene_order, list) or not all(isinstance(item, str) and item.strip() for item in scene_order):
            errors.append("timeline.sceneOrder must be an array of non-empty strings")
        transitions = timeline.get("transitions")
        if not isinstance(transitions, list):
            errors.append("timeline.transitions must be an array")
        else:
            for transition_index, transition in enumerate(transitions):
                tprefix = f"timeline.transitions[{transition_index}]"
                if not isinstance(transition, dict):
                    errors.append(f"{tprefix} must be an object")
                    continue
                if transition.get("type") not in VALID_TRANSITIONS:
                    errors.append(f"{tprefix}.type must be a valid transition")
                if not _is_int(transition.get("durationMs")) or transition["durationMs"] < 0:
                    errors.append(f"{tprefix}.durationMs must be a non-negative integer")
                for key in ("fromSceneId", "toSceneId"):
                    value = transition.get(key)
                    if value is not None and (not isinstance(value, str) or not value.strip()):
                        errors.append(f"{tprefix}.{key} must be a non-empty string or null")
        markers = timeline.get("markers")
        if not isinstance(markers, list):
            errors.append("timeline.markers must be an array")
        else:
            for marker_index, marker in enumerate(markers):
                mprefix = f"timeline.markers[{marker_index}]"
                if not isinstance(marker, dict):
                    errors.append(f"{mprefix} must be an object")
                    continue
                if not isinstance(marker.get("id"), str) or not marker["id"].strip():
                    errors.append(f"{mprefix}.id must be a non-empty string")
                if not isinstance(marker.get("label"), str):
                    errors.append(f"{mprefix}.label must be a string")
                if not _is_int(marker.get("timeMs")) or marker["timeMs"] < 0:
                    errors.append(f"{mprefix}.timeMs must be a non-negative integer")
        tracks = timeline.get("tracks")
        if not isinstance(tracks, list):
            errors.append("timeline.tracks must be an array")
        else:
            for track_index, track in enumerate(tracks):
                tprefix = f"timeline.tracks[{track_index}]"
                if not isinstance(track, dict):
                    errors.append(f"{tprefix} must be an object")
                    continue
                if not isinstance(track.get("id"), str) or not track["id"].strip():
                    errors.append(f"{tprefix}.id must be a non-empty string")
                if track.get("type") not in VALID_TIMELINE_TRACK_TYPES:
                    errors.append(f"{tprefix}.type must be a valid timeline track type")
                clips = track.get("clips")
                if not isinstance(clips, list):
                    errors.append(f"{tprefix}.clips must be an array")
                else:
                    for clip_index, clip in enumerate(clips):
                        cprefix = f"{tprefix}.clips[{clip_index}]"
                        if not isinstance(clip, dict):
                            errors.append(f"{cprefix} must be an object")
                            continue
                        if not isinstance(clip.get("id"), str) or not clip["id"].strip():
                            errors.append(f"{cprefix}.id must be a non-empty string")
                        if not _is_int(clip.get("startMs")) or clip["startMs"] < 0:
                            errors.append(f"{cprefix}.startMs must be a non-negative integer")
                        if not _is_int(clip.get("durationMs")) or clip["durationMs"] <= 0:
                            errors.append(f"{cprefix}.durationMs must be a positive integer")
                        ref_id = clip.get("refId")
                        if ref_id is not None and (not isinstance(ref_id, str) or not ref_id.strip()):
                            errors.append(f"{cprefix}.refId must be a non-empty string or null")

    return errors


def validate_manifest_or_raise(manifest: Any) -> None:
    errors = validate_manifest(manifest)
    if errors:
        raise ManifestValidationError(errors)


def validate_manifest_file(path: str | Path) -> list[str]:
    try:
        with Path(path).open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        return [f"unable to read manifest: {exc}"]
    return validate_manifest(data)


def migrate_manifest(manifest: Any) -> dict:
    if not isinstance(manifest, dict):
        raise ManifestValidationError(["manifest must be a JSON object"])

    version = manifest.get("schemaVersion")
    if version == MANIFEST_SCHEMA_VERSION:
        return copy.deepcopy(manifest)
    if version != 1:
        raise ManifestValidationError([f"unsupported manifest schema version: {version}"])

    migrated = copy.deepcopy(manifest)
    migrated["schemaVersion"] = MANIFEST_SCHEMA_VERSION

    scenes = migrated.get("scenes")
    if isinstance(scenes, list):
        for index, scene in enumerate(scenes):
            if not isinstance(scene, dict):
                continue
            scene.setdefault("name", f"Scene {index + 1}")
            entities = scene.get("entities")
            if isinstance(entities, list):
                for entity in entities:
                    if isinstance(entity, dict):
                        entity.setdefault("actions", [])
            audio_tracks = scene.get("audioTracks")
            if isinstance(audio_tracks, list):
                for track in audio_tracks:
                    if isinstance(track, dict):
                        track.setdefault("kind", "ambient")
                        track.setdefault("label", None)
            text_tracks = scene.get("textTracks")
            if isinstance(text_tracks, list):
                for track in text_tracks:
                    if isinstance(track, dict):
                        track.setdefault("kind", "subtitle")

    timeline = migrated.get("timeline")
    if not isinstance(timeline, dict):
        migrated["timeline"] = {
            "sceneOrder": [],
            "transitions": [],
            "markers": [],
            "tracks": [],
        }
    else:
        timeline.setdefault("sceneOrder", [])
        normalized_transitions = []
        for transition in timeline.get("transitions", []):
            if isinstance(transition, str):
                normalized_transitions.append({"type": transition, "durationMs": 0})
            elif isinstance(transition, dict):
                normalized_transitions.append(transition)
        timeline["transitions"] = normalized_transitions
        timeline.setdefault("markers", [])
        timeline.setdefault("tracks", [])

    return migrated


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        print("usage: python manifest.py <manifest.json>")
        raise SystemExit(2)
    file_errors = validate_manifest_file(sys.argv[1])
    if file_errors:
        print("\n".join(file_errors))
        raise SystemExit(1)
    print("manifest is valid")



def get_referenced_asset_ids(manifest: Any) -> set[str]:
    """Return asset IDs referenced by a manifest."""
    references: set[str] = set()
    if not isinstance(manifest, dict):
        return references

    for scene in manifest.get("scenes", []):
        if not isinstance(scene, dict):
            continue
        background = scene.get("backgroundAssetId")
        if isinstance(background, str) and background.strip():
            references.add(background)
        for entity in scene.get("entities", []):
            if not isinstance(entity, dict):
                continue
            asset_id = entity.get("assetId")
            if isinstance(asset_id, str) and asset_id.strip():
                references.add(asset_id)
            voice_track = entity.get("voiceTrack")
            if isinstance(voice_track, dict):
                audio_asset_id = voice_track.get("audioAssetId")
                if isinstance(audio_asset_id, str) and audio_asset_id.strip():
                    references.add(audio_asset_id)
            lip_sync_track = entity.get("lipSyncTrack")
            if isinstance(lip_sync_track, dict):
                viseme_asset_id = lip_sync_track.get("visemeAssetId")
                if isinstance(viseme_asset_id, str) and viseme_asset_id.strip():
                    references.add(viseme_asset_id)
        for track in scene.get("audioTracks", []):
            if isinstance(track, dict):
                asset_id = track.get("assetId")
                if isinstance(asset_id, str) and asset_id.strip():
                    references.add(asset_id)
        for track in scene.get("textTracks", []):
            if isinstance(track, dict):
                asset_id = track.get("assetId")
                if isinstance(asset_id, str) and asset_id.strip():
                    references.add(asset_id)
    return references


def get_referenced_character_ids(manifest: Any) -> set[str]:
    """Return character-library IDs referenced by a manifest."""
    references: set[str] = set()
    if not isinstance(manifest, dict):
        return references
    for scene in manifest.get("scenes", []):
        if not isinstance(scene, dict):
            continue
        for entity in scene.get("entities", []):
            if isinstance(entity, dict):
                character_id = entity.get("characterId")
                if isinstance(character_id, str) and character_id.strip():
                    references.add(character_id)
    return references


def get_referenced_animation_clip_ids(manifest: Any) -> set[str]:
    """Return animation clip IDs referenced by movement tracks."""
    references: set[str] = set()
    if not isinstance(manifest, dict):
        return references
    for scene in manifest.get("scenes", []):
        if not isinstance(scene, dict):
            continue
        for entity in scene.get("entities", []):
            if not isinstance(entity, dict):
                continue
            for keyframe in entity.get("movementTrack", []):
                if isinstance(keyframe, dict):
                    clip_id = keyframe.get("clipId")
                    if isinstance(clip_id, str) and clip_id.strip():
                        references.add(clip_id)
    return references


def validate_asset_references(
    manifest: Any, available_assets: dict[str, dict[str, Any]] | None = None
) -> list[str]:
    """Validate that referenced asset IDs exist and have compatible types."""
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return ["manifest must be a JSON object"]

    if available_assets is None:
        available_assets = {}
        for asset in manifest.get("assets", []):
            if isinstance(asset, dict) and isinstance(asset.get("id"), str):
                available_assets[asset["id"]] = asset

    type_rules = {
        "background": {"background"},
        "entity": {"character", "prop"},
        "audio": {"audio", "music", "voice", "sfx"},
        "text": {"subtitle"},
        "voice": {"voice", "audio"},
        "viseme": {"animation", "character", "prop"},
        "animation_clip": {"animation"},
    }

    for scene_index, scene in enumerate(manifest.get("scenes", [])):
        if not isinstance(scene, dict):
            continue
        scene_prefix = f"scenes[{scene_index}]"

        background_id = scene.get("backgroundAssetId")
        if isinstance(background_id, str) and background_id.strip():
            asset = available_assets.get(background_id)
            if asset is None:
                errors.append(f"{scene_prefix}.backgroundAssetId references missing asset: {background_id}")
            elif asset.get("type") not in type_rules["background"]:
                errors.append(
                    f"{scene_prefix}.backgroundAssetId references asset with incorrect type: {background_id}"
                )

        for entity_index, entity in enumerate(scene.get("entities", [])):
            if not isinstance(entity, dict):
                continue
            eprefix = f"{scene_prefix}.entities[{entity_index}]"
            asset_id = entity.get("assetId")
            if isinstance(asset_id, str) and asset_id.strip():
                asset = available_assets.get(asset_id)
                if asset is None:
                    errors.append(f"{eprefix}.assetId references missing asset: {asset_id}")
                elif asset.get("type") not in type_rules["entity"]:
                    errors.append(f"{eprefix}.assetId references asset with incorrect type: {asset_id}")

            voice_track = entity.get("voiceTrack")
            if isinstance(voice_track, dict):
                audio_asset_id = voice_track.get("audioAssetId")
                if isinstance(audio_asset_id, str) and audio_asset_id.strip():
                    asset = available_assets.get(audio_asset_id)
                    if asset is None:
                        errors.append(f"{eprefix}.voiceTrack.audioAssetId references missing asset: {audio_asset_id}")
                    elif asset.get("type") not in type_rules["voice"]:
                        errors.append(
                            f"{eprefix}.voiceTrack.audioAssetId references asset with incorrect type: {audio_asset_id}"
                        )

            lip_sync_track = entity.get("lipSyncTrack")
            if isinstance(lip_sync_track, dict):
                viseme_asset_id = lip_sync_track.get("visemeAssetId")
                if isinstance(viseme_asset_id, str) and viseme_asset_id.strip():
                    asset = available_assets.get(viseme_asset_id)
                    if asset is None:
                        errors.append(f"{eprefix}.lipSyncTrack.visemeAssetId references missing asset: {viseme_asset_id}")
                    elif asset.get("type") not in type_rules["viseme"]:
                        errors.append(
                            f"{eprefix}.lipSyncTrack.visemeAssetId references asset with incorrect type: {viseme_asset_id}"
                        )

            for keyframe_index, keyframe in enumerate(entity.get("movementTrack", [])):
                if not isinstance(keyframe, dict):
                    continue
                clip_id = keyframe.get("clipId")
                if isinstance(clip_id, str) and clip_id.strip():
                    asset = available_assets.get(clip_id)
                    if asset is None:
                        errors.append(
                            f"{eprefix}.movementTrack[{keyframe_index}].clipId references missing asset: {clip_id}"
                        )
                    elif asset.get("type") not in type_rules["animation_clip"]:
                        errors.append(
                            f"{eprefix}.movementTrack[{keyframe_index}].clipId references asset with incorrect type: {clip_id}"
                        )

        for track_index, track in enumerate(scene.get("audioTracks", [])):
            if not isinstance(track, dict):
                continue
            asset_id = track.get("assetId")
            if isinstance(asset_id, str) and asset_id.strip():
                asset = available_assets.get(asset_id)
                if asset is None:
                    errors.append(f"{scene_prefix}.audioTracks[{track_index}].assetId references missing asset: {asset_id}")
                elif asset.get("type") not in type_rules["audio"]:
                    errors.append(
                        f"{scene_prefix}.audioTracks[{track_index}].assetId references asset with incorrect type: {asset_id}"
                    )

        for track_index, track in enumerate(scene.get("textTracks", [])):
            if not isinstance(track, dict):
                continue
            asset_id = track.get("assetId")
            if isinstance(asset_id, str) and asset_id.strip():
                asset = available_assets.get(asset_id)
                if asset is None:
                    errors.append(f"{scene_prefix}.textTracks[{track_index}].assetId references missing asset: {asset_id}")
                elif asset.get("type") not in type_rules["text"]:
                    errors.append(
                        f"{scene_prefix}.textTracks[{track_index}].assetId references asset with incorrect type: {asset_id}"
                    )

    return errors


def validate_character_references(manifest: Any, available_character_ids: set[str]) -> list[str]:
    """Validate that referenced character-library IDs exist."""
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return ["manifest must be a JSON object"]
    available = set(available_character_ids or [])
    for scene_index, scene in enumerate(manifest.get("scenes", [])):
        if not isinstance(scene, dict):
            continue
        for entity_index, entity in enumerate(scene.get("entities", [])):
            if not isinstance(entity, dict):
                continue
            character_id = entity.get("characterId")
            if isinstance(character_id, str) and character_id.strip() and character_id not in available:
                errors.append(
                    f"scenes[{scene_index}].entities[{entity_index}].characterId references missing character: {character_id}"
                )
    return errors


def validate_animation_clip_references(manifest: Any, available_clip_ids: set[str]) -> list[str]:
    """Validate movement clip IDs against an available clip set."""
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return ["manifest must be a JSON object"]
    available = set(available_clip_ids or [])
    for scene_index, scene in enumerate(manifest.get("scenes", [])):
        if not isinstance(scene, dict):
            continue
        for entity_index, entity in enumerate(scene.get("entities", [])):
            if not isinstance(entity, dict):
                continue
            for keyframe_index, keyframe in enumerate(entity.get("movementTrack", [])):
                if not isinstance(keyframe, dict):
                    continue
                clip_id = keyframe.get("clipId")
                if isinstance(clip_id, str) and clip_id.strip() and clip_id not in available:
                    errors.append(
                        f"scenes[{scene_index}].entities[{entity_index}].movementTrack[{keyframe_index}].clipId references missing animation clip: {clip_id}"
                    )
    return errors

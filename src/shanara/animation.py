"""3D animation foundations for Shanara AI Studio."""

from __future__ import annotations

from typing import Any

from .manifest import VALID_INTERPOLATIONS

CANONICAL_RIG_VERSION = "Shanara Humanoid Rig v1"
CANONICAL_RIG_UNITS = "meters"
CANONICAL_RIG_COORDINATE_SYSTEM = "right-handed, Y up, Z forward"
CANONICAL_RIG_REST_POSE = "A-pose"

CANONICAL_RIG_BONES: list[dict[str, Any]] = [
    {"name": "Root", "parent": None, "required": True},
    {"name": "Hips", "parent": "Root", "required": True},
    {"name": "Spine", "parent": "Hips", "required": True},
    {"name": "Chest", "parent": "Spine", "required": True},
    {"name": "UpperChest", "parent": "Chest", "required": True},
    {"name": "Neck", "parent": "UpperChest", "required": True},
    {"name": "Head", "parent": "Neck", "required": True},
    {"name": "Jaw", "parent": "Head", "required": False},
    {"name": "Eye_L", "parent": "Head", "required": False},
    {"name": "Eye_R", "parent": "Head", "required": False},
    {"name": "Shoulder_L", "parent": "UpperChest", "required": True},
    {"name": "UpperArm_L", "parent": "Shoulder_L", "required": True},
    {"name": "LowerArm_L", "parent": "UpperArm_L", "required": True},
    {"name": "Hand_L", "parent": "LowerArm_L", "required": True},
    {"name": "Thumb_01_L", "parent": "Hand_L", "required": False},
    {"name": "Index_01_L", "parent": "Hand_L", "required": False},
    {"name": "Middle_01_L", "parent": "Hand_L", "required": False},
    {"name": "Ring_01_L", "parent": "Hand_L", "required": False},
    {"name": "Pinky_01_L", "parent": "Hand_L", "required": False},
    {"name": "Shoulder_R", "parent": "UpperChest", "required": True},
    {"name": "UpperArm_R", "parent": "Shoulder_R", "required": True},
    {"name": "LowerArm_R", "parent": "UpperArm_R", "required": True},
    {"name": "Hand_R", "parent": "LowerArm_R", "required": True},
    {"name": "Thumb_01_R", "parent": "Hand_R", "required": False},
    {"name": "Index_01_R", "parent": "Hand_R", "required": False},
    {"name": "Middle_01_R", "parent": "Hand_R", "required": False},
    {"name": "Ring_01_R", "parent": "Hand_R", "required": False},
    {"name": "Pinky_01_R", "parent": "Hand_R", "required": False},
    {"name": "UpperLeg_L", "parent": "Hips", "required": True},
    {"name": "LowerLeg_L", "parent": "UpperLeg_L", "required": True},
    {"name": "Foot_L", "parent": "LowerLeg_L", "required": True},
    {"name": "Toe_L", "parent": "Foot_L", "required": False},
    {"name": "UpperLeg_R", "parent": "Hips", "required": True},
    {"name": "LowerLeg_R", "parent": "UpperLeg_R", "required": True},
    {"name": "Foot_R", "parent": "LowerLeg_R", "required": True},
    {"name": "Toe_R", "parent": "Foot_R", "required": False},
]

VALID_EXPRESSIONS = {
    "neutral",
    "smile",
    "frown",
    "surprise",
    "anger",
    "sad",
    "blink_left",
    "blink_right",
    "brow_up_left",
    "brow_up_right",
    "brow_down_left",
    "brow_down_right",
    "jaw_open",
}

VALID_VISEMES = {
    "viseme_A",
    "viseme_B",
    "viseme_C",
    "viseme_D",
    "viseme_E",
    "viseme_F",
    "viseme_G",
    "viseme_H",
    "viseme_X",
}

# Rhubarb produces cues A-H and X. Shanara maps each cue to a viseme morph target.
# This is a timing/label mapping only; 3D render compatibility still requires a PoC.
RUBARB_TO_SHANARA_VISEMES = {
    "A": "viseme_A",
    "B": "viseme_B",
    "C": "viseme_C",
    "D": "viseme_D",
    "E": "viseme_E",
    "F": "viseme_F",
    "G": "viseme_G",
    "H": "viseme_H",
    "X": "viseme_X",
}

RUBARB_REQUIRED_VISEMES = {"A", "B", "C", "D", "E", "F", "G", "H", "X"}

VALID_ANIMATION_TRACK_PROPERTIES = {"transform", "blendshape"}


def validate_canonical_rig(rig_type: str | None) -> list[str]:
    if rig_type is None:
        return []
    if rig_type != "humanoid":
        return ["rigType must be 'humanoid' for Shanara Humanoid Rig v1"]
    return []


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate_animation_clip(clip: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(clip, dict):
        return ["animation clip must be a JSON object"]

    clip_id = clip.get("id")
    if not isinstance(clip_id, str) or not clip_id.strip():
        errors.append("id must be a non-empty string")

    name = clip.get("name")
    if not isinstance(name, str) or not name.strip():
        errors.append("name must be a non-empty string")

    duration_ms = clip.get("durationMs")
    if not isinstance(duration_ms, int) or isinstance(duration_ms, bool) or duration_ms <= 0:
        errors.append("durationMs must be a positive integer")

    fps = clip.get("fps")
    if fps is not None and (not isinstance(fps, int) or isinstance(fps, bool) or not 1 <= fps <= 120):
        errors.append("fps must be an integer from 1 to 120")

    if "loop" in clip and not isinstance(clip.get("loop"), bool):
        errors.append("loop must be a boolean")

    if "rootMotion" in clip and not isinstance(clip.get("rootMotion"), bool):
        errors.append("rootMotion must be a boolean")

    source_uri = clip.get("sourceUri")
    if source_uri is not None and (not isinstance(source_uri, str) or not source_uri.strip()):
        errors.append("sourceUri must be a non-empty string")

    tracks = clip.get("tracks")
    if not isinstance(tracks, list):
        errors.append("tracks must be an array")
    else:
        for track_index, track in enumerate(tracks):
            prefix = f"tracks[{track_index}]"
            if not isinstance(track, dict):
                errors.append(f"{prefix} must be an object")
                continue
            target = track.get("target")
            if not isinstance(target, str) or not target.strip():
                errors.append(f"{prefix}.target must be a non-empty string")
            property_name = track.get("property")
            if property_name is not None and property_name not in VALID_ANIMATION_TRACK_PROPERTIES:
                errors.append(f"{prefix}.property must be transform or blendshape")
            keyframes = track.get("keyframes")
            if not isinstance(keyframes, list):
                errors.append(f"{prefix}.keyframes must be an array")
                continue
            for keyframe_index, keyframe in enumerate(keyframes):
                kprefix = f"{prefix}.keyframes[{keyframe_index}]"
                if not isinstance(keyframe, dict):
                    errors.append(f"{kprefix} must be an object")
                    continue
                time_ms = keyframe.get("timeMs")
                if not isinstance(time_ms, int) or isinstance(time_ms, bool) or time_ms < 0:
                    errors.append(f"{kprefix}.timeMs must be a non-negative integer")
                for key in ("position", "rotation"):
                    value = keyframe.get(key)
                    if value is not None:
                        if not isinstance(value, list) or len(value) != 3 or not all(_is_number(v) for v in value):
                            errors.append(f"{kprefix}.{key} must be a list of 3 numbers")
                scale = keyframe.get("scale")
                if scale is not None and (not _is_number(scale) or scale <= 0):
                    errors.append(f"{kprefix}.scale must be a positive number")
                weights = keyframe.get("weights")
                if weights is not None:
                    if not isinstance(weights, dict) or not all(
                        isinstance(weight_name, str) and _is_number(weight_value)
                        for weight_name, weight_value in weights.items()
                    ):
                        errors.append(f"{kprefix}.weights must be an object of numeric values")
                interpolation = keyframe.get("interpolation")
                if interpolation is not None and interpolation not in VALID_INTERPOLATIONS:
                    errors.append(f"{kprefix}.interpolation must be a valid interpolation")
                parameters = keyframe.get("parameters")
                if parameters is not None and not isinstance(parameters, dict):
                    errors.append(f"{kprefix}.parameters must be an object")

    license_info = clip.get("license")
    if license_info is not None:
        if not isinstance(license_info, dict):
            errors.append("license must be an object")
        else:
            if not isinstance(license_info.get("source"), str):
                errors.append("license.source must be a string")
            if not isinstance(license_info.get("licenseType"), str):
                errors.append("license.licenseType must be a string")
            if not isinstance(license_info.get("attribution"), str):
                errors.append("license.attribution must be a string")
            if not isinstance(license_info.get("commercialUse"), bool):
                errors.append("license.commercialUse must be a boolean")

    return errors


def validate_character_package(
    definition: Any,
    available_asset_ids: set[str] | None = None,
    available_clip_ids: set[str] | None = None,
) -> list[str]:
    """Validate character package metadata while preserving unknown fields."""
    from .characters import validate_character_definition

    errors = validate_character_definition(definition, available_asset_ids, available_clip_ids)
    if not isinstance(definition, dict):
        return errors

    package_format = definition.get("format")
    if package_format is not None and package_format not in {"gltf", "glb"}:
        errors.append("format must be 'gltf' or 'glb'")

    rig_version = definition.get("canonicalRigVersion")
    if rig_version is not None and (not isinstance(rig_version, str) or not rig_version.strip()):
        errors.append("canonicalRigVersion must be a non-empty string")

    rig_type = definition.get("rigType")
    errors.extend(validate_canonical_rig(rig_type))

    for field in ("previewUri", "thumbnailUri", "modelUri"):
        value = definition.get(field)
        if value is not None and (not isinstance(value, str) or not value.strip()):
            errors.append(f"{field} must be a non-empty string")

    model_asset_id = definition.get("modelAssetId")
    if model_asset_id is not None and (not isinstance(model_asset_id, str) or not model_asset_id.strip()):
        errors.append("modelAssetId must be a non-empty string")

    if definition.get("modelUri") is None and definition.get("modelAssetId") is None:
        errors.append("character package must include modelUri or modelAssetId")

    polygon_count = definition.get("polygonCount")
    if polygon_count is not None and (not isinstance(polygon_count, int) or isinstance(polygon_count, bool) or polygon_count < 0):
        errors.append("polygonCount must be a non-negative integer")

    bounding_box = definition.get("boundingBox")
    if bounding_box is not None:
        if not isinstance(bounding_box, dict):
            errors.append("boundingBox must be an object")
        else:
            for key in ("min", "max"):
                value = bounding_box.get(key)
                if not isinstance(value, list) or len(value) != 3 or not all(_is_number(v) for v in value):
                    errors.append(f"boundingBox.{key} must be a list of 3 numbers")

    lod_uris = definition.get("lodUris")
    if lod_uris is not None:
        if not isinstance(lod_uris, list) or not all(isinstance(item, str) and item.strip() for item in lod_uris):
            errors.append("lodUris must be an array of non-empty strings")

    expressions = definition.get("expressions")
    if expressions is not None and not isinstance(expressions, (list, dict)):
        errors.append("expressions must be an array or object")
    if isinstance(expressions, list):
        for expression in expressions:
            if not isinstance(expression, (str, dict)):
                errors.append("expressions items must be strings or objects")
    elif isinstance(expressions, dict):
        for key, value in expressions.items():
            if not isinstance(key, str) or not isinstance(value, (str, dict)):
                errors.append("expressions entries must use string keys and string or object values")

    visemes = definition.get("visemes")
    if visemes is not None and not isinstance(visemes, (list, dict)):
        errors.append("visemes must be an array or object")
    if isinstance(visemes, list):
        for viseme in visemes:
            if not isinstance(viseme, (str, dict)):
                errors.append("visemes items must be strings or objects")
    elif isinstance(visemes, dict):
        for key, value in visemes.items():
            if not isinstance(key, str) or not isinstance(value, (str, dict)):
                errors.append("visemes entries must use string keys and string or object values")

    return errors

"""Local FFmpeg-based render helpers for Shanara AI Studio.

This module provides a deterministic renderer used for development, tests, and
local previews. It produces real MP4 output from a valid project manifest and
can mix local audio assets when they are available. It is intentionally free of
paid services and heavy AI dependencies.
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import tempfile
import wave
from pathlib import Path

from .tts import synthesize_speech
from typing import Any

_RESOLUTIONS = {
    ("720p", "16:9"): (1280, 720),
    ("720p", "9:16"): (720, 1280),
    ("720p", "1:1"): (720, 720),
    ("720p", "4:3"): (960, 720),
    ("1080p", "16:9"): (1920, 1080),
    ("1080p", "9:16"): (1080, 1920),
    ("1080p", "1:1"): (1080, 1080),
    ("1080p", "4:3"): (1440, 1080),
}

_SCENE_COLORS = ["#1f2937", "#111827", "#0f172a", "#1e293b", "#312e81"]
_VISEMES = ["viseme_X", "viseme_A", "viseme_B", "viseme_C", "viseme_D", "viseme_E"]


class RenderError(RuntimeError):
    """Raised when rendering fails."""


def _dimensions(manifest: dict[str, Any]) -> tuple[int, int]:
    settings = manifest.get("settings", {}) if isinstance(manifest, dict) else {}
    resolution = settings.get("resolution", "720p")
    aspect_ratio = settings.get("aspectRatio", "16:9")
    return _RESOLUTIONS.get((resolution, aspect_ratio), (1280, 720))


def _run_ffmpeg(args: list[str]) -> None:
    completed = subprocess.run(
        ["ffmpeg", "-y", *args],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        timeout=600,
    )
    if completed.returncode != 0:
        raise RenderError(completed.stderr.strip() or "ffmpeg failed")


def _resolve_asset_path(asset_root: Path | None, uri: str) -> Path | None:
    if not uri or uri.startswith(("http://", "https://")):
        return None
    path = Path(uri)
    if not path.is_absolute() and asset_root is not None:
        path = asset_root / path
    return path if path.is_file() else None


def _collect_audio_paths(manifest: dict[str, Any], asset_root: Path | None) -> list[Path]:
    assets = {asset.get("id"): asset for asset in manifest.get("assets", []) if isinstance(asset, dict)}
    paths: list[Path] = []
    for scene in manifest.get("scenes", []):
        if not isinstance(scene, dict):
            continue
        for track in scene.get("audioTracks", []) or []:
            if not isinstance(track, dict):
                continue
            asset_id = track.get("assetId")
            asset = assets.get(asset_id) if isinstance(asset_id, str) else None
            if asset is None:
                continue
            path = _resolve_asset_path(asset_root, str(asset.get("uri", "")))
            if path is not None:
                paths.append(path)
    return paths


def _mix_audio(audio_paths: list[Path], output: Path) -> None:
    if not audio_paths:
        return
    if len(audio_paths) == 1:
        _run_ffmpeg(["-i", str(audio_paths[0]), "-ar", "48000", "-ac", "2", str(output)])
        return
    args: list[str] = []
    for path in audio_paths:
        args.extend(["-i", str(path)])
    filter_inputs = "".join(f"[{i}:a]" for i in range(len(audio_paths)))
    args.extend(
        [
            "-filter_complex",
            f"{filter_inputs}amix=inputs={len(audio_paths)}:duration=longest:dropout_transition=2[aout]",
            "-map",
            "[aout]",
            "-ar",
            "48000",
            "-ac",
            "2",
            str(output),
        ]
    )
    _run_ffmpeg(args)


def render_manifest_to_mp4(
    manifest: dict[str, Any],
    output_path: str | Path,
    asset_root: str | Path | None = None,
) -> Path:
    """Render a manifest to an MP4 file using FFmpeg."""
    if not isinstance(manifest, dict):
        raise RenderError("manifest must be a JSON object")

    scenes = manifest.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise RenderError("manifest must contain at least one scene")

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    root = Path(asset_root) if asset_root is not None else None
    width, height = _dimensions(manifest)
    fps = int(manifest.get("settings", {}).get("fps", 30) or 30)
    if fps < 1 or fps > 60:
        fps = 30

    with tempfile.TemporaryDirectory(prefix="shanara-render-") as temp_dir:
        temp = Path(temp_dir)
        segment_paths: list[Path] = []

        for index, scene in enumerate(scenes):
            if not isinstance(scene, dict):
                raise RenderError(f"scene {index} must be an object")
            duration_ms = scene.get("durationMs", 5000)
            if not isinstance(duration_ms, int) or duration_ms <= 0:
                raise RenderError(f"scene {index} has invalid durationMs")
            duration = duration_ms / 1000.0

            title = str(scene.get("name") or f"Scene {index + 1}")
            text = title
            entities = scene.get("entities")
            if isinstance(entities, list) and entities:
                first = entities[0]
                if isinstance(first, dict) and isinstance(first.get("name"), str):
                    text = f"{title}\n{first['name']}"

            dialogue = scene.get("dialogue")
            if not isinstance(dialogue, str):
                text_tracks = scene.get("textTracks")
                if isinstance(text_tracks, list) and text_tracks:
                    first_track = text_tracks[0]
                    if isinstance(first_track, dict) and isinstance(first_track.get("text"), str):
                        dialogue = first_track["text"]
            subtitle = dialogue if isinstance(dialogue, str) else text

            color = _SCENE_COLORS[index % len(_SCENE_COLORS)]
            text_file = temp / f"scene_{index}.txt"
            text_file.write_text(text, encoding="utf-8")
            subtitle_file = temp / f"subtitle_{index}.txt"
            subtitle_file.write_text(str(subtitle), encoding="utf-8")

            segment = temp / f"segment_{index}.mp4"
            camera = scene.get("camera") if isinstance(scene.get("camera"), dict) else {}
            preset = str(camera.get("preset", "medium"))
            filters = [
                f"zoompan=z='min(zoom+0.0008,1.12)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={width}x{height}",
                f"drawtext=textfile={text_file}:fontcolor=white:fontsize={max(24, height // 24)}:"
                f"x=(w-text_w)/2:y=(h-text_h)/2:line_spacing=12",
                f"drawtext=textfile={subtitle_file}:fontcolor=yellow:fontsize={max(18, height // 32)}:"
                f"x=(w-text_w)/2:y=h-text_h-40:line_spacing=8",
            ]
            if duration >= 1.0:
                filters.append("fade=t=in:st=0:d=0.5")
                filters.append(f"fade=t=out:st={max(0.0, duration - 0.5):.3f}:d=0.5")
            _run_ffmpeg(
                [
                    "-f",
                    "lavfi",
                    "-i",
                    f"color=c={color}:s={width}x{height}:r={fps}:d={duration:.3f}",
                    "-vf",
                    ",".join(filters),
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-crf",
                    "26",
                    "-pix_fmt",
                    "yuv420p",
                    "-t",
                    f"{duration:.3f}",
                    str(segment),
                ]
            )
            segment_paths.append(segment)

        concat_list = temp / "concat.txt"
        concat_list.write_text(
            "".join(f"file '{path.as_posix()}'\n" for path in segment_paths),
            encoding="utf-8",
        )
        video_path = temp / "video.mp4"
        _run_ffmpeg(
            [
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_list),
                "-c",
                "copy",
                str(video_path),
            ]
        )

        # Build one audio segment per scene so speech and silence are sequenced,
        # rather than overlapping all tracks at the start of the video.
        assets = {asset.get("id"): asset for asset in manifest.get("assets", []) if isinstance(asset, dict)}
        scene_audio_paths: list[Path] = []

        for index, scene in enumerate(scenes):
            if not isinstance(scene, dict):
                continue
            duration_ms = scene.get("durationMs", 5000)
            if not isinstance(duration_ms, int) or duration_ms <= 0:
                duration_ms = 5000
            duration = duration_ms / 1000.0

            audio_files: list[Path] = []
            audio_tracks = scene.get("audioTracks")
            if isinstance(audio_tracks, list):
                for track in audio_tracks:
                    if not isinstance(track, dict):
                        continue
                    asset = assets.get(track.get("assetId"))
                    if not isinstance(asset, dict):
                        continue
                    path = _resolve_asset_path(root, str(asset.get("uri", "")))
                    if path is not None:
                        audio_files.append(path)

            dialogue = scene.get("dialogue")
            if not audio_files and (not isinstance(dialogue, str) or not dialogue.strip()):
                text_tracks = scene.get("textTracks")
                if isinstance(text_tracks, list) and text_tracks:
                    first = text_tracks[0]
                    if isinstance(first, dict) and isinstance(first.get("text"), str):
                        dialogue = first["text"]
            if not audio_files and isinstance(dialogue, str) and dialogue.strip():
                tts_path = temp / f"tts_{index}.wav"
                try:
                    synthesize_speech(dialogue, tts_path)
                    audio_files.append(tts_path)
                except Exception:
                    pass

            scene_audio = temp / f"scene_audio_{index}.wav"
            if audio_files:
                if len(audio_files) == 1:
                    _run_ffmpeg(
                        [
                            "-i",
                            str(audio_files[0]),
                            "-af",
                            f"apad=whole_dur={duration:.3f}",
                            "-t",
                            f"{duration:.3f}",
                            "-ar",
                            "48000",
                            "-ac",
                            "2",
                            str(scene_audio),
                        ]
                    )
                else:
                    args: list[str] = []
                    for audio_file in audio_files:
                        args.extend(["-i", str(audio_file)])
                    filter_complex = (
                        "".join(f"[{i}:a]" for i in range(len(audio_files)))
                        + f"amix=inputs={len(audio_files)}:duration=longest:dropout_transition=2,"
                        + f"apad=whole_dur={duration:.3f}[aout]"
                    )
                    args.extend(
                        [
                            "-filter_complex",
                            filter_complex,
                            "-map",
                            "[aout]",
                            "-t",
                            f"{duration:.3f}",
                            "-ar",
                            "48000",
                            "-ac",
                            "2",
                            str(scene_audio),
                        ]
                    )
                    _run_ffmpeg(args)
            else:
                _run_ffmpeg(
                    [
                        "-f",
                        "lavfi",
                        "-i",
                        "anullsrc=r=48000:cl=stereo",
                        "-t",
                        f"{duration:.3f}",
                        "-ar",
                        "48000",
                        "-ac",
                        "2",
                        str(scene_audio),
                    ]
                )
            scene_audio_paths.append(scene_audio)

        audio_list = temp / "audio_concat.txt"
        audio_list.write_text(
            "".join("file '%s'\n" % path.as_posix() for path in scene_audio_paths),
            encoding="utf-8",
        )
        final_audio = temp / "final_audio.wav"
        _run_ffmpeg(
            [
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(audio_list),
                "-c",
                "copy",
                str(final_audio),
            ]
        )

        _run_ffmpeg(
            [
                "-i",
                str(video_path),
                "-i",
                str(final_audio),
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                "-shortest",
                str(output),
            ]
        )

    if not output.is_file() or output.stat().st_size == 0:
        raise RenderError("render did not produce an output file")
    return output


def render_project_file(manifest_path: str | Path, output_path: str | Path, asset_root: str | Path | None = None) -> Path:
    with Path(manifest_path).open("r", encoding="utf-8") as file:
        manifest = json.load(file)
    return render_manifest_to_mp4(manifest, output_path, asset_root=asset_root)


def analyze_audio_visemes(audio_path: str | Path, frame_ms: int = 100) -> list[dict[str, Any]]:
    """Return a coarse amplitude-based viseme timeline for an audio file."""
    path = Path(audio_path)
    if not path.is_file():
        raise RenderError(f"audio file not found: {path}")

    wav_path = path
    temp_wav: Path | None = None
    if path.suffix.lower() != ".wav":
        temp_wav = path.with_suffix(".analysis.wav")
        _run_ffmpeg(["-i", str(path), "-ar", "16000", "-ac", "1", str(temp_wav)])
        wav_path = temp_wav

    try:
        with wave.open(str(wav_path), "rb") as wav:
            frame_rate = wav.getframerate()
            sample_width = wav.getsampwidth()
            frame_count = wav.getnframes()
            frames_per_bucket = max(1, int(frame_rate * frame_ms / 1000))
            visemes: list[dict[str, Any]] = []
            position = 0
            while position < frame_count:
                chunk = wav.readframes(min(frames_per_bucket, frame_count - position))
                if not chunk:
                    break
                if sample_width == 1:
                    samples = [abs(byte - 128) for byte in chunk]
                elif sample_width == 2:
                    import struct

                    samples = [abs(value) for value in struct.unpack("<" + "h" * (len(chunk) // 2), chunk)]
                else:
                    samples = [0]
                rms = math.sqrt(sum(sample * sample for sample in samples) / max(1, len(samples)))
                normalized = min(1.0, rms / 4000.0)
                if normalized < 0.05:
                    viseme = "viseme_X"
                elif normalized < 0.2:
                    viseme = "viseme_A"
                elif normalized < 0.4:
                    viseme = "viseme_B"
                elif normalized < 0.6:
                    viseme = "viseme_C"
                elif normalized < 0.8:
                    viseme = "viseme_D"
                else:
                    viseme = "viseme_E"
                visemes.append({"timeMs": int(position / frame_rate * 1000), "viseme": viseme, "level": round(normalized, 3)})
                position += frames_per_bucket
            return visemes
    finally:
        if temp_wav is not None and temp_wav.exists():
            temp_wav.unlink()

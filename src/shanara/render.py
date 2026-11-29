"""Local FFmpeg-based render helpers for Shanara AI Studio.

This module provides a deterministic, dependency-light renderer used for
development and tests. It is not a replacement for the planned remote render
worker, but it produces real MP4 output from a valid project manifest.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path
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
        timeout=300,
    )
    if completed.returncode != 0:
        raise RenderError(completed.stderr.strip() or "ffmpeg failed")


def render_manifest_to_mp4(manifest: dict[str, Any], output_path: str | Path) -> Path:
    """Render a manifest to an MP4 file using FFmpeg."""
    if not isinstance(manifest, dict):
        raise RenderError("manifest must be a JSON object")

    scenes = manifest.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise RenderError("manifest must contain at least one scene")

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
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

            color = _SCENE_COLORS[index % len(_SCENE_COLORS)]
            text_file = temp / f"scene_{index}.txt"
            text_file.write_text(text, encoding="utf-8")

            segment = temp / f"segment_{index}.mp4"
            _run_ffmpeg(
                [
                    "-f",
                    "lavfi",
                    "-i",
                    f"color=c={color}:s={width}x{height}:r={fps}:d={duration:.3f}",
                    "-vf",
                    (
                        f"drawtext=textfile={text_file}:fontcolor=white:fontsize={max(24, height // 24)}:"
                        f"x=(w-text_w)/2:y=(h-text_h)/2:line_spacing=12"
                    ),
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-crf",
                    "28",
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
                str(output),
            ]
        )

    if not output.is_file() or output.stat().st_size == 0:
        raise RenderError("render did not produce an output file")
    return output


def render_project_file(manifest_path: str | Path, output_path: str | Path) -> Path:
    with Path(manifest_path).open("r", encoding="utf-8") as file:
        manifest = json.load(file)
    return render_manifest_to_mp4(manifest, output_path)

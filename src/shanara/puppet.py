"""A simple 2D puppet renderer for Shanara scenes.

This is intentionally a 2D fallback used for local previews and tests. It is
not a 3D renderer and does not claim to provide 3D character animation.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    from PIL import Image, ImageDraw
except Exception:  # pragma: no cover - optional dependency
    Image = None
    ImageDraw = None


def _mouth_openness(visemes: list[dict[str, Any]], time_ms: float) -> float:
    if not visemes:
        return 0.0
    nearest = min(visemes, key=lambda item: abs(item.get("timeMs", 0) - time_ms))
    level = nearest.get("level", 0.0)
    try:
        return max(0.0, min(1.0, float(level)))
    except (TypeError, ValueError):
        return 0.0


def render_scene_frames(
    scene: dict[str, Any],
    width: int,
    height: int,
    fps: int,
    duration: float,
    visemes: list[dict[str, Any]] | None = None,
    output_dir: Path | None = None,
    background_image: str | None = None,
) -> list[Path]:
    if Image is None or ImageDraw is None:
        raise RuntimeError("Pillow is required for the 2D puppet renderer")

    visemes = visemes or []
    frame_count = max(1, int(duration * fps))
    output_dir = output_dir or Path(".")
    output_dir.mkdir(parents=True, exist_ok=True)

    title = str(scene.get("title") or scene.get("name") or "Scene")
    dialogue = scene.get("dialogue")
    if not isinstance(dialogue, str):
        text_tracks = scene.get("textTracks")
        if isinstance(text_tracks, list) and text_tracks and isinstance(text_tracks[0], dict):
            dialogue = text_tracks[0].get("text")
    dialogue = dialogue if isinstance(dialogue, str) else ""
    action = str(scene.get("action") or "idle")
    waviness = 0.0

    frames: list[Path] = []
    for frame_index in range(frame_count):
        time_ms = frame_index / fps * 1000.0
        openness = _mouth_openness(visemes, time_ms)
        if background_image:
            try:
                image = Image.open(background_image).convert("RGB").resize((width, height))
            except Exception:
                image = Image.new("RGB", (width, height), (30, 41, 59))
                draw = ImageDraw.Draw(image)
                for y in range(0, height, 40):
                    shade = 30 + (y // 40) * 2
                    draw.rectangle((0, y, width, y + 40), fill=(shade, shade + 10, shade + 20))
        else:
            image = Image.new("RGB", (width, height), (30, 41, 59))
            draw = ImageDraw.Draw(image)
            for y in range(0, height, 40):
                shade = 30 + (y // 40) * 2
                draw.rectangle((0, y, width, y + 40), fill=(shade, shade + 10, shade + 20))
        if 'draw' not in locals():
            draw = ImageDraw.Draw(image)

        cx = width // 2
        base_y = int(height * 0.62)
        bob = int(6 * (1 + (frame_index % 20) / 20.0)) if "dance" in action.lower() else 0
        cy = base_y - bob

        # Body
        draw.ellipse((cx - 45, cy - 30, cx + 45, cy + 90), fill=(99, 102, 241))
        # Head
        draw.ellipse((cx - 55, cy - 150, cx + 55, cy - 40), fill=(253, 230, 138))
        # Eyes
        blink = (frame_index % 45) in (0, 1)
        eye_height = 2 if blink else 12
        draw.ellipse((cx - 28, cy - 115, cx - 8, cy - 115 + eye_height), fill=(17, 24, 39))
        draw.ellipse((cx + 8, cy - 115, cx + 28, cy - 115 + eye_height), fill=(17, 24, 39))
        # Mouth
        mouth_height = int(4 + openness * 22)
        draw.ellipse((cx - 14, cy - 88, cx + 14, cy - 88 + mouth_height), fill=(127, 29, 29))

        # Arms
        arm_y = cy - 10
        if "wave" in action.lower():
            draw.line((cx - 45, arm_y, cx - 95, arm_y - 40), fill=(253, 230, 138), width=12)
        elif "dance" in action.lower():
            draw.line((cx - 45, arm_y, cx - 90, arm_y - 20), fill=(253, 230, 138), width=12)
            draw.line((cx + 45, arm_y, cx + 90, arm_y - 20), fill=(253, 230, 138), width=12)
        else:
            draw.line((cx - 45, arm_y, cx - 80, arm_y + 40), fill=(253, 230, 138), width=12)
            draw.line((cx + 45, arm_y, cx + 80, arm_y + 40), fill=(253, 230, 138), width=12)

        # Legs
        draw.line((cx - 20, cy + 90, cx - 35, cy + 160), fill=(30, 64, 175), width=14)
        draw.line((cx + 20, cy + 90, cx + 35, cy + 160), fill=(30, 64, 175), width=14)

        # Text
        draw.text((40, 40), title, fill=(255, 255, 255))
        if dialogue:
            draw.text((40, height - 80), dialogue[:120], fill=(250, 204, 21))

        frame_path = output_dir / f"frame_{frame_index:04d}.png"
        image.save(frame_path)
        frames.append(frame_path)

    return frames

PUPPET_AVAILABLE = Image is not None

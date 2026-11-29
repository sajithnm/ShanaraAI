"""A 2D puppet renderer for Shanara scenes.

This is intentionally a lightweight 2D fallback used for local previews and
tests. It is not a 3D renderer and does not claim to provide 3D character
animation.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

try:
    from PIL import Image, ImageDraw
except Exception:  # pragma: no cover - optional dependency
    Image = None
    ImageDraw = None


def _hex_to_rgb(value, default):
    if not isinstance(value, str) or not value.startswith("#") or len(value) not in (4, 7):
        return default
    value = value.lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    try:
        return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return default


def _mouth_openness(visemes, time_ms):
    if not visemes:
        return 0.0
    nearest = min(visemes, key=lambda item: abs(item.get("timeMs", 0) - time_ms))
    level = nearest.get("level", 0.0)
    try:
        return max(0.0, min(1.0, float(level)))
    except (TypeError, ValueError):
        return 0.0


def render_scene_frames(
    scene,
    width,
    height,
    fps,
    duration,
    visemes=None,
    output_dir=None,
    background_image=None,
    character=None,
):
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

    action = str(scene.get("action") or "idle").lower()
    expression = str(scene.get("expression") or "neutral").lower()

    character = character if isinstance(character, dict) else {}
    skin = _hex_to_rgb(character.get("skinColor"), (253, 230, 138))
    shirt = _hex_to_rgb(character.get("shirtColor"), (99, 102, 241))
    pants = _hex_to_rgb(character.get("pantsColor"), (30, 64, 175))
    eye = _hex_to_rgb(character.get("eyeColor"), (17, 24, 39))
    mouth_color = _hex_to_rgb(character.get("mouthColor"), (127, 29, 29))

    frames = []
    for frame_index in range(frame_count):
        time_ms = frame_index / fps * 1000.0
        openness = _mouth_openness(visemes, time_ms)
        phase = frame_index / max(1, frame_count - 1)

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
        draw = ImageDraw.Draw(image)

        # Horizontal movement for walk/run.
        if "walk" in action:
            cx = int(width * (0.2 + 0.6 * phase))
        elif "run" in action:
            cx = int(width * (0.15 + 0.7 * phase))
        elif "jump" in action:
            cx = width // 2
        else:
            cx = width // 2

        # Vertical bob / jump.
        if "jump" in action:
            jump = int(120 * math.sin(phase * math.pi))
            cy = int(height * 0.62) - jump
        elif "dance" in action:
            cy = int(height * 0.62) - int(12 * math.sin(frame_index * 0.35))
        elif "sit" in action:
            cy = int(height * 0.72)
        else:
            cy = int(height * 0.62) - int(4 * math.sin(frame_index * 0.12))

        # Blink.
        blink = (frame_index % 45) in (0, 1)
        eye_height = 2 if blink else 12

        # Eye movement.
        look_x = int(4 * math.sin(frame_index * 0.07))

        # Draw body.
        draw.ellipse((cx - 45, cy - 30, cx + 45, cy + 90), fill=shirt)
        draw.ellipse((cx - 55, cy - 150, cx + 55, cy - 40), fill=skin)

        # Eyes with movement.
        draw.ellipse((cx - 28 + look_x, cy - 115, cx - 8 + look_x, cy - 115 + eye_height), fill=eye)
        draw.ellipse((cx + 8 + look_x, cy - 115, cx + 28 + look_x, cy - 115 + eye_height), fill=eye)

        # Eyebrows based on expression.
        if expression in ("sad",):
            draw.line((cx - 30, cy - 125, cx - 5, cy - 118), fill=eye, width=3)
            draw.line((cx + 5, cy - 118, cx + 30, cy - 125), fill=eye, width=3)
        elif expression in ("surprised", "excited"):
            draw.line((cx - 30, cy - 132, cx - 5, cy - 128), fill=eye, width=3)
            draw.line((cx + 5, cy - 128, cx + 30, cy - 132), fill=eye, width=3)
        else:
            draw.line((cx - 30, cy - 128, cx - 5, cy - 132), fill=eye, width=3)
            draw.line((cx + 5, cy - 132, cx + 30, cy - 128), fill=eye, width=3)

        # Mouth based on expression and speech.
        if expression in ("happy", "excited"):
            draw.arc((cx - 16, cy - 92, cx + 16, cy - 70), 0, 180, fill=mouth_color, width=4)
        elif expression in ("sad",):
            draw.arc((cx - 16, cy - 78, cx + 16, cy - 56), 180, 360, fill=mouth_color, width=4)
        elif expression in ("surprised",):
            mouth_height = 18
            draw.ellipse((cx - 10, cy - 90, cx + 10, cy - 90 + mouth_height), fill=mouth_color)
        else:
            mouth_height = int(4 + openness * 22)
            draw.ellipse((cx - 14, cy - 88, cx + 14, cy - 88 + mouth_height), fill=mouth_color)

        # Arms.
        arm_y = cy - 10
        if "wave" in action:
            wave_offset = int(18 * math.sin(frame_index * 0.4))
            draw.line((cx - 45, arm_y, cx - 95, arm_y - 40 + wave_offset), fill=skin, width=12)
            draw.line((cx + 45, arm_y, cx + 80, arm_y + 40), fill=skin, width=12)
        elif "point" in action:
            draw.line((cx + 45, arm_y, cx + 110, arm_y - 10), fill=skin, width=12)
            draw.line((cx - 45, arm_y, cx - 80, arm_y + 40), fill=skin, width=12)
        elif "dance" in action:
            draw.line((cx - 45, arm_y, cx - 90, arm_y - 20 + int(10 * math.sin(frame_index * 0.3))), fill=skin, width=12)
            draw.line((cx + 45, arm_y, cx + 90, arm_y - 20 - int(10 * math.sin(frame_index * 0.3))), fill=skin, width=12)
        elif "walk" in action or "run" in action:
            draw.line((cx - 45, arm_y, cx - 70, arm_y + 30 + int(10 * math.sin(frame_index * 0.5))), fill=skin, width=12)
            draw.line((cx + 45, arm_y, cx + 70, arm_y - 10 - int(10 * math.sin(frame_index * 0.5))), fill=skin, width=12)
        else:
            draw.line((cx - 45, arm_y, cx - 80, arm_y + 40), fill=skin, width=12)
            draw.line((cx + 45, arm_y, cx + 80, arm_y + 40), fill=skin, width=12)

        # Legs.
        if "sit" in action:
            draw.line((cx - 20, cy + 90, cx - 55, cy + 120), fill=pants, width=14)
            draw.line((cx + 20, cy + 90, cx + 55, cy + 120), fill=pants, width=14)
        elif "walk" in action or "run" in action:
            draw.line((cx - 20, cy + 90, cx - 35 + int(8 * math.sin(frame_index * 0.5)), cy + 160), fill=pants, width=14)
            draw.line((cx + 20, cy + 90, cx + 35 - int(8 * math.sin(frame_index * 0.5)), cy + 160), fill=pants, width=14)
        else:
            draw.line((cx - 20, cy + 90, cx - 35, cy + 160), fill=pants, width=14)
            draw.line((cx + 20, cy + 90, cx + 35, cy + 160), fill=pants, width=14)

        # Text.
        draw.text((40, 40), title, fill=(255, 255, 255))
        if dialogue:
            draw.text((40, height - 80), dialogue[:120], fill=(250, 204, 21))

        frame_path = output_dir / f"frame_{frame_index:04d}.png"
        image.save(frame_path)
        frames.append(frame_path)

    return frames


PUPPET_AVAILABLE = Image is not None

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
    hair_color = _hex_to_rgb(character.get("hairColor"), (120, 53, 15))
    shoe_color = _hex_to_rgb(character.get("shoeColor"), (17, 24, 39))
    accent_color = _hex_to_rgb(character.get("accentColor"), (245, 158, 11))
    body_type = str(character.get("bodyType") or "average").lower()
    face_shape = str(character.get("faceShape") or "round").lower()
    hair_style = str(character.get("hairStyle") or "short").lower()
    eye_style = str(character.get("eyeStyle") or "round").lower()
    clothing_style = str(character.get("clothingStyle") or "casual").lower()
    accessory = str(character.get("accessory") or "none").lower()
    char_type = str(character.get("type") or "child").lower()
    child = char_type == "child"

    # Load the background once per scene instead of reopening/resizing it for
    # every frame. This is the main render-time bottleneck.
    if background_image:
        try:
            _background = Image.open(background_image).convert("RGB").resize((width, height))
        except Exception:
            _background = None
    else:
        _background = None

    frames = []
    for frame_index in range(frame_count):
        time_ms = frame_index / fps * 1000.0
        openness = _mouth_openness(visemes, time_ms)
        phase = frame_index / max(1, frame_count - 1)

        if _background is not None:
            image = _background.copy()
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

        # Body width based on type/shape.
        body_width = 45
        if body_type == "slim":
            body_width = 38
        elif body_type == "chubby":
            body_width = 55
        if child:
            body_width -= 4
        head_radius = 52 if child else 48
        if body_type == "chubby":
            head_radius += 4
        if body_type == "slim":
            head_radius -= 2

        # Clothing shape.
        if clothing_style == "dress":
            draw.polygon([(cx, cy - 30), (cx - body_width - 8, cy + 90), (cx + body_width + 8, cy + 90)], fill=shirt)
        else:
            draw.ellipse((cx - body_width, cy - 30, cx + body_width, cy + 90), fill=shirt)
        if clothing_style == "uniform":
            draw.line((cx, cy - 20, cx, cy + 70), fill=accent_color, width=4)
            draw.ellipse((cx - 8, cy - 28, cx + 8, cy - 10), fill=accent_color)
        if clothing_style == "pajamas":
            for yy in range(cy - 10, cy + 80, 18):
                draw.line((cx - body_width + 4, yy, cx + body_width - 4, yy), fill=accent_color, width=2)

        # Head shape.
        if face_shape == "square":
            draw.rectangle((cx - head_radius, cy - 150, cx + head_radius, cy - 150 + head_radius * 2), fill=skin)
        elif face_shape == "oval":
            draw.ellipse((cx - int(head_radius * 0.85), cy - 155, cx + int(head_radius * 0.85), cy - 155 + int(head_radius * 2.1)), fill=skin)
        else:
            draw.ellipse((cx - head_radius, cy - 150, cx + head_radius, cy - 40), fill=skin)

        # Hair.
        if hair_style != "bald":
            if hair_style == "long":
                draw.ellipse((cx - head_radius - 4, cy - 165, cx + head_radius + 4, cy - 20), fill=hair_color)
                draw.ellipse((cx - head_radius + 6, cy - 145, cx + head_radius - 6, cy - 45), fill=skin)
            elif hair_style == "curly":
                for i in range(8):
                    dx = cx - head_radius + (i * (head_radius * 2 // 7))
                    dy = cy - 150 - (8 if i % 2 == 0 else 0)
                    draw.ellipse((dx, dy, dx + 24, dy + 24), fill=hair_color)
                draw.arc((cx - head_radius - 4, cy - 165, cx + head_radius + 4, cy - 40), 180, 360, fill=hair_color, width=14)
            elif hair_style == "pigtails":
                draw.arc((cx - head_radius - 4, cy - 165, cx + head_radius + 4, cy - 40), 180, 360, fill=hair_color, width=14)
                draw.ellipse((cx - head_radius - 22, cy - 120, cx - head_radius + 8, cy - 80), fill=hair_color)
                draw.ellipse((cx + head_radius - 8, cy - 120, cx + head_radius + 22, cy - 80), fill=hair_color)
            elif hair_style == "ponytail":
                draw.arc((cx - head_radius - 4, cy - 165, cx + head_radius + 4, cy - 40), 180, 360, fill=hair_color, width=14)
                draw.ellipse((cx - 10, cy - 100, cx + 10, cy - 40), fill=hair_color)
            else:
                draw.arc((cx - head_radius - 4, cy - 165, cx + head_radius + 4, cy - 40), 180, 360, fill=hair_color, width=14)

        # Eyes with movement.
        eye_size = 12
        if eye_style == "large":
            eye_size = 16
        elif eye_style == "almond":
            eye_size = 10
        elif eye_style == "sleepy":
            eye_size = 11
        left_eye_x = cx - 18 + look_x
        right_eye_x = cx + 18 + look_x
        eye_y = cy - 112
        if eye_style == "almond":
            draw.ellipse((left_eye_x - eye_size, eye_y - eye_size // 2, left_eye_x + eye_size, eye_y + eye_size // 2), fill=(255, 255, 255))
            draw.ellipse((right_eye_x - eye_size, eye_y - eye_size // 2, right_eye_x + eye_size, eye_y + eye_size // 2), fill=(255, 255, 255))
        else:
            draw.ellipse((left_eye_x - eye_size, eye_y - eye_size, left_eye_x + eye_size, eye_y + eye_size), fill=(255, 255, 255))
            draw.ellipse((right_eye_x - eye_size, eye_y - eye_size, right_eye_x + eye_size, eye_y + eye_size), fill=(255, 255, 255))
        iris = eye_size - 3 if eye_style != "large" else eye_size - 4
        if not blink:
            draw.ellipse((left_eye_x - iris // 2, eye_y - iris // 2, left_eye_x + iris // 2, eye_y + iris // 2), fill=eye)
            draw.ellipse((right_eye_x - iris // 2, eye_y - iris // 2, right_eye_x + iris // 2, eye_y + iris // 2), fill=eye)
        if eye_style == "sleepy":
            draw.line((left_eye_x - eye_size, eye_y - eye_size // 2, left_eye_x + eye_size, eye_y - eye_size // 2), fill=skin, width=4)
            draw.line((right_eye_x - eye_size, eye_y - eye_size // 2, right_eye_x + eye_size, eye_y - eye_size // 2), fill=skin, width=4)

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

        # Accessory.
        if accessory == "bow":
            draw.ellipse((cx - 28, cy - 175, cx - 8, cy - 155), fill=accent_color)
            draw.ellipse((cx + 8, cy - 175, cx + 28, cy - 155), fill=accent_color)
        elif accessory == "hat":
            draw.rectangle((cx - head_radius - 4, cy - 185, cx + head_radius + 4, cy - 155), fill=accent_color)
        elif accessory == "glasses":
            draw.ellipse((cx - 28, cy - 120, cx - 4, cy - 96), outline=accent_color, width=3)
            draw.ellipse((cx + 4, cy - 120, cx + 28, cy - 96), outline=accent_color, width=3)
            draw.line((cx - 4, cy - 108, cx + 4, cy - 108), fill=accent_color, width=3)
        elif accessory == "ribbon":
            draw.polygon([(cx, cy - 170), (cx - 18, cy - 150), (cx + 18, cy - 150)], fill=accent_color)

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

        # Shoes.
        draw.ellipse((cx - 45, cy + 150, cx - 15, cy + 175), fill=shoe_color)
        draw.ellipse((cx + 15, cy + 150, cx + 45, cy + 175), fill=shoe_color)

        # Text.
        draw.text((40, 40), title, fill=(255, 255, 255))
        if dialogue and scene.get("subtitlesEnabled", True):
            draw.text((40, height - 80), dialogue[:120], fill=(250, 204, 21))

        frame_path = output_dir / f"frame_{frame_index:04d}.png"
        image.save(frame_path)
        frames.append(frame_path)

    return frames


PUPPET_AVAILABLE = Image is not None

"""Free procedural background generation for Shanara scenes.

This module creates deterministic, colorful 2D backgrounds from a text prompt.
It is not an AI image generator and does not claim to produce 3D artwork.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except Exception:  # pragma: no cover - optional dependency
    Image = None
    ImageDraw = None


class BackgroundError(RuntimeError):
    pass


_PALETTE = [
    ((135, 206, 235), (255, 228, 181)),
    ((144, 238, 144), (255, 250, 205)),
    ((255, 182, 193), (255, 240, 245)),
    ((173, 216, 230), (240, 248, 255)),
    ((255, 218, 185), (255, 245, 238)),
]


def _seed(prompt: str) -> int:
    return int(hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:8], 16)


def generate_background(prompt: str, width: int, height: int, output_path: str | Path) -> Path:
    if Image is None or ImageDraw is None:
        raise BackgroundError("Pillow is required for background generation")
    if not isinstance(prompt, str):
        prompt = str(prompt)
    prompt = prompt.strip() or "colorful preschool scene"
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    seed = _seed(prompt)
    palette = _PALETTE[seed % len(_PALETTE)]
    top_color, bottom_color = palette

    image = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(image)
    for y in range(height):
        ratio = y / max(1, height - 1)
        color = tuple(int(top_color[i] * (1 - ratio) + bottom_color[i] * ratio) for i in range(3))
        draw.line((0, y, width, y), fill=color)

    # Add simple cartoon scenery based on prompt keywords.
    lowered = prompt.lower()
    sun_x = width // 8 + (seed % (width // 4))
    sun_y = height // 8
    draw.ellipse((sun_x - 40, sun_y - 40, sun_x + 40, sun_y + 40), fill=(255, 215, 0))
    for i in range(5):
        rx = (seed * (i + 3)) % width
        ry = height // 2 + (seed * (i + 7)) % (height // 3)
        r = 20 + (seed * (i + 11)) % 40
        draw.ellipse((rx - r, ry - r, rx + r, ry + r), fill=(255, 255, 255, 128) if False else (255, 240, 245))

    if "forest" in lowered or "tree" in lowered:
        for i in range(4):
            tx = 120 + i * (width // 5)
            ty = height // 2
            draw.rectangle((tx - 15, ty, tx + 15, height), fill=(101, 67, 33))
            draw.ellipse((tx - 60, ty - 120, tx + 60, ty + 20), fill=(34, 139, 34))

    if "castle" in lowered or "magic" in lowered:
        cx = width * 3 // 4
        cy = height // 2
        draw.rectangle((cx - 80, cy, cx + 80, height), fill=(180, 180, 200))
        draw.polygon([(cx - 90, cy), (cx, cy - 90), (cx + 90, cy)], fill=(220, 20, 60))

    if "rainbow" in lowered:
        colors = [(255, 0, 0), (255, 165, 0), (255, 255, 0), (0, 128, 0), (0, 0, 255), (75, 0, 130), (238, 130, 238)]
        for i, color in enumerate(colors):
            draw.arc((width // 4 - i * 10, height // 3 - i * 10, width * 3 // 4 + i * 10, height * 5 // 6 + i * 10), 180, 360, fill=color, width=8)

    image.save(output)
    return output


class BackgroundLibraryError(ValueError):
    pass


class BackgroundLibraryStore:
    def __init__(self, root="background_library"):
        self.root = Path(root)

    def _safe_id(self, background_id):
        import re
        if not isinstance(background_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", background_id):
            raise BackgroundLibraryError("invalid background id")
        return background_id

    def _path(self, background_id):
        return self.root / f"{self._safe_id(background_id)}.png"

    def list_ids(self):
        if not self.root.exists():
            return []
        return sorted(p.stem for p in self.root.glob("*.png"))

    def save(self, background_id, image_path):
        background_id = self._safe_id(background_id)
        source = Path(image_path)
        if not source.is_file():
            raise BackgroundLibraryError("background image not found")
        self.root.mkdir(parents=True, exist_ok=True)
        import shutil
        shutil.copyfile(source, self._path(background_id))
        return background_id

    def get(self, background_id):
        path = self._path(background_id)
        if not path.is_file():
            raise FileNotFoundError(f"background not found: {background_id}")
        return path

    def delete(self, background_id):
        path = self._path(background_id)
        if not path.is_file():
            raise FileNotFoundError(f"background not found: {background_id}")
        path.unlink()

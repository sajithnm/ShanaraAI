"""Free local text-to-speech helpers using espeak-ng."""

from __future__ import annotations

import subprocess
from pathlib import Path


class TTSError(RuntimeError):
    """Raised when speech synthesis fails."""


def synthesize_speech(text: str, output_path: str | Path, voice: str = "en", speed: int = 175) -> Path:
    if not isinstance(text, str) or not text.strip():
        raise TTSError("text must be a non-empty string")
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    completed = subprocess.run(
        ["espeak-ng", "-v", voice, "-s", str(speed), "-w", str(output), text.strip()],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        timeout=120,
    )
    if completed.returncode != 0 or not output.is_file() or output.stat().st_size == 0:
        raise TTSError(completed.stderr.strip() or "espeak-ng failed")
    return output

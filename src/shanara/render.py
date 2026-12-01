"""Local render helpers for Shanara AI Studio.

The default renderer produces a real MP4 from a manifest. It uses a 2D puppet
for character visualization; this is not a 3D renderer. Heavy 3D/AI rendering
is expected to run on an optional local PC worker.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

try:
    from .puppet import render_scene_frames as _render_scene_frames, PUPPET_AVAILABLE as _PUPPET_AVAILABLE
except Exception:
    _render_scene_frames = None
    _PUPPET_AVAILABLE = False
from .tts import synthesize_speech
from .backgrounds import generate_background


class RenderError(RuntimeError):
    pass


_RESOLUTIONS = {
    ("720p", "16:9"): (1280, 720),
    ("720p", "9:16"): (720, 1280),
    ("720p", "1:1"): (720, 720),
    ("1080p", "16:9"): (1920, 1080),
    ("1080p", "9:16"): (1080, 1920),
    ("1080p", "1:1"): (1080, 1080),
}

_SCENE_COLORS = ["#1f2937", "#111827", "#0f172a", "#1e293b", "#312e81"]


def _dimensions(manifest):
    settings = manifest.get("settings", {}) if isinstance(manifest, dict) else {}
    resolution = settings.get("resolution", "720p")
    aspect_ratio = settings.get("aspectRatio", "16:9")
    return _RESOLUTIONS.get((resolution, aspect_ratio), (1280, 720))


def _run_ffmpeg(args):
    completed = subprocess.run(
        ["ffmpeg", "-y", *args],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        timeout=600,
    )
    if completed.returncode != 0:
        raise RenderError(completed.stderr.strip() or "ffmpeg failed")


def _resolve_asset_path(asset_root, uri):
    if not uri or str(uri).startswith(("http://", "https://")):
        return None
    path = Path(uri)
    if not path.is_absolute() and asset_root is not None:
        path = Path(asset_root) / path
    return path if path.is_file() else None


def _collect_scene_audio(scene, assets, asset_root, temp, index):
    audio_files = []
    audio_tracks = scene.get("audioTracks")
    if isinstance(audio_tracks, list):
        for track in audio_tracks:
            if not isinstance(track, dict):
                continue
            asset = assets.get(track.get("assetId"))
            if not isinstance(asset, dict):
                continue
            path = _resolve_asset_path(asset_root, str(asset.get("uri", "")))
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
        voice, speed = _voice_for_scene(scene)
        try:
            synthesize_speech(dialogue, tts_path, voice=voice, speed=speed)
            audio_files.append(tts_path)
        except Exception:
            pass

    # Optional procedural ambient music (free, local) mixed at low level.
    music_volume = 1.0
    if isinstance(scene, dict):
        try:
            music_volume = float(scene.get("musicVolume", 1.0))
        except (TypeError, ValueError):
            music_volume = 1.0
    if music_volume > 0:
        music_path = temp / f"music_{index}.wav"
        try:
            generate_ambient_music(duration, music_path, volume=music_volume)
            audio_files.append(music_path)
        except Exception:
            pass

    return audio_files, dialogue


def _voice_for_scene(scene):
    if not isinstance(scene, dict):
        return "en", 150
    if isinstance(scene.get("voiceProfile"), dict):
        profile = scene["voiceProfile"]
        voice = profile.get("voice")
        speed = profile.get("speed")
        if isinstance(voice, str) and voice.strip():
            lowered = voice.strip().lower()
            if lowered == "character":
                pass
            elif lowered == "narrator":
                return "en", int(speed) if isinstance(speed, (int, float, str)) and str(speed).isdigit() else 150
            elif lowered == "child":
                return "en+f3", 185
            elif lowered == "lady":
                return "en+f2", 165
            else:
                try:
                    return voice, int(speed) if speed is not None else 175
                except (TypeError, ValueError):
                    return voice, 175
    if scene.get("isNarration"):
        return "en", 150
    character = scene.get("characterProfile")
    if not isinstance(character, dict):
        return "en", 150
    voice_profile = character.get("voiceProfile")
    if isinstance(voice_profile, dict):
        voice = voice_profile.get("voice")
        speed = voice_profile.get("speed")
        if isinstance(voice, str) and voice.strip():
            try:
                return voice, int(speed) if speed is not None else 175
            except (TypeError, ValueError):
                return voice, 175
    character_type = str(character.get("type") or "").lower()
    if character_type == "child":
        return "en+f3", 185
    if character_type in ("lady", "adult"):
        return "en+f2", 165
    if character_type == "man":
        return "en+m3", 160
    return "en", 175


def generate_ambient_music(duration, output_path, volume=1.0):
    import math, struct, wave

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    frame_rate = 22050
    frame_count = max(1, int(duration * frame_rate))
    amplitude = max(0.0, min(1.0, float(volume))) * 0.08
    with wave.open(str(output), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(frame_rate)
        for i in range(frame_count):
            t = i / frame_rate
            # Simple quiet ambient chord.
            value = amplitude * (
                math.sin(2 * math.pi * 220 * t)
                + 0.5 * math.sin(2 * math.pi * 330 * t)
                + 0.25 * math.sin(2 * math.pi * 440 * t)
            )
            sample = int(max(-1.0, min(1.0, value)) * 32767)
            wav.writeframes(struct.pack("<h", sample))
    return output



def _mix_scene_audio(audio_files, duration, output):
    if not audio_files:
        _run_ffmpeg([
            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
            "-t", f"{duration:.3f}", "-ar", "48000", "-ac", "2", str(output),
        ])
        return
    if len(audio_files) == 1:
        _run_ffmpeg([
            "-i", str(audio_files[0]),
            "-af", f"apad=whole_dur={duration:.3f}",
            "-t", f"{duration:.3f}", "-ar", "48000", "-ac", "2", str(output),
        ])
        return
    args = []
    for audio_file in audio_files:
        args.extend(["-i", str(audio_file)])
    filter_complex = (
        "".join(f"[{i}:a]" for i in range(len(audio_files)))
        + f"amix=inputs={len(audio_files)}:duration=longest:dropout_transition=2,"
        + f"apad=whole_dur={duration:.3f}[aout]"
    )
    args.extend([
        "-filter_complex", filter_complex,
        "-map", "[aout]",
        "-t", f"{duration:.3f}", "-ar", "48000", "-ac", "2", str(output),
    ])
    _run_ffmpeg(args)



def _render_segment_ffmpeg(temp, index, scene, width, height, fps, duration, text, subtitle):
    color = "#1f2937"
    text_file = temp / f"scene_{index}.txt"
    text_file.write_text(text, encoding="utf-8")
    subtitle_file = temp / f"subtitle_{index}.txt"
    subtitle_file.write_text(str(subtitle), encoding="utf-8")
    segment = temp / f"segment_{index}.mp4"
    filters = [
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
            "-f", "lavfi", "-i", f"color=c={color}:s={width}x{height}:r={fps}:d={duration:.3f}",
            "-vf", ",".join(filters),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
            "-pix_fmt", "yuv420p", "-t", f"{duration:.3f}", str(segment),
        ]
    )
    return segment


def render_manifest_to_mp4(
    manifest,
    output_path,
    asset_root=None,
    is_cancelled=None,
    cache_root=None,
    force_scene_ids=None,
    project_id=None,
):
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

    assets = {a.get("id"): a for a in manifest.get("assets", []) if isinstance(a, dict)}

    if cache_root is None:
        cache_root = Path("render_cache")
    cache_dir = (Path(cache_root) / str(project_id or manifest.get("projectId") or "default")).resolve()
    cache_dir.mkdir(parents=True, exist_ok=True)
    force_ids = set(force_scene_ids or [])
    thumbnail_entries = []

    with tempfile.TemporaryDirectory(prefix="shanara-render-") as temp_dir:
        temp = Path(temp_dir)
        segment_paths = []
        scene_audio_paths = []

        for index, scene in enumerate(scenes):
            if callable(is_cancelled) and is_cancelled():
                raise RenderError("render cancelled by client")
            if not isinstance(scene, dict):
                raise RenderError(f"scene {index} must be an object")
            duration_ms = scene.get("durationMs", 5000)
            if not isinstance(duration_ms, int) or duration_ms <= 0:
                duration_ms = 5000
            duration = duration_ms / 1000.0

            scene_id = scene.get("id") if isinstance(scene, dict) else None
            scene_cache_key = hashlib.sha256(
                (json.dumps(scene, sort_keys=True, default=str) + f"|{width}|{height}|{fps}").encode("utf-8")
            ).hexdigest()[:24]
            cached_segment = cache_dir / f"scene_{index}_{scene_cache_key}.mp4"
            cached_thumbnail = cache_dir / f"scene_{index}_{scene_cache_key}.png"
            forced = scene_id in force_ids
            if forced:
                cached_segment.unlink(missing_ok=True)
                cached_thumbnail.unlink(missing_ok=True)

            if cached_segment.is_file() and not forced:
                segment_paths.append(cached_segment)
                scene_audio = temp / f"scene_audio_{index}.wav"
                _mix_scene_audio([], duration, scene_audio)
                scene_audio_paths.append(scene_audio)
                thumbnail_entries.append({"sceneId": scene_id, "file": cached_thumbnail.name if cached_thumbnail.is_file() else None})
                continue

            audio_files, dialogue = _collect_scene_audio(scene, assets, root, temp, index)

            visemes = []
            if audio_files:
                try:
                    visemes = analyze_audio_visemes(audio_files[0])
                except Exception:
                    visemes = []

            character = scene.get("characterProfile")
            if not isinstance(character, dict):
                character_id = scene.get("characterId")
                if not isinstance(character_id, str):
                    character_id = scene.get("character")
                if isinstance(character_id, str):
                    for candidate in manifest.get("characters", []):
                        if isinstance(candidate, dict) and candidate.get("id") == character_id:
                            character = candidate
                            break

            # Resolve or generate a background image for this scene.
            background_image = None
            assets_local = assets
            background_asset_id = scene.get("backgroundAssetId")
            if isinstance(background_asset_id, str):
                asset = assets_local.get(background_asset_id)
                if isinstance(asset, dict):
                    background_image = _resolve_asset_path(root, str(asset.get("uri", "")))
            if background_image is None:
                prompt = scene.get("backgroundPrompt")
                if not isinstance(prompt, str) or not prompt.strip():
                    prompt = scene.get("visualDescription")
                if not isinstance(prompt, str) or not prompt.strip():
                    prompt = scene.get("background")
                if not isinstance(prompt, str) or not prompt.strip():
                    prompt = str(scene.get("name") or f"Scene {index + 1}")
                bg_path = temp / f"background_{index}.png"
                try:
                    background_image = generate_background(prompt, width, height, bg_path)
                except Exception:
                    background_image = None

            dialogue = scene.get("dialogue")
            if not isinstance(dialogue, str):
                text_tracks = scene.get("textTracks")
                if isinstance(text_tracks, list) and text_tracks and isinstance(text_tracks[0], dict):
                    dialogue = text_tracks[0].get("text")
            subtitle = dialogue if isinstance(dialogue, str) else str(scene.get("name") or f"Scene {index + 1}")
            text = str(scene.get("name") or f"Scene {index + 1}")

            if not _PUPPET_AVAILABLE:
                raise RenderError("Pillow is required to render characters and backgrounds")
            segment = temp / f"segment_{index}.mp4"
            scene_dir = temp / f"scene_{index}"
            scene_dir.mkdir(parents=True, exist_ok=True)
            _render_scene_frames(scene, width, height, fps, duration, visemes, scene_dir, background_image=str(background_image) if background_image else None, character=character)
            frame_pattern = scene_dir / "frame_%04d.png"
            _run_ffmpeg([
                "-framerate", str(fps),
                "-i", str(frame_pattern),
                "-c:v", "libx264",
                "-preset", "veryfast",
                "-crf", "26",
                "-pix_fmt", "yuv420p",
                "-t", f"{duration:.3f}",
                str(segment),
            ])
            try:
                shutil.copyfile(segment, cached_segment)
            except Exception:
                pass
            first_frame = scene_dir / "frame_0000.png"
            if first_frame.is_file():
                try:
                    shutil.copyfile(first_frame, cached_thumbnail)
                except Exception:
                    pass
            segment_paths.append(cached_segment if cached_segment.is_file() else segment)
            thumbnail_entries.append({"sceneId": scene_id, "file": cached_thumbnail.name if cached_thumbnail.is_file() else None})

            scene_audio = temp / f"scene_audio_{index}.wav"
            _mix_scene_audio(audio_files, duration, scene_audio)
            scene_audio_paths.append(scene_audio)

        try:
            (cache_dir / "thumbnails.json").write_text(json.dumps(thumbnail_entries), encoding="utf-8")
        except Exception:
            pass

        concat_list = temp / "concat.txt"
        concat_list.write_text(
            "".join("file '%s'\n" % path.as_posix() for path in segment_paths),
            encoding="utf-8",
        )
        video_path = temp / "video.mp4"
        _run_ffmpeg([
            "-f", "concat", "-safe", "0",
            "-i", str(concat_list),
            "-c", "copy",
            str(video_path),
        ])

        audio_list = temp / "audio_concat.txt"
        audio_list.write_text(
            "".join("file '%s'\n" % path.as_posix() for path in scene_audio_paths),
            encoding="utf-8",
        )
        final_audio = temp / "final_audio.wav"
        _run_ffmpeg([
            "-f", "concat", "-safe", "0",
            "-i", str(audio_list),
            "-c", "copy",
            str(final_audio),
        ])

        _run_ffmpeg([
            "-i", str(video_path),
            "-i", str(final_audio),
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "128k",
            "-shortest",
            str(output),
        ])

    if not output.is_file() or output.stat().st_size == 0:
        raise RenderError("render did not produce an output file")
    return output


def render_project_file(manifest_path, output_path, asset_root=None):
    with Path(manifest_path).open("r", encoding="utf-8") as file:
        manifest = json.load(file)
    return render_manifest_to_mp4(manifest, output_path, asset_root=asset_root)


def analyze_audio_visemes(audio_path, frame_ms=100):
    import math, struct, wave
    path = Path(audio_path)
    if not path.is_file():
        raise RenderError(f"audio file not found: {path}")
    wav_path = path
    temp_wav = None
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
            visemes = []
            position = 0
            while position < frame_count:
                chunk = wav.readframes(min(frames_per_bucket, frame_count - position))
                if not chunk:
                    break
                if sample_width == 1:
                    samples = [abs(byte - 128) for byte in chunk]
                elif sample_width == 2:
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

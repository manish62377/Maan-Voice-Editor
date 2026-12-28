"""Multi-Character Voice Engine: Bark + Coqui XTTS-v2 + IndicF5 (Colab T4 GPU) + Imported Audio.

All ElevenLabs and FineVoice API dependencies have been removed as requested.
Heavy models (Bark, Coqui XTTS-v2, IndicF5) run on FREE Google Colab T4 GPU
via `colab/multi_voice_bark_coqui_colab.ipynb` — zero phone RAM bloat.
Imported external dialogue clips (MP3/WAV) are supported directly on the timeline.
"""

from __future__ import annotations

import json
import mimetypes
import os
import shutil
import subprocess
import urllib.request
import uuid
from pathlib import Path
from typing import Any

SR = 48000

EQ_PRESETS: dict[str, str] = {
    "crisp_hero": "highpass=f=80,equalizer=f=180:t=q:w=1.1:g=1.5,equalizer=f=3200:t=q:w=1.1:g=2.6",
    "warm_clean": "highpass=f=85,equalizer=f=240:t=q:w=1.0:g=1.8,equalizer=f=4200:t=q:w=1.2:g=1.8",
    "broadcast_deep": (
        "highpass=f=70,equalizer=f=145:t=q:w=1.0:g=3.6,equalizer=f=290:t=q:w=1.2:g=-2.6,"
        "equalizer=f=3400:t=q:w=1.0:g=3.2,highshelf=f=9500:g=2.2"
    ),
    "villain_heavy": (
        "highpass=f=60,equalizer=f=115:t=q:w=0.9:g=5.0,equalizer=f=280:t=q:w=1.1:g=-2.0,"
        "equalizer=f=2600:t=q:w=1.1:g=2.5,acompressor=threshold=-22dB:ratio=4:attack=4:release=60"
    ),
    "kid_bright": "highpass=f=140,equalizer=f=250:t=q:w=1.1:g=-2.5,equalizer=f=3800:t=q:w=1.1:g=3.0,highshelf=f=8000:g=2.0",
    "elder_warm": "highpass=f=85,equalizer=f=210:t=q:w=1.0:g=2.2,lowpass=f=5800",
    "energy_crunchy": (
        "highpass=f=85,equalizer=f=165:t=q:w=1.0:g=2.4,equalizer=f=300:t=q:w=1.2:g=-2.8,"
        "equalizer=f=3800:t=q:w=1.0:g=4.0,acompressor=threshold=-22dB:ratio=4:attack=3:release=50"
    ),
    "bright_pop": "highpass=f=95,equalizer=f=3000:t=q:w=1.1:g=2.8,highshelf=f=7500:g=2.4",
    "robot_fx": "highpass=f=180,lowpass=f=4800,flanger=delay=4:depth=2.5:regen=25:speed=2.4,equalizer=f=1600:t=q:w=1.4:g=4.0",
}


def _multipart_post(
    url: str,
    fields: dict[str, str],
    files: dict[str, Path],
    headers: dict[str, str],
    timeout: int = 180,
) -> bytes:
    boundary = f"----mvs{uuid.uuid4().hex}"
    body = bytearray()
    for k, v in fields.items():
        body.extend(f"--{boundary}\r\n".encode())
        body.extend(f'Content-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode("utf-8"))
    for k, path in files.items():
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        body.extend(f"--{boundary}\r\n".encode())
        body.extend(f'Content-Disposition: form-data; name="{k}"; filename="{path.name}"\r\n'.encode("utf-8"))
        body.extend(f"Content-Type: {ctype}\r\n\r\n".encode())
        body.extend(path.read_bytes())
        body.extend(b"\r\n")
    body.extend(f"--{boundary}--\r\n".encode())

    req_headers = {"Content-Type": f"multipart/form-data; boundary={boundary}", **headers}
    req = urllib.request.Request(url, data=bytes(body), headers=req_headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def check_colab_health(endpoint: str, token: str = "") -> dict[str, Any]:
    url = (endpoint or "").strip().rstrip("/")
    if not url:
        return {"ok": False, "error": "Colab URL is empty"}
    if url.endswith("/tts"):
        url = url[:-4]
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    req = urllib.request.Request(f"{url}/health", headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return {"ok": bool(data.get("ok", True)), "info": data, "base_url": url}
    except Exception as exc:
        return {"ok": False, "error": str(exc), "base_url": url}


import re


def _normalize_bark_tags(text: str) -> str:
    """Map custom bracket combos (e.g. [crying + laughing]) to real Suno Bark tokens."""
    t = text
    replacements = [
        (r"\[\s*crying\s*\+\s*laughing\s*\]", "[sighs] ... [laughter]"),
        (r"\[\s*laughing\s*\+\s*crying\s*\]", "[laughter] ... [sighs]"),
        (r"\[\s*crying\s*\+\s*playing\s*\]", "[sighs] ... [laughs]"),
        (r"\[\s*crying\s*\]", "[sighs] ..."),
        (r"\[\s*kidding\s*\]", "[laughs]"),
        (r"\[\s*playing\s*\]", "[laughs]"),
        (r"\[\s*cough\s*\]", "[clears throat]"),
        (r"\[\s*shock\s*\]", "[gasps]"),
    ]
    for pat, repl in replacements:
        t = re.sub(pat, repl, t, flags=re.IGNORECASE)
    return t


def _call_colab_tts(
    text: str,
    model_name: str,
    language: str,
    ref_audio: Path | None,
    ref_text: str,
    speed: float,
    bark_preset: str,
    endpoint: str,
    token: str,
    out_audio: Path,
) -> None:
    base = endpoint.strip().rstrip("/")
    tts_url = base if base.endswith("/tts") else f"{base}/tts"
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    final_text = _normalize_bark_tags(text) if model_name == "bark" else text
    fields = {
        "text": final_text,
        "model": model_name,
        "language": language,
        "ref_text": ref_text,
        "speed": f"{max(0.7, min(1.8, speed)):.2f}",
        "voice_preset": bark_preset or "v2/hi_speaker_2",
    }
    files: dict[str, Path] = {}
    if ref_audio and ref_audio.exists():
        files["speaker_wav"] = ref_audio
    audio_bytes = _multipart_post(tts_url, fields, files, headers, timeout=240)
    out_audio.write_bytes(audio_bytes)


def _postprocess_voice(
    src: Path,
    dst_wav: Path,
    eq_preset: str,
    fx_chain: list[str],
    pitch_shift_st: float = 0.0,
    volume_pct: int = 0,
) -> None:
    filters: list[str] = ["aresample=48000"]
    if abs(pitch_shift_st) >= 0.25:
        factor = 2 ** (pitch_shift_st / 12.0)
        tempo = max(0.5, min(2.0, 1.0 / factor))
        filters.append(f"asetrate={int(SR * factor)},aresample={SR},atempo={tempo:.3f}")
    if volume_pct:
        vol_lin = max(0.25, min(2.2, 1.0 + volume_pct / 100.0))
        filters.append(f"volume={vol_lin:.3f}")
    eq = EQ_PRESETS.get(eq_preset, EQ_PRESETS["crisp_hero"])
    if eq:
        filters.append(eq)
    for fx in fx_chain:
        if fx:
            filters.append(fx)
    filters.append("silenceremove=start_periods=1:start_duration=0.04:start_threshold=-46dB")
    filters.append("aresample=48000")
    filters.append("alimiter=limit=0.95")

    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(src),
            "-af", ",".join(filters),
            "-ac", "1", "-ar", str(SR),
            "-c:a", "pcm_s16le",
            str(dst_wav),
        ],
        check=True,
    )


def synthesize_dialogue_segments(
    events: list[dict[str, Any]],
    characters: list[dict[str, Any]],
    work_dir: Path,
    cfg: dict[str, Any],
    root: Path,
    engine_override: str | None = None,
) -> tuple[dict[int, dict[str, Any]], list[str]]:
    """Process every dialogue/imported clip event using Bark, Coqui XTTS-v2, IndicF5, or imported audio."""
    work_dir.mkdir(parents=True, exist_ok=True)
    char_map = {c["id"]: c for c in characters}
    endpoint = (cfg.get("colab_endpoint") or os.environ.get("VOICE_CLONE_ENDPOINT", "")).strip()
    token = (cfg.get("colab_token") or os.environ.get("VOICE_CLONE_API_KEY", "")).strip()
    chosen_engine = (engine_override or cfg.get("default_engine") or "bark").lower()

    results: dict[int, dict[str, Any]] = {}
    warnings: list[str] = []

    for idx, ev in enumerate(events):
        if ev["type"] != "dialogue":
            continue
        char = char_map.get(ev.get("character_id", ""), {})
        wav_path = work_dir / f"line_{idx:03d}.wav"

        # 1) Imported external audio clip (generated manually on any website or recorded)
        imp_rel = str(ev.get("audio_file") or "").strip()
        if imp_rel:
            imp_path = (root / imp_rel).resolve()
            if imp_path.exists():
                pitch_st = max(-7.0, min(8.0, float(ev.get("pitch_hz", 0)) / 8.5))
                _postprocess_voice(
                    imp_path,
                    wav_path,
                    char.get("eq_preset", "crisp_hero"),
                    ev.get("fx_chain", []),
                    pitch_shift_st=pitch_st,
                    volume_pct=int(ev.get("volume_pct", 0)),
                )
                results[idx] = {"wav": wav_path, "engine": "imported_audio"}
                continue
            warnings.append(f"Line {idx + 1}: Imported audio file missing ({imp_rel}).")

        # 2) Colab GPU TTS: Bark / Coqui XTTS-v2 / IndicF5
        if chosen_engine in ("bark", "xtts", "indicf5"):
            if not endpoint:
                warnings.append(
                    f"Line {idx + 1}: Colab GPU not connected. Open Settings → paste Colab URL and tap Connect, or import an audio clip."
                )
                continue
            ref_rel = str(char.get("ref_audio") or "").strip()
            ref_path = (root / ref_rel) if ref_rel else None
            bark_preset = str(char.get("bark_preset") or ("v2/hi_speaker_2" if char.get("language", "hi") == "hi" else "v2/en_speaker_6"))
            try:
                raw_out = work_dir / f"line_{idx:03d}.colab.wav"
                speed = 1.0 + float(ev.get("rate_pct", 0)) / 100.0
                _call_colab_tts(
                    text=ev.get("text", ""),
                    model_name=chosen_engine,
                    language=char.get("language", "hi"),
                    ref_audio=ref_path,
                    ref_text=str(char.get("ref_text") or ""),
                    speed=speed,
                    bark_preset=bark_preset,
                    endpoint=endpoint,
                    token=token,
                    out_audio=raw_out,
                )
                pitch_st = max(-7.0, min(8.0, float(ev.get("pitch_hz", 0)) / 8.5))
                _postprocess_voice(
                    raw_out,
                    wav_path,
                    char.get("eq_preset", "crisp_hero"),
                    ev.get("fx_chain", []),
                    pitch_shift_st=pitch_st,
                    volume_pct=int(ev.get("volume_pct", 0)),
                )
                results[idx] = {"wav": wav_path, "engine": f"colab:{chosen_engine}"}
                continue
            except Exception as exc:
                warnings.append(f"Line {idx + 1}: Colab ({chosen_engine}) failed — {exc}")
                continue

        # 3) Audio-import only mode
        warnings.append(f"Line {idx + 1}: Skipped (no audio file attached and no Colab TTS selected).")

    return results, warnings

"""Precision Timeline Audio Stitcher & Broadcast Mastering Engine.

- Pure-Python sample-accurate 48 kHz PCM stitching (supports overlapping SFX & arbitrary line counts)
- Optional looping BGM with automatic volume ducking (-18 to -24 dB)
- Broadcast FFmpeg mastering: EQ polish, punchy compression, loudnorm (-14 LUFS / -1.5 dBFS TP)
- Measures true integrated loudness (LUFS) via `ffmpeg ebur128`
- Exports both 48 kHz WAV and 192 kbps MP3
"""

from __future__ import annotations

import math
import re
import struct
import subprocess
import wave
from pathlib import Path
from typing import Any

from .sfx_engine import SR, get_sfx_samples


def _read_wav_float(path: Path) -> list[float]:
    with wave.open(str(path), "rb") as wf:
        ch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    vals = struct.unpack(f"<{len(raw) // 2}h", raw)
    if ch == 1:
        return [v / 32768.0 for v in vals]
    return [sum(vals[i : i + ch]) / (ch * 32768.0) for i in range(0, len(vals), ch)]


def _write_wav_float(path: Path, samples: list[float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    peak = max((abs(x) for x in samples), default=0.0)
    scale = (0.95 / peak) if peak > 0.95 else 1.0
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        buf = bytearray(len(samples) * 2)
        for i, s in enumerate(samples):
            v = int(max(-1.0, min(1.0, s * scale)) * 32767)
            struct.pack_into("<h", buf, i * 2, v)
        wf.writeframes(bytes(buf))


def _place(buf: list[float], clip: list[float], offset: int, gain: float = 1.0) -> None:
    end = offset + len(clip)
    if end > len(buf):
        buf.extend([0.0] * (end - len(buf)))
    for i, s in enumerate(clip):
        buf[offset + i] += s * gain


def measure_loudness(audio_path: Path) -> dict[str, Any]:
    proc = subprocess.run(
        ["ffmpeg", "-nostats", "-i", str(audio_path), "-filter_complex", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    txt = proc.stderr or ""
    lufs = None
    lra = None
    tp = None
    m_i = re.findall(r"I:\s*(-?[\d.]+)\s*LUFS", txt)
    m_lra = re.findall(r"LRA:\s*(-?[\d.]+)\s*LU", txt)
    m_tp = re.findall(r"Peak:\s*(-?[\d.]+)\s*dBFS", txt)
    if m_i:
        lufs = float(m_i[-1])
    if m_lra:
        lra = float(m_lra[-1])
    if m_tp:
        tp = float(m_tp[-1])
    return {"integrated_lufs": lufs, "lra_lu": lra, "true_peak_dbfs": tp}


def stitch_and_master(
    events: list[dict[str, Any]],
    tts_results: dict[int, dict[str, Any]],
    root: Path,
    out_wav: Path,
    out_mp3: Path,
    cfg: dict[str, Any],
    bgm_path: Path | None = None,
    min_duration_s: float = 0.0,
) -> dict[str, Any]:
    """Assemble all dialogue lines + inline SFX + pauses + BGM and export mastered WAV & MP3.

    If any event contains explicit `start_ms` (>= 0), it is placed at that exact
    millisecond timestamp (KineMaster multi-track mode). Otherwise sequential flow is used.
    """
    sfx_vol = float(cfg.get("sfx_volume", 0.85))
    default_pause_ms = int(cfg.get("default_pause_ms", 220))
    lufs_target = float(cfg.get("loudness_target_lufs", -14.0))
    tp_target = float(cfg.get("true_peak_db", -1.5))
    lra_target = float(cfg.get("lra_target", 3.5))
    bgm_db = float(cfg.get("bgm_volume_db", -20.0))
    out_sr = int(cfg.get("output_sample_rate", SR))
    if out_sr not in (44100, 48000, 96000):
        out_sr = SR
    mp3_br = str(cfg.get("mp3_bitrate") or "192k")
    if mp3_br not in ("128k", "192k", "256k", "320k"):
        mp3_br = "192k"
    polish = bool(cfg.get("audio_upscale_polish", True))
    polish_fx = (
        ",equalizer=f=160:t=q:w=1.0:g=1.6,equalizer=f=3600:t=q:w=1.0:g=2.4,highshelf=f=10500:g=2.0"
        if polish
        else ""
    )

    voice_track: list[float] = []
    sfx_track: list[float] = []
    timeline: list[dict[str, Any]] = []
    cursor = int(0.08 * SR)  # Tiny crisp lead-in

    for idx, ev in enumerate(events):
        etype = ev["type"]
        explicit_start = ev.get("start_ms")
        has_explicit = explicit_start is not None and str(explicit_start).strip() != "" and float(explicit_start) >= 0

        if etype == "pause":
            dur_ms = int(ev.get("duration_ms", 500))
            start_s = cursor / SR
            cursor += int((dur_ms / 1000.0) * SR)
            timeline.append({
                "type": "pause",
                "label": f"पॉज़ ({dur_ms}ms)",
                "start_s": round(start_s, 3),
                "end_s": round(cursor / SR, 3),
                "duration_s": round(dur_ms / 1000.0, 3),
            })
            continue

        if etype == "sfx":
            samples = get_sfx_samples(root, ev["sfx_id"])
            if not samples:
                continue
            gain = float(ev.get("gain", 0.9)) * sfx_vol
            offset_ms = int(ev.get("offset_ms", 0))
            if has_explicit:
                place_at = max(0, int((float(explicit_start) / 1000.0) * SR) + int((offset_ms / 1000.0) * SR))
            else:
                place_at = max(0, cursor + int((offset_ms / 1000.0) * SR))
            start_s = place_at / SR
            _place(sfx_track, samples, place_at, gain=gain)
            if not has_explicit and offset_ms >= -50:
                advance = int(len(samples) * 0.78) + int(0.06 * SR)
                cursor = max(cursor, place_at + max(int(0.16 * SR), advance))
            timeline.append({
                "type": "sfx",
                "sfx_id": ev["sfx_id"],
                "label": ev.get("raw_name", ev["sfx_id"]),
                "offset_ms": offset_ms,
                "start_s": round(start_s, 3),
                "end_s": round((start_s + len(samples) / SR), 3),
                "duration_s": round(len(samples) / SR, 3),
            })
            continue

        if etype == "dialogue":
            res = tts_results.get(idx)
            if not res:
                continue
            clip = _read_wav_float(res["wav"])
            if not clip:
                continue
            if has_explicit:
                place_at = max(0, int((float(explicit_start) / 1000.0) * SR))
            else:
                place_at = cursor
            start_s = place_at / SR
            _place(voice_track, clip, place_at, gain=1.0)
            end_sample = place_at + len(clip)
            end_s = end_sample / SR
            pause_ms = int(ev.get("pause_after_ms", default_pause_ms))
            cursor = max(cursor, end_sample + int((pause_ms / 1000.0) * SR))
            timeline.append({
                "type": "dialogue",
                "character_id": ev["character_id"],
                "character_name": ev["character_name"],
                "color": ev.get("color", "#00e5d4"),
                "emotions": ev.get("emotion_labels", []),
                "text": ev["text"],
                "engine": res["engine"],
                "start_s": round(start_s, 3),
                "end_s": round(end_s, 3),
                "duration_s": round(len(clip) / SR, 3),
            })

    # Add small tail room so final SFX/reverb decays cleanly (or match imported video length)
    min_samples = int(max(0.0, min_duration_s) * SR)
    total_samples = max(cursor + int(0.25 * SR), len(voice_track), len(sfx_track), min_samples, int(0.5 * SR))
    if len(voice_track) < total_samples:
        voice_track.extend([0.0] * (total_samples - len(voice_track)))
    if len(sfx_track) < total_samples:
        sfx_track.extend([0.0] * (total_samples - len(sfx_track)))

    tmp_dir = out_wav.parent
    tmp_dir.mkdir(parents=True, exist_ok=True)
    raw_voice_wav = tmp_dir / "_mix_voice.wav"
    raw_sfx_wav = tmp_dir / "_mix_sfx.wav"
    _write_wav_float(raw_voice_wav, voice_track)
    _write_wav_float(raw_sfx_wav, sfx_track)

    total_duration_s = round(total_samples / SR, 3)

    # Master chain using FFmpeg
    if bgm_path and bgm_path.exists():
        bgm_linear = 10 ** (bgm_db / 20.0)
        fade_start = max(0.0, total_duration_s - 0.8)
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(raw_voice_wav),
            "-i", str(raw_sfx_wav),
            "-stream_loop", "-1", "-i", str(bgm_path),
            "-filter_complex",
            (
                f"[0:a]highpass=f=78,acompressor=threshold=-20dB:ratio=3.2:attack=5:release=60{polish_fx}[v];"
                f"[1:a]aresample=48000[s];"
                f"[2:a]atrim=0:{total_duration_s:.3f},asetpts=PTS-STARTPTS,"
                f"afade=t=in:st=0:d=0.4,afade=t=out:st={fade_start:.3f}:d=0.8,"
                f"volume={bgm_linear:.4f},aresample=48000[b];"
                f"[v][s][b]amix=inputs=3:duration=first:normalize=0,"
                f"loudnorm=I={lufs_target:.1f}:TP={tp_target:.1f}:LRA={lra_target:.1f},aresample={out_sr}[out]"
            ),
            "-map", "[out]",
            "-ac", "1", "-ar", str(out_sr), "-c:a", "pcm_s16le",
            str(out_wav),
        ]
    else:
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(raw_voice_wav),
            "-i", str(raw_sfx_wav),
            "-filter_complex",
            (
                f"[0:a]highpass=f=78,acompressor=threshold=-20dB:ratio=3.2:attack=5:release=60{polish_fx}[v];"
                f"[1:a]aresample=48000[s];"
                f"[v][s]amix=inputs=2:duration=first:normalize=0,"
                f"loudnorm=I={lufs_target:.1f}:TP={tp_target:.1f}:LRA={lra_target:.1f},aresample={out_sr}[out]"
            ),
            "-map", "[out]",
            "-ac", "1", "-ar", str(out_sr), "-c:a", "pcm_s16le",
            str(out_wav),
        ]
    subprocess.run(cmd, check=True)

    # Encode MP3 (uses selected bitrate up to 320 kbps; MP3 caps SR at 48 kHz)
    mp3_sr = min(out_sr, 48000)
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(out_wav),
            "-c:a", "libmp3lame", "-b:a", mp3_br, "-ar", str(mp3_sr),
            str(out_mp3),
        ],
        check=True,
    )

    loudness = measure_loudness(out_wav)
    return {
        "duration_s": total_duration_s,
        "timeline": timeline,
        "loudness": loudness,
        "wav_path": str(out_wav),
        "mp3_path": str(out_mp3),
    }

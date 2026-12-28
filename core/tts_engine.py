"""Multi-Character Hybrid TTS Engine (Edge-TTS Neural + Colab Voice Cloning).

Features:
  - Batched Edge-TTS synthesis (runs in a SINGLE proot-distro call on Termux, or directly on Colab/Linux)
  - 12 distinct character EQ/formant presets (hero, narrator, villain, kid, elder, robot, etc.)
  - Emotion-specific FFmpeg filters (angry compression, whisper breath, sad tremolo, deep bass)
  - Seamless Google Colab T4 GPU Voice Cloning connector (IndicF5 & XTTS-v2 compatible `/tts` API)
  - Automatic graceful fallback to Edge-TTS if Colab is offline
"""

from __future__ import annotations

import json
import mimetypes
import os
import shutil
import subprocess
import urllib.error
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


def _fmt_pitch(hz: int) -> str:
    v = max(-60, min(60, int(round(hz))))
    return f"{v:+d}Hz"


def _fmt_pct(pct: int) -> str:
    v = max(-50, min(60, int(round(pct))))
    return f"{v:+d}%"


def _has_local_edge_tts() -> bool:
    try:
        import edge_tts  # noqa: F401
        return True
    except ImportError:
        return False


def _run_edge_batch(
    jobs: list[dict[str, Any]],
    work_dir: Path,
    cfg: dict[str, Any],
) -> None:
    """Synthesize multiple Edge-TTS items in one single process invocation with smart retry."""
    if not jobs:
        return

    use_local = _has_local_edge_tts()
    distro = cfg.get("proot_distro", "debian")
    venv_py = cfg.get("proot_venv_python", "/opt/video-venv/bin/python")
    mount = cfg.get("proot_work_mount", "/work")

    manifest_path = work_dir / "_edge_batch.json"
    serialized = []
    for j in jobs:
        out_path = Path(j["out_mp3"])
        rel = out_path.name if not use_local else str(out_path)
        serialized.append({
            "text": j["text"],
            "voice": j["voice"],
            "pitch": j["pitch"],
            "rate": j["rate"],
            "volume": j["volume"],
            "out": str(out_path) if use_local else f"{mount}/{rel}",
        })
    manifest_path.write_text(json.dumps(serialized, ensure_ascii=False), encoding="utf-8")

    runner_code = f"""
import asyncio, json, pathlib, edge_tts
manifest_file = pathlib.Path({str(manifest_path) if use_local else f"{mount}/_edge_batch.json"!r})
items = json.loads(manifest_file.read_text(encoding='utf-8'))
async def run_one(it):
    attempts = [
        dict(rate=it['rate'], pitch='+0Hz', volume='+0%'),
        dict(rate='+0%', pitch='+0Hz', volume='+0%'),
    ]
    last_err = None
    for idx, kwargs in enumerate(attempts):
        try:
            comm = edge_tts.Communicate(it['text'], it['voice'], **kwargs)
            await comm.save(it['out'])
            return
        except Exception as e:
            last_err = e
            await asyncio.sleep(0.5 * (idx + 1))
    raise last_err
async def main():
    for it in items:
        await run_one(it)
asyncio.run(main())
"""
    if use_local:
        subprocess.run(["python3", "-c", runner_code], check=True)
    elif shutil.which("proot-distro"):
        subprocess.run(
            [
                "proot-distro", "login", distro,
                "--bind", f"{work_dir}:{mount}",
                "--", venv_py, "-c", runner_code,
            ],
            check=True,
        )
    else:
        raise RuntimeError("edge-tts उपलब्ध नहीं है (न लोकल Python में, न proot-distro में)।")


def _multipart_post(
    url: str,
    fields: dict[str, str],
    files: dict[str, Path],
    headers: dict[str, str],
    timeout: int = 120,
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
    url = endpoint.strip().rstrip("/")
    if not url:
        return {"ok": False, "error": "Colab URL खाली है"}
    if url.endswith("/tts"):
        url = url[:-4]
    health_url = f"{url}/health"
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    req = urllib.request.Request(health_url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return {"ok": bool(data.get("ok", True)), "info": data, "base_url": url}
    except Exception as exc:
        return {"ok": False, "error": str(exc), "base_url": url}


def _call_colab_clone(
    text: str,
    language: str,
    ref_audio: Path,
    ref_text: str,
    speed: float,
    endpoint: str,
    token: str,
    out_audio: Path,
    model_hint: str = "indicf5",
) -> None:
    base = endpoint.strip().rstrip("/")
    tts_url = base if base.endswith("/tts") else f"{base}/tts"
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    fields = {
        "text": text,
        "language": language,
        "ref_text": ref_text,
        "speed": f"{max(0.7, min(1.8, speed)):.2f}",
        "model": model_hint,
    }
    audio_bytes = _multipart_post(tts_url, fields, {"speaker_wav": ref_audio}, headers, timeout=150)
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
        # Clean pitch shift via asetrate + atempo (works uniformly for Edge-TTS & IndicF5!)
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
    # Trim accidental leading dead air while keeping crisp word starts & natural tails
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
    """Synthesize every dialogue event in `events` and return map idx -> metadata + warnings."""
    work_dir.mkdir(parents=True, exist_ok=True)
    char_map = {c["id"]: c for c in characters}
    endpoint = (cfg.get("colab_endpoint") or os.environ.get("VOICE_CLONE_ENDPOINT", "")).strip()
    token = (cfg.get("colab_token") or os.environ.get("VOICE_CLONE_API_KEY", "")).strip()
    colab_model = (cfg.get("colab_model") or "indicf5").strip()
    default_engine = (engine_override or cfg.get("default_engine") or "edge").lower()

    results: dict[int, dict[str, Any]] = {}
    warnings: list[str] = []
    edge_jobs: list[dict[str, Any]] = []

    for idx, ev in enumerate(events):
        if ev["type"] != "dialogue":
            continue
        char = char_map.get(ev["character_id"], {})
        raw_path = work_dir / f"line_{idx:03d}.raw.mp3"
        wav_path = work_dir / f"line_{idx:03d}.wav"

        want_clone = (default_engine in ("indicf5", "xtts", "clone") or char.get("mode") == "clone")
        ref_rel = char.get("ref_audio", "").strip()
        ref_path = (root / ref_rel) if ref_rel else None
        used_engine = "edge"

        if want_clone and endpoint and ref_path and ref_path.exists():
            try:
                raw_clone = work_dir / f"line_{idx:03d}.clone.wav"
                speed = 1.0 + ev.get("rate_pct", 0) / 100.0
                _call_colab_clone(
                    text=ev["text"],
                    language=char.get("language", "hi"),
                    ref_audio=ref_path,
                    ref_text=char.get("ref_text", ""),
                    speed=speed,
                    endpoint=endpoint,
                    token=token,
                    out_audio=raw_clone,
                    model_hint=colab_model if default_engine == "clone" else default_engine,
                )
                _postprocess_voice(raw_clone, wav_path, char.get("eq_preset", "crisp_hero"), ev.get("fx_chain", []))
                used_engine = f"colab:{colab_model}"
                results[idx] = {"wav": wav_path, "engine": used_engine}
                continue
            except Exception as exc:
                warnings.append(
                    f"लाइन {idx + 1} ({char.get('name', ev['character_id'])}): Colab क्लोनिंग फेल ({exc}) — Edge-TTS इस्तेमाल किया गया।"
                )
        elif want_clone and not ref_rel:
            warnings.append(
                f"लाइन {idx + 1} ({char.get('name', ev['character_id'])}): इस कैरेक्टर में अपना वॉइस सैंपल नहीं है — Edge-TTS इस्तेमाल किया गया।"
            )

        edge_jobs.append({
            "idx": idx,
            "text": ev["text"],
            "voice": char.get("edge_voice", "hi-IN-MadhurNeural"),
            "pitch": _fmt_pitch(ev.get("pitch_hz", 0)),
            "pitch_hz_num": float(ev.get("pitch_hz", 0)),
            "rate": _fmt_pct(ev.get("rate_pct", 0)),
            "volume": _fmt_pct(ev.get("volume_pct", 0)),
            "volume_pct_num": int(ev.get("volume_pct", 0)),
            "out_mp3": str(raw_path),
            "out_wav": wav_path,
            "eq_preset": char.get("eq_preset", "crisp_hero"),
            "fx_chain": ev.get("fx_chain", []),
        })

    if edge_jobs:
        _run_edge_batch(edge_jobs, work_dir, cfg)
        for job in edge_jobs:
            # Map Hz tweak smoothly into musical semitones (approx 10 Hz ~= 1 semitone for speech)
            pitch_st = max(-7.0, min(8.0, job["pitch_hz_num"] / 8.5))
            _postprocess_voice(
                Path(job["out_mp3"]),
                job["out_wav"],
                job["eq_preset"],
                job["fx_chain"],
                pitch_shift_st=pitch_st,
                volume_pct=job["volume_pct_num"],
            )
            results[job["idx"]] = {"wav": job["out_wav"], "engine": "edge"}

    return results, warnings

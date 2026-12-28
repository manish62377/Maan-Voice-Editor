#!/usr/bin/env python3
"""Lightweight zero-dependency HTTP server for Multi-Voice AI & Micro-SFX Studio.

Runs smoothly on:
  - Android Termux (~15 MB RAM, uses proot-distro Edge-TTS + Termux FFmpeg)
  - Google Colab T4 GPU / Linux desktop (uses local Edge-TTS + IndicF5/XTTS + FFmpeg)

Usage:
  python3 server.py                 # http://127.0.0.1:8765
  python3 server.py --lan --port 8765
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import re
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from core.auto_sfx import auto_direct_clips
from core.mixer import stitch_and_master
from core.parser import EMOTION_RULES, parse_script
from core.sfx_engine import (
    get_sfx_wav_path,
    list_all_sfx,
    load_custom_sfx,
    save_custom_sfx,
)
from core.tts_engine import check_colab_health, synthesize_dialogue_segments

ROOT = Path(__file__).resolve().parent
WEB_DIR = ROOT / "web"
OUT_DIR = ROOT / "out"
AGENT_DIR = OUT_DIR / "agent_inbox"
VOICE_CLIPS_DIR = ROOT / "assets" / "voice_clips"
BGM_DIR = ROOT / "assets" / "bgm"
VOICE_REF_DIR = ROOT / "assets" / "voice_refs"
CUSTOM_SFX_DIR = ROOT / "sfx_library" / "custom"
CONFIG_PATH = ROOT / "config.json"
CHARS_PATH = ROOT / "characters.json"

MAX_UPLOAD_BYTES = 80 * 1024 * 1024
LOCK = threading.Lock()

for d in (OUT_DIR, AGENT_DIR, VOICE_CLIPS_DIR, BGM_DIR, VOICE_REF_DIR, CUSTOM_SFX_DIR):
    d.mkdir(parents=True, exist_ok=True)


def _slug(val: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_\-]+", "_", val.strip().lower()).strip("_")
    return s or f"item_{uuid.uuid4().hex[:6]}"


def load_config() -> dict[str, Any]:
    if CONFIG_PATH.exists():
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    return {}


def save_config(cfg: dict[str, Any]) -> None:
    CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def load_characters() -> list[dict[str, Any]]:
    if CHARS_PATH.exists():
        return json.loads(CHARS_PATH.read_text(encoding="utf-8")).get("characters", [])
    return []


def save_characters(chars: list[dict[str, Any]]) -> None:
    payload = {"updated": datetime.now().strftime("%Y-%m-%d"), "characters": chars}
    CHARS_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def list_history() -> list[dict[str, Any]]:
    items = []
    for meta_file in sorted(OUT_DIR.glob("*/meta.json"), reverse=True):
        try:
            data = json.loads(meta_file.read_text(encoding="utf-8"))
            items.append(data)
        except (json.JSONDecodeError, OSError):
            continue
    return items[:40]


def list_bgm() -> list[dict[str, Any]]:
    items = []
    for f in sorted(BGM_DIR.iterdir()):
        if f.is_file() and f.suffix.lower() in (".mp3", ".wav", ".ogg", ".m4a"):
            items.append({"name": f.name, "size_bytes": f.stat().st_size, "url": f"/api/media/assets/bgm/{f.name}"})
    return items


class StudioHandler(BaseHTTPRequestHandler):
    server_version = "MultiVoiceStudio/1.0"

    def log_message(self, fmt: str, *args: Any) -> None:
        print(f"[studio] {self.address_string()} - {fmt % args}")

    def _send_cors(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")

    def _send_json(self, data: Any, status: int = 200) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self._send_cors()
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length > MAX_UPLOAD_BYTES:
            raise ValueError("Payload बहुत बड़ा है (अधिकतम 25 MB)।")
        body = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(body.decode("utf-8"))

    def _send_file_range(self, file_path: Path, ctype: str | None = None, download_name: str | None = None) -> None:
        if not file_path.exists() or not file_path.is_file():
            self._send_json({"error": "File not found"}, 404)
            return
        size = file_path.stat().st_size
        mime = ctype or mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
        rng = self.headers.get("Range")
        if rng and rng.startswith("bytes="):
            parts = rng[6:].split("-", 1)
            start = int(parts[0]) if parts[0] else 0
            end = int(parts[1]) if parts[1] else size - 1
            end = min(end, size - 1)
            length = max(0, end - start + 1)
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.send_header("Content-Length", str(length))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Type", mime)
            self._send_cors()
            self.end_headers()
            with file_path.open("rb") as fh:
                fh.seek(start)
                self.wfile.write(fh.read(length))
            return

        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(size))
        self.send_header("Accept-Ranges", "bytes")
        if download_name:
            self.send_header("Content-Disposition", f'attachment; filename="{download_name}"')
        self._send_cors()
        self.end_headers()
        with file_path.open("rb") as fh:
            shutil.copyfileobj(fh, self.wfile)

    def _safe_resolve(self, rel_path: str) -> Path | None:
        clean = unquote(rel_path).lstrip("/")
        candidate = (ROOT / clean).resolve()
        allowed_roots = (OUT_DIR.resolve(), BGM_DIR.resolve(), CUSTOM_SFX_DIR.resolve(), (ROOT / "sfx_library" / "cache").resolve())
        if any(str(candidate).startswith(str(ar)) for ar in allowed_roots):
            return candidate
        return None

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._send_cors()
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/api/status":
            cfg = load_config()
            return self._send_json({
                "ok": True,
                "ffmpeg": bool(shutil.which("ffmpeg")),
                "proot_distro": bool(shutil.which("proot-distro")),
                "characters_count": len(load_characters()),
                "sfx_count": len(list_all_sfx(ROOT)),
                "history_count": len(list_history()),
                "colab_configured": bool(cfg.get("colab_endpoint", "").strip()),
                "default_engine": cfg.get("default_engine", "edge"),
            })

        if path == "/api/characters":
            return self._send_json({"characters": load_characters(), "emotions": EMOTION_RULES})

        if path == "/api/sfx":
            return self._send_json({"sfx": list_all_sfx(ROOT)})

        if path.startswith("/api/sfx/preview/"):
            sfx_id = path.split("/api/sfx/preview/", 1)[1].strip()
            wav_path = get_sfx_wav_path(ROOT, sfx_id)
            if not wav_path:
                return self._send_json({"error": "SFX not found"}, 404)
            return self._send_file_range(wav_path, "audio/wav")

        if path == "/api/bgm":
            return self._send_json({"bgm": list_bgm()})

        if path == "/api/settings":
            cfg = load_config()
            safe_cfg = {k: v for k, v in cfg.items() if k != "colab_token"}
            safe_cfg["has_colab_token"] = bool(cfg.get("colab_token", "").strip())
            return self._send_json(safe_cfg)

        if path == "/api/colab/health":
            cfg = load_config()
            ep = qs.get("endpoint", [cfg.get("colab_endpoint", "")])[0]
            tok = qs.get("token", [cfg.get("colab_token", "")])[0]
            return self._send_json(check_colab_health(ep, tok))

        if path == "/api/history":
            return self._send_json({"history": list_history()})

        if path == "/api/agent/latest":
            proj_file = AGENT_DIR / "project.json"
            if not proj_file.exists():
                return self._send_json({"ok": True, "project": None, "note": "अभी AntiGem एजेंट इनबॉक्स में कोई प्रोजेक्ट नहीं है।"})
            return self._send_json({"ok": True, "project": json.loads(proj_file.read_text(encoding="utf-8"))})

        if path.startswith("/api/media/"):
            rel = path[len("/api/media/"):]
            target = self._safe_resolve(rel)
            if not target:
                return self._send_json({"error": "Forbidden path"}, 403)
            dl = qs.get("download", [None])[0]
            return self._send_file_range(target, download_name=target.name if dl else None)

        # Static web files
        static_rel = "index.html" if path in ("/", "") else path.lstrip("/")
        static_path = (WEB_DIR / static_rel).resolve()
        if str(static_path).startswith(str(WEB_DIR.resolve())) and static_path.exists() and static_path.is_file():
            ctype = mimetypes.guess_type(static_path.name)[0] or "application/octet-stream"
            if static_path.suffix == ".js":
                ctype = "application/javascript; charset=utf-8"
            elif static_path.suffix == ".css":
                ctype = "text/css; charset=utf-8"
            elif static_path.suffix == ".html":
                ctype = "text/html; charset=utf-8"
            elif static_path.suffix == ".json":
                ctype = "application/json; charset=utf-8"
            return self._send_file_range(static_path, ctype)

        return self._send_json({"error": "Not found"}, 404)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            data = self._read_json()
        except Exception as exc:
            return self._send_json({"error": f"अमान्य अनुरोध: {exc}"}, 400)

        if path == "/api/auto_sfx":
            clips = data.get("clips") or []
            style = str(data.get("style") or "explainer").strip().lower()
            return self._send_json({"ok": True, **auto_direct_clips(clips, style=style)})

        if path == "/api/parse":
            chars = load_characters()
            cfg = load_config()
            result = parse_script(data.get("script", ""), chars, ROOT, cfg.get("default_pause_ms", 220))
            return self._send_json(result)

        if path == "/api/settings":
            cfg = load_config()
            allowed_keys = (
                "default_engine", "colab_endpoint", "colab_model",
                "default_pause_ms", "sfx_volume", "bgm_volume_db",
                "loudness_target_lufs", "true_peak_db", "lra_target",
                "mp3_bitrate", "output_sample_rate", "video_export_quality",
                "audio_upscale_polish",
            )
            for k in allowed_keys:
                if k in data:
                    cfg[k] = data[k]
            if data.get("colab_token") is not None and str(data.get("colab_token")).strip() != "":
                cfg["colab_token"] = str(data["colab_token"]).strip()
            if data.get("clear_colab_token"):
                cfg["colab_token"] = ""
            save_config(cfg)
            return self._send_json({"ok": True})

        if path == "/api/voice_clip/upload":
            b64 = data.get("audio_base64", "")
            filename = data.get("filename", "dialogue.mp3")
            ext = Path(filename).suffix.lower() or ".mp3"
            if ext not in (".wav", ".mp3", ".ogg", ".m4a"):
                return self._send_json({"error": "Only .wav, .mp3, .ogg, .m4a supported."}, 400)
            clip_id = _slug(f"vc_{uuid.uuid4().hex[:6]}_{Path(filename).stem}")[:48]
            out_path = VOICE_CLIPS_DIR / f"{clip_id}{ext}"
            out_path.write_bytes(base64.b64decode(b64))
            dur = 2.0
            try:
                p = subprocess.run(
                    ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(out_path)],
                    capture_output=True, text=True, check=True,
                )
                dur = round(float(p.stdout.strip()), 2)
            except Exception:
                pass
            return self._send_json({
                "ok": True,
                "name": Path(filename).stem,
                "rel_path": str(out_path.relative_to(ROOT)),
                "duration_ms": max(300, int(dur * 1000)),
            })

        if path == "/api/characters":
            chars = load_characters()
            cid = _slug(data.get("id") or data.get("name") or f"custom_{len(chars) + 1}")
            entry = {
                "id": cid,
                "name": str(data.get("name") or cid).strip(),
                "aliases": [a.strip() for a in data.get("aliases", []) if a.strip()] or [str(data.get("name") or cid).strip()],
                "role": str(data.get("role") or "कस्टम कैरेक्टर").strip(),
                "language": str(data.get("language") or "hi").strip(),
                "mode": str(data.get("mode") or "edge").strip(),
                "edge_voice": str(data.get("edge_voice") or "hi-IN-MadhurNeural").strip(),
                "base_pitch_hz": int(data.get("base_pitch_hz", 0)),
                "base_rate_pct": int(data.get("base_rate_pct", 0)),
                "eq_preset": str(data.get("eq_preset") or "crisp_hero").strip(),
                "color": str(data.get("color") or "#38bdf8").strip(),
                "ref_audio": str(data.get("ref_audio") or "").strip(),
                "ref_text": str(data.get("ref_text") or "").strip(),
                "source_type": str(data.get("source_type") or "copyright_safe_edge").strip(),
            }
            existing = next((i for i, c in enumerate(chars) if c["id"] == cid), None)
            if existing is not None:
                # Preserve existing ref_audio unless explicitly replaced
                if not entry["ref_audio"]:
                    entry["ref_audio"] = chars[existing].get("ref_audio", "")
                chars[existing] = entry
            else:
                chars.append(entry)
            save_characters(chars)
            return self._send_json({"ok": True, "character": entry})

        if path.startswith("/api/characters/") and path.endswith("/upload_ref"):
            cid = path.split("/")[3]
            if not data.get("permission_confirmed"):
                return self._send_json({"error": "कृपया कन्फर्म करें कि यह आवाज़ आपकी है या उपयोग की अनुमति प्राप्त है।"}, 400)
            b64 = data.get("audio_base64", "")
            filename = data.get("filename", "ref.wav")
            ext = Path(filename).suffix.lower() or ".wav"
            if ext not in (".wav", ".mp3", ".m4a", ".ogg"):
                return self._send_json({"error": "सिर्फ .wav, .mp3, .m4a, .ogg सपोर्ट है।"}, 400)
            raw_bytes = base64.b64decode(b64)
            tmp_in = VOICE_REF_DIR / f"_{cid}_in{ext}"
            out_wav = VOICE_REF_DIR / f"{_slug(cid)}.wav"
            tmp_in.write_bytes(raw_bytes)
            try:
                subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-i", str(tmp_in), "-ac", "1", "-ar", "24000", "-t", "18", "-c:a", "pcm_s16le", str(out_wav)],
                    check=True,
                )
            finally:
                tmp_in.unlink(missing_ok=True)
            chars = load_characters()
            found = next((c for c in chars if c["id"] == cid), None)
            if not found:
                return self._send_json({"error": "कैरेक्टर नहीं मिला"}, 404)
            found["ref_audio"] = str(out_wav.relative_to(ROOT))
            found["ref_text"] = str(data.get("ref_text", "")).strip()
            found["mode"] = "clone"
            found["source_type"] = "user_owned_or_licensed_ref"
            save_characters(chars)
            return self._send_json({"ok": True, "character": found})

        if path == "/api/characters/preview":
            cid = str(data.get("character_id", "")).strip()
            sample_text = str(data.get("text") or "नमस्ते! मैं आपके वीडियो की अगली कहानी सुनाने के लिए तैयार हूँ।").strip()
            chars = load_characters()
            char = next((c for c in chars if c["id"] == cid), None)
            if not char:
                return self._send_json({"error": "कैरेक्टर नहीं मिला"}, 404)
            cfg = load_config()
            tmp_dir = Path(tempfile.mkdtemp(prefix="mvs_prev_"))
            preview_id = f"preview_{_slug(cid)}"
            out_wav = OUT_DIR / preview_id / "preview.wav"
            out_mp3 = OUT_DIR / preview_id / "preview.mp3"
            ev = {
                "type": "dialogue",
                "character_id": char["id"],
                "character_name": char["name"],
                "color": char.get("color", "#38bdf8"),
                "emotion_labels": ["प्रीव्यू"],
                "text": sample_text,
                "pitch_hz": char.get("base_pitch_hz", 0),
                "rate_pct": char.get("base_rate_pct", 0),
                "volume_pct": 0,
                "pause_after_ms": 80,
                "fx_chain": [],
            }
            try:
                with LOCK:
                    tts_res, warns = synthesize_dialogue_segments([ev], chars, tmp_dir, cfg, ROOT, engine_override=data.get("engine"))
                    stitch_and_master([ev], tts_res, ROOT, out_wav, out_mp3, cfg)
                return self._send_json({
                    "ok": True,
                    "mp3_url": f"/api/media/out/{preview_id}/preview.mp3?t={int(time.time())}",
                    "warnings": warns,
                    "engine": tts_res.get(0, {}).get("engine", "edge"),
                })
            except Exception as exc:
                return self._send_json({"error": f"प्रीव्यू फेल: {exc}"}, 500)
            finally:
                shutil.rmtree(tmp_dir, ignore_errors=True)

        if path == "/api/sfx/upload":
            b64 = data.get("audio_base64", "")
            filename = data.get("filename", "sfx.wav")
            label = str(data.get("label") or Path(filename).stem).strip()
            sfx_id = _slug(data.get("id") or label)
            ext = Path(filename).suffix.lower() or ".wav"
            if ext not in (".wav", ".mp3", ".ogg", ".m4a"):
                return self._send_json({"error": "सिर्फ .wav, .mp3, .ogg, .m4a सपोर्ट है।"}, 400)
            save_name = f"{sfx_id}{ext}"
            out_path = CUSTOM_SFX_DIR / save_name
            out_path.write_bytes(base64.b64decode(b64))
            # Measure duration
            dur = 0.0
            try:
                p = subprocess.run(
                    ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(out_path)],
                    capture_output=True, text=True, check=True,
                )
                dur = round(float(p.stdout.strip()), 2)
            except Exception:
                dur = 0.0
            items = [i for i in load_custom_sfx(ROOT) if i["id"] != sfx_id]
            entry = {
                "id": sfx_id,
                "label": label,
                "category": str(data.get("category") or "custom"),
                "duration": dur,
                "file": save_name,
                "aliases": [a.strip() for a in data.get("aliases", []) if a.strip()] or [label, sfx_id],
            }
            items.insert(0, entry)
            save_custom_sfx(ROOT, items)
            # Clear cached converted WAV so latest file is used
            (ROOT / "sfx_library" / "cache" / f"custom_{sfx_id}.wav").unlink(missing_ok=True)
            return self._send_json({"ok": True, "sfx": entry})

        if path == "/api/bgm/upload":
            b64 = data.get("audio_base64", "")
            filename = data.get("filename", "bgm.mp3")
            ext = Path(filename).suffix.lower() or ".mp3"
            if ext not in (".mp3", ".wav", ".ogg", ".m4a"):
                return self._send_json({"error": "अमान्य ऑडियो फॉर्मेट।"}, 400)
            safe = f"{_slug(Path(filename).stem)}{ext}"
            (BGM_DIR / safe).write_bytes(base64.b64decode(b64))
            return self._send_json({"ok": True, "name": safe, "url": f"/api/media/assets/bgm/{safe}"})

        if path == "/api/agent/save":
            proj = data.get("project")
            if not isinstance(proj, dict):
                return self._send_json({"error": "अमान्य प्रोजेक्ट डेटा"}, 400)
            proj["saved_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            out_file = AGENT_DIR / "project.json"
            out_file.write_text(json.dumps(proj, ensure_ascii=False, indent=2), encoding="utf-8")
            return self._send_json({"ok": True, "path": str(out_file)})

        if path == "/api/export_video":
            b64 = data.get("video_base64", "")
            filename = data.get("filename", "input.mp4")
            ext = Path(filename).suffix.lower() or ".mp4"
            if not b64:
                return self._send_json({"error": "वीडियो फाइल नहीं मिली।"}, 400)
            orig_vol = float(data.get("orig_video_volume", 0.0))
            custom_events = data.get("events") or []
            cfg = load_config()
            if data.get("sfx_volume") is not None:
                cfg["sfx_volume"] = float(data["sfx_volume"])
            if data.get("bgm_volume_db") is not None:
                cfg["bgm_volume_db"] = float(data["bgm_volume_db"])
            chars = load_characters()
            bgm_name = str(data.get("bgm") or "").strip()
            bgm_path = (BGM_DIR / Path(bgm_name).name) if bgm_name else None

            job_id = datetime.now().strftime("vid_%Y%m%d_%H%M%S_") + uuid.uuid4().hex[:5]
            job_dir = OUT_DIR / job_id
            work_dir = job_dir / "_work"
            job_dir.mkdir(parents=True, exist_ok=True)
            in_video = job_dir / f"source{ext}"
            in_video.write_bytes(base64.b64decode(b64))
            out_wav = job_dir / "mix_master.wav"
            out_mp3 = job_dir / "mix_master.mp3"
            out_mp4 = job_dir / "final_edited.mp4"

            vid_dur = 0.0
            try:
                p = subprocess.run(
                    ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(in_video)],
                    capture_output=True, text=True, check=True,
                )
                vid_dur = float(p.stdout.strip())
            except Exception:
                vid_dur = 0.0

            try:
                with LOCK:
                    tts_res, tts_warnings = synthesize_dialogue_segments(
                        custom_events, chars, work_dir, cfg, ROOT, engine_override=data.get("engine")
                    )
                    mix_info = stitch_and_master(
                        custom_events, tts_res, ROOT, out_wav, out_mp3, cfg, bgm_path=bgm_path, min_duration_s=vid_dur
                    )
                    vid_quality = str(data.get("video_export_quality") or cfg.get("video_export_quality") or "original").lower()
                    if vid_quality == "1080p":
                        v_args = ["-vf", "scale=-2:1080:flags=lanczos", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p"]
                    elif vid_quality == "1440p":
                        v_args = ["-vf", "scale=-2:1440:flags=lanczos", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p"]
                    else:
                        v_args = ["-c:v", "copy"]
                    aac_br = str(cfg.get("mp3_bitrate") or "192k")
                    if orig_vol > 0.01:
                        cmd = [
                            "ffmpeg", "-y", "-v", "error",
                            "-i", str(in_video), "-i", str(out_wav),
                            "-filter_complex",
                            f"[0:a]volume={orig_vol:.2f}[oa];[1:a]volume=1.0[na];[oa][na]amix=inputs=2:duration=first:normalize=0[aout]",
                            "-map", "0:v:0", "-map", "[aout]",
                            *v_args, "-c:a", "aac", "-b:a", aac_br, "-ar", "48000", "-shortest",
                            str(out_mp4),
                        ]
                    else:
                        cmd = [
                            "ffmpeg", "-y", "-v", "error",
                            "-i", str(in_video), "-i", str(out_wav),
                            "-map", "0:v:0", "-map", "1:a:0",
                            *v_args, "-c:a", "aac", "-b:a", aac_br, "-ar", "48000", "-shortest",
                            str(out_mp4),
                        ]
                    subprocess.run(cmd, check=True)
                shutil.rmtree(work_dir, ignore_errors=True)
                return self._send_json({
                    "ok": True,
                    "id": job_id,
                    "duration_s": round(vid_dur or mix_info["duration_s"], 3),
                    "loudness": mix_info["loudness"],
                    "warnings": tts_warnings,
                    "mp4_url": f"/api/media/out/{job_id}/final_edited.mp4",
                    "mp4_download": f"/api/media/out/{job_id}/final_edited.mp4?download=1",
                    "mp3_url": f"/api/media/out/{job_id}/mix_master.mp3",
                    "mp3_download": f"/api/media/out/{job_id}/mix_master.mp3?download=1",
                })
            except Exception as exc:
                return self._send_json({"error": f"वीडियो एक्सपोर्ट फेल: {exc}"}, 500)

        if path == "/api/generate":
            script_text = str(data.get("script", "")).strip()
            title = str(data.get("title") or "ऑडियो प्रोजेक्ट").strip()
            engine = data.get("engine")
            bgm_name = str(data.get("bgm") or "").strip()
            cfg = load_config()
            if data.get("bgm_volume_db") is not None:
                cfg["bgm_volume_db"] = float(data["bgm_volume_db"])
            if data.get("sfx_volume") is not None:
                cfg["sfx_volume"] = float(data["sfx_volume"])
            if data.get("default_pause_ms") is not None:
                cfg["default_pause_ms"] = int(data["default_pause_ms"])

            chars = load_characters()
            custom_events = data.get("events")
            if isinstance(custom_events, list) and custom_events:
                parsed_script = {
                    "events": custom_events,
                    "warnings": [],
                    "stats": {
                        "dialogues": sum(1 for e in custom_events if e.get("type") == "dialogue"),
                        "sfx": sum(1 for e in custom_events if e.get("type") == "sfx"),
                        "pauses": sum(1 for e in custom_events if e.get("type") == "pause"),
                    },
                }
            else:
                parsed_script = parse_script(script_text, chars, ROOT, cfg.get("default_pause_ms", 220))
            if not parsed_script["events"]:
                return self._send_json({"error": "स्क्रिप्ट से कोई डायलॉग या SFX नहीं मिला।", "warnings": parsed_script["warnings"]}, 400)

            job_id = datetime.now().strftime("%Y%m%d_%H%M%S_") + uuid.uuid4().hex[:5]
            job_dir = OUT_DIR / job_id
            work_dir = job_dir / "_work"
            out_wav = job_dir / "final_master.wav"
            out_mp3 = job_dir / "final_master.mp3"
            bgm_path = (BGM_DIR / Path(bgm_name).name) if bgm_name else None

            t0 = time.time()
            try:
                with LOCK:
                    tts_res, tts_warnings = synthesize_dialogue_segments(
                        parsed_script["events"], chars, work_dir, cfg, ROOT, engine_override=engine
                    )
                    mix_info = stitch_and_master(
                        parsed_script["events"], tts_res, ROOT, out_wav, out_mp3, cfg, bgm_path=bgm_path
                    )
                shutil.rmtree(work_dir, ignore_errors=True)
                elapsed = round(time.time() - t0, 2)
                meta = {
                    "id": job_id,
                    "title": title,
                    "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "script": script_text,
                    "duration_s": mix_info["duration_s"],
                    "render_time_s": elapsed,
                    "loudness": mix_info["loudness"],
                    "stats": parsed_script["stats"],
                    "timeline": mix_info["timeline"],
                    "warnings": parsed_script["warnings"] + tts_warnings,
                    "wav_url": f"/api/media/out/{job_id}/final_master.wav",
                    "mp3_url": f"/api/media/out/{job_id}/final_master.mp3",
                    "wav_download": f"/api/media/out/{job_id}/final_master.wav?download=1",
                    "mp3_download": f"/api/media/out/{job_id}/final_master.mp3?download=1",
                }
                (job_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
                return self._send_json({"ok": True, **meta})
            except Exception as exc:
                return self._send_json({"error": f"जेनरेशन फेल: {exc}"}, 500)

        return self._send_json({"error": "Not found"}, 404)

    def do_DELETE(self) -> None:
        path = urlparse(self.path).path
        if path.startswith("/api/characters/"):
            cid = path.split("/api/characters/", 1)[1].strip()
            chars = [c for c in load_characters() if c["id"] != cid]
            save_characters(chars)
            return self._send_json({"ok": True})
        if path.startswith("/api/sfx/"):
            sfx_id = path.split("/api/sfx/", 1)[1].strip()
            items = load_custom_sfx(ROOT)
            target = next((i for i in items if i["id"] == sfx_id), None)
            if target:
                (CUSTOM_SFX_DIR / target["file"]).unlink(missing_ok=True)
                (ROOT / "sfx_library" / "cache" / f"custom_{sfx_id}.wav").unlink(missing_ok=True)
            save_custom_sfx([i for i in items if i["id"] != sfx_id])
            return self._send_json({"ok": True})
        if path.startswith("/api/history/"):
            jid = path.split("/api/history/", 1)[1].strip()
            if re.match(r"^[a-zA-Z0-9_\-]+$", jid):
                shutil.rmtree(OUT_DIR / jid, ignore_errors=True)
            return self._send_json({"ok": True})
        return self._send_json({"error": "Not found"}, 404)


def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-Voice AI & Micro-SFX Studio Server")
    parser.add_argument("--port", type=int, default=load_config().get("port", 8765))
    parser.add_argument("--lan", action="store_true", help="Bind to 0.0.0.0 for Wi-Fi access")
    args = parser.parse_args()

    host = "0.0.0.0" if args.lan else "127.0.0.1"
    server = ThreadingHTTPServer((host, args.port), StudioHandler)
    print(f"🎙️ Multi-Voice AI & Micro-SFX Studio चल रहा है: http://{host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nबंद किया गया।")


if __name__ == "__main__":
    main()

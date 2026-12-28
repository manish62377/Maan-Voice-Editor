"""Procedural Micro-SFX / Foley engine + Custom uploaded SFX library manager.

Outputs 48 kHz mono 16-bit PCM WAV files with zero extra Python dependencies.
Supports:
  - 24 built-in realistic procedural Foley presets (slap, chair_fall, door_slam,
    brake_screech, punch, glass_break, whoosh, boom, click, footsteps, etc.)
  - User-uploaded copyright-free WAV/MP3/OGG/M4A SFX from Freesound/Pixabay/Mixkit
    stored in `sfx_library/custom/` (automatically overrides procedural presets if same ID).
"""

from __future__ import annotations

import json
import math
import random
import re
import struct
import subprocess
import wave
from pathlib import Path
from typing import Any

SR = 48000

BUILTIN_SFX_CATALOG: list[dict[str, Any]] = [
    {"id": "slap", "label": "थप्पड़", "category": "action", "duration": 0.28, "aliases": ["थप्पड़", "thappad", "slap", "चाँटा", "चांटा"]},
    {"id": "punch", "label": "मुक्का / पंच", "category": "action", "duration": 0.34, "aliases": ["पंच", "मुक्का", "punch", "hit", "hit_hard"]},
    {"id": "chair_fall", "label": "कुर्सी गिरना", "category": "foley", "duration": 0.92, "aliases": ["कुर्सी गिरना", "कुर्सी गिरने", "कुर्सी", "chair_fall", "chair"]},
    {"id": "door_slam", "label": "दरवाज़ा पटकना", "category": "foley", "duration": 0.68, "aliases": ["दरवाज़ा", "दरवाजा", "दरवाज़ा बंद", "दरवाज़ा पटकना", "door_slam", "door"]},
    {"id": "brake_screech", "label": "कार ब्रेक / ड्रिफ्ट", "category": "vehicle", "duration": 1.15, "aliases": ["ब्रेक", "कार ब्रेक", "ड्रिफ्ट", "brake", "drift", "brake_screech", "car_brake"]},
    {"id": "glass_break", "label": "काँच टूटना", "category": "foley", "duration": 0.85, "aliases": ["काँच", "कांच", "काँच टूटना", "glass", "glass_break", "shatter"]},
    {"id": "boom", "label": "धमाका / इम्पैक्ट", "category": "cinematic", "duration": 0.72, "aliases": ["धमाका", "बम", "boom", "blast", "impact", "explosion"]},
    {"id": "dramatic_hit", "label": "ड्रामैटिक स्टिंग", "category": "cinematic", "duration": 1.10, "aliases": ["ड्रामैटिक", "सस्पेंस", "dramatic", "dramatic_hit", "sting", "twist"]},
    {"id": "whoosh", "label": "तेज़ हवा / वूश", "category": "transition", "duration": 0.34, "aliases": ["वूश", "हवा", "झोंका", "whoosh", "swipe"]},
    {"id": "swoosh_deep", "label": "गहरा स्विश", "category": "transition", "duration": 0.65, "aliases": ["स्विश", "swoosh", "swoosh_deep"]},
    {"id": "thud", "label": "भारी गिरना", "category": "foley", "duration": 0.42, "aliases": ["गिरना", "धम्म", "thud", "drop", "fall"]},
    {"id": "footsteps", "label": "कदमों की आवाज़", "category": "foley", "duration": 1.05, "aliases": ["कदम", "चलना", "footsteps", "steps"]},
    {"id": "clap", "label": "ताली", "category": "human", "duration": 0.26, "aliases": ["ताली", "clap", "applause_one"]},
    {"id": "breath_puff", "label": "गहरी साँस / आह", "category": "human", "duration": 0.48, "aliases": ["आह", "साँस", "सांस", "sigh", "breath", "breath_puff"]},
    {"id": "pulse", "label": "दिल की धड़कन", "category": "human", "duration": 0.65, "aliases": ["दिल", "धड़कन", "heartbeat", "pulse"]},
    {"id": "pop", "label": "पॉप", "category": "ui", "duration": 0.09, "aliases": ["पॉप", "pop"]},
    {"id": "click", "label": "क्लिक", "category": "ui", "duration": 0.05, "aliases": ["क्लिक", "click"]},
    {"id": "double_click", "label": "डबल क्लिक", "category": "ui", "duration": 0.16, "aliases": ["डबल क्लिक", "double_click", "mouse_click"]},
    {"id": "tick", "label": "घड़ी टिक", "category": "ui", "duration": 0.06, "aliases": ["टिक", "tick", "clock"]},
    {"id": "chime", "label": "डिंग / घंटी", "category": "ui", "duration": 0.72, "aliases": ["घंटी", "डिंग", "चिम", "chime", "bell", "ding"]},
    {"id": "notify", "label": "नोटिफिकेशन", "category": "ui", "duration": 0.45, "aliases": ["नोटिफिकेशन", "फोन", "मैसेज", "notify", "ring", "ping"]},
    {"id": "cash_register", "label": "कैश / पैसा", "category": "ui", "duration": 0.62, "aliases": ["पैसा", "कैश", "cash", "cash_register", "coin"]},
    {"id": "servo_buzz", "label": "मशीन / रोबोट बज़", "category": "tech", "duration": 0.38, "aliases": ["मशीन", "रोबोट बज़", "servo", "servo_buzz", "gear"]},
    {"id": "fire_roar", "label": "आग की लपट", "category": "nature", "duration": 1.35, "aliases": ["आग", "लपट", "fire", "fire_roar"]},
    {"id": "wind_rush", "label": "तेज़ तूफ़ानी हवा", "category": "nature", "duration": 1.50, "aliases": ["तूफ़ान", "तेज़ हवा", "wind", "wind_rush"]},
]


def _clamp(v: float) -> float:
    return -1.0 if v < -1.0 else (1.0 if v > 1.0 else v)


def _write_wav(path: Path, samples: list[float], sr: int = SR) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for s in samples:
            frames.extend(struct.pack("<h", int(_clamp(s) * 32767)))
        wf.writeframes(bytes(frames))
    return path


def _read_wav_mono_float(path: Path) -> list[float]:
    with wave.open(str(path), "rb") as wf:
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())
    if sw != 2:
        raise ValueError(f"Expected 16-bit PCM WAV, got sampwidth={sw}")
    count = len(raw) // 2
    vals = struct.unpack(f"<{count}h", raw)
    if ch == 1:
        return [v / 32768.0 for v in vals]
    return [sum(vals[i : i + ch]) / (ch * 32768.0) for i in range(0, len(vals), ch)]


def _lowpass(buf: list[float], alpha: float) -> list[float]:
    out = [0.0] * len(buf)
    y = 0.0
    for i, x in enumerate(buf):
        y += alpha * (x - y)
        out[i] = y
    return out


def _highpass(buf: list[float], alpha: float) -> list[float]:
    lp = _lowpass(buf, alpha)
    return [x - l for x, l in zip(buf, lp)]


def _bandpass(buf: list[float], low_alpha: float, high_alpha: float) -> list[float]:
    return _highpass(_lowpass(buf, low_alpha), high_alpha)


def _normalize_samples(samples: list[float], peak_target: float = 0.90) -> list[float]:
    peak = max((abs(x) for x in samples), default=0.0)
    if peak < 1e-6:
        return samples
    scale = peak_target / peak
    return [x * scale for x in samples]


def generate_sfx_samples(name: str, duration: float | None = None, seed: int = 17) -> list[float]:
    rng = random.Random(seed)
    n_fn = lambda d: max(1, int(SR * d))

    if name == "slap":
        d = duration or 0.28
        n = n_fn(d)
        noise = [rng.uniform(-1, 1) for _ in range(n)]
        crack = _bandpass(noise, 0.55, 0.14)
        body = _lowpass(noise, 0.12)
        out = [0.0] * n
        for i in range(n):
            p = i / n
            env_crack = math.exp(-p * 34.0)
            env_body = math.exp(-p * 16.0)
            thump = math.sin(2 * math.pi * (210 * math.exp(-p * 12) + 65) * (i / SR)) * math.exp(-p * 26.0)
            out[i] = crack[i] * env_crack * 1.45 + body[i] * env_body * 0.65 + thump * 0.42
        # Subtle short room reflection tail (~55ms)
        dly = int(0.055 * SR)
        for i in range(dly, n):
            out[i] += out[i - dly] * 0.18
        return _normalize_samples(out, 0.94)

    if name == "punch":
        d = duration or 0.34
        n = n_fn(d)
        noise = [rng.uniform(-1, 1) for _ in range(n)]
        mid = _bandpass(noise, 0.26, 0.05)
        out = []
        phase = 0.0
        for i in range(n):
            p = i / n
            f = 165 * math.exp(-p * 7.5) + 42
            phase += 2 * math.pi * f / SR
            sub = math.sin(phase) * math.exp(-p * 9.0) * 0.95
            snap = mid[i] * math.exp(-p * 22.0) * 1.1
            out.append(sub + snap)
        return _normalize_samples(out, 0.94)

    if name == "chair_fall":
        d = duration or 0.92
        n = n_fn(d)
        out = [0.0] * n
        impacts = [(0.0, 1.0, 160), (0.14, 0.65, 220), (0.28, 0.42, 295), (0.43, 0.26, 360), (0.58, 0.14, 420)]
        for offset, amp, freq in impacts:
            st = int(offset * SR)
            dur = int(0.18 * SR)
            loc_noise = [rng.uniform(-1, 1) for _ in range(dur)]
            wood = _bandpass(loc_noise, 0.22, 0.04)
            for k in range(dur):
                if st + k >= n:
                    break
                p = k / dur
                env = math.exp(-p * 11.0)
                knock = (
                    math.sin(2 * math.pi * freq * (k / SR)) * 0.55
                    + math.sin(2 * math.pi * (freq * 1.62) * (k / SR)) * 0.30
                )
                out[st + k] += (knock + wood[k] * 0.95) * env * amp
        # Wood drag/scrape tail
        scrape_n = int(0.32 * SR)
        sc = _bandpass([rng.uniform(-1, 1) for _ in range(scrape_n)], 0.25, 0.08)
        st_s = int(0.08 * SR)
        for k in range(scrape_n):
            if st_s + k >= n:
                break
            p = k / scrape_n
            out[st_s + k] += sc[k] * math.sin(p * math.pi) * 0.18
        return _normalize_samples(out, 0.92)

    if name == "door_slam":
        d = duration or 0.68
        n = n_fn(d)
        noise = [rng.uniform(-1, 1) for _ in range(n)]
        wood = _lowpass(noise, 0.13)
        rattle = _bandpass(noise, 0.35, 0.11)
        out = [0.0] * n
        phase = 0.0
        for i in range(n):
            p = i / n
            f = 130 * math.exp(-p * 6.5) + 48
            phase += 2 * math.pi * f / SR
            thump = math.sin(phase) * math.exp(-p * 8.5) * 0.95
            slap_w = wood[i] * math.exp(-p * 14.0) * 1.3
            latch = rattle[i] * math.exp(-((p - 0.04) * 32.0) ** 2) * 0.55
            out[i] = thump + slap_w + latch
        # Short enclosed room slapback
        for dly_s, gain in ((0.065, 0.22), (0.145, 0.12)):
            dly = int(dly_s * SR)
            for i in range(dly, n):
                out[i] += out[i - dly] * gain
        return _normalize_samples(out, 0.94)

    if name == "brake_screech":
        d = duration or 1.15
        n = n_fn(d)
        noise = [rng.uniform(-1, 1) for _ in range(n)]
        hiss = _bandpass(noise, 0.45, 0.18)
        out = []
        ph1 = ph2 = ph3 = 0.0
        for i in range(n):
            p = i / n
            env = math.sin(min(1.0, p * 8.0) * math.pi * 0.5) * math.exp(-max(0.0, p - 0.22) * 2.2)
            wobble = 1.0 + 0.018 * math.sin(2 * math.pi * 19.0 * (i / SR))
            base_f = (2050 - 380 * p) * wobble
            ph1 += 2 * math.pi * base_f / SR
            ph2 += 2 * math.pi * (base_f * 1.49) / SR
            ph3 += 2 * math.pi * (base_f * 2.03) / SR
            squeal = math.sin(ph1) * 0.45 + math.sin(ph2) * 0.25 + math.sin(ph3) * 0.12
            # Soft clip grit for realistic rubber friction
            grit = math.tanh((squeal + hiss[i] * 0.55) * 2.1)
            out.append(grit * env)
        return _normalize_samples(out, 0.85)

    if name == "glass_break":
        d = duration or 0.85
        n = n_fn(d)
        out = [0.0] * n
        # Initial crack
        burst_n = int(0.14 * SR)
        burst = _highpass([rng.uniform(-1, 1) for _ in range(burst_n)], 0.28)
        for i in range(burst_n):
            out[i] += burst[i] * math.exp(-(i / burst_n) * 9.0) * 1.1
        # Sparkling shards
        for s_idx in range(28):
            st = int(rng.uniform(0.0, 0.56) * SR)
            freq = rng.uniform(2200, 7400)
            dur = int(rng.uniform(0.04, 0.18) * SR)
            amp = rng.uniform(0.12, 0.38) * (1.0 - st / n)
            for k in range(dur):
                if st + k >= n:
                    break
                t = k / SR
                out[st + k] += (math.sin(2 * math.pi * freq * t) + 0.5 * math.sin(2 * math.pi * freq * 1.71 * t)) * math.exp(-(k / dur) * 10.0) * amp
        return _normalize_samples(out, 0.90)

    if name == "dramatic_hit":
        d = duration or 1.10
        n = n_fn(d)
        out = []
        noise = _lowpass([rng.uniform(-1, 1) for _ in range(n)], 0.08)
        ph = 0.0
        for i in range(n):
            t = i / SR
            p = i / n
            f = 110 * math.exp(-p * 2.2) + 38
            ph += 2 * math.pi * f / SR
            env = math.exp(-p * 2.8)
            chord = (
                math.sin(2 * math.pi * 146.83 * t) * 0.22
                + math.sin(2 * math.pi * 174.61 * t) * 0.18
                + math.sin(2 * math.pi * 207.65 * t) * 0.14
            ) * math.exp(-p * 2.2)
            out.append((math.sin(ph) * 0.72 + noise[i] * 0.55) * env + chord)
        return _normalize_samples(out, 0.92)

    if name == "thud":
        d = duration or 0.42
        n = n_fn(d)
        noise = _lowpass([rng.uniform(-1, 1) for _ in range(n)], 0.09)
        out = []
        ph = 0.0
        for i in range(n):
            p = i / n
            ph += 2 * math.pi * (95 * math.exp(-p * 5.0) + 36) / SR
            out.append((math.sin(ph) * 0.85 + noise[i] * 0.65) * math.exp(-p * 7.5))
        return _normalize_samples(out, 0.90)

    if name == "footsteps":
        d = duration or 1.05
        n = n_fn(d)
        out = [0.0] * n
        for idx, offset in enumerate((0.0, 0.34, 0.68)):
            st = int(offset * SR)
            dur = int(0.14 * SR)
            ns = _bandpass([rng.uniform(-1, 1) for _ in range(dur)], 0.22, 0.05)
            f0 = 115 + (idx % 2) * 18
            for k in range(dur):
                if st + k >= n:
                    break
                p = k / dur
                env = math.exp(-p * 13.0)
                out[st + k] += (math.sin(2 * math.pi * f0 * (k / SR)) * 0.6 + ns[k] * 0.85) * env * (0.95 - 0.1 * idx)
        return _normalize_samples(out, 0.88)

    if name == "clap":
        d = duration or 0.26
        n = n_fn(d)
        out = [0.0] * n
        for offset, amp in ((0.0, 0.7), (0.011, 0.9), (0.022, 1.0)):
            st = int(offset * SR)
            dur = int(0.18 * SR)
            ns = _bandpass([rng.uniform(-1, 1) for _ in range(dur)], 0.42, 0.12)
            for k in range(dur):
                if st + k >= n:
                    break
                p = k / dur
                out[st + k] += ns[k] * math.exp(-p * 14.0) * amp
        return _normalize_samples(out, 0.90)

    if name == "double_click":
        d = duration or 0.16
        n = n_fn(d)
        out = [0.0] * n
        for offset, f0 in ((0.0, 2100), (0.075, 1750)):
            st = int(offset * SR)
            dur = int(0.032 * SR)
            for k in range(dur):
                if st + k >= n:
                    break
                p = k / dur
                out[st + k] += (math.sin(2 * math.pi * f0 * (k / SR)) + rng.uniform(-0.35, 0.35)) * math.exp(-p * 15.0)
        return _normalize_samples(out, 0.80)

    if name == "notify":
        d = duration or 0.45
        n = n_fn(d)
        out = [0.0] * n
        for offset, freq in ((0.0, 783.99), (0.11, 1046.50)):
            st = int(offset * SR)
            dur = int(0.28 * SR)
            for k in range(dur):
                if st + k >= n:
                    break
                t = k / SR
                env = math.sin(min(1.0, (k / dur) * 18) * math.pi * 0.5) * math.exp(-(k / dur) * 5.8)
                out[st + k] += (math.sin(2 * math.pi * freq * t) + 0.25 * math.sin(2 * math.pi * freq * 2 * t)) * env
        return _normalize_samples(out, 0.80)

    if name == "cash_register":
        d = duration or 0.62
        n = n_fn(d)
        out = [0.0] * n
        # Mechanical snap + bright bell ping
        for k in range(int(0.07 * SR)):
            p = k / (0.07 * SR)
            out[k] += rng.uniform(-1, 1) * math.exp(-p * 16.0) * 0.35
        st = int(0.06 * SR)
        for k in range(n - st):
            t = k / SR
            env = math.exp(-(k / (n - st)) * 5.0)
            s = math.sin(2 * math.pi * 1567.98 * t) * 0.55 + math.sin(2 * math.pi * 2093.0 * t) * 0.45 + math.sin(2 * math.pi * 3135.96 * t) * 0.2
            out[st + k] += s * env
        return _normalize_samples(out, 0.85)

    if name == "servo_buzz":
        d = duration or 0.38
        n = n_fn(d)
        out = []
        ph = 0.0
        for i in range(n):
            p = i / n
            env = math.sin(p * math.pi) ** 0.7
            f = 240 + 210 * math.sin(p * math.pi)
            ph += 2 * math.pi * f / SR
            saw = 2.0 * ((ph / (2 * math.pi)) % 1.0) - 1.0
            out.append((saw * 0.45 + math.sin(ph * 2) * 0.25 + rng.uniform(-0.1, 0.1)) * env)
        return _normalize_samples(_lowpass(out, 0.25), 0.80)

    if name == "whoosh":
        d = duration or 0.34
        n = n_fn(d)
        noise = [rng.uniform(-1, 1) for _ in range(n)]
        out = []
        y = 0.0
        for i in range(n):
            p = i / n
            env = math.sin(p * math.pi) ** 1.4
            alpha = 0.04 + 0.28 * math.sin(p * math.pi)
            y += alpha * (noise[i] - y)
            out.append(y * env)
        return _normalize_samples(out, 0.85)

    if name == "swoosh_deep":
        d = duration or 0.65
        n = n_fn(d)
        noise = [rng.uniform(-1, 1) for _ in range(n)]
        out = []
        y = 0.0
        for i in range(n):
            p = i / n
            env = math.sin(p * math.pi) ** 1.2
            alpha = 0.015 + 0.14 * (math.sin(p * math.pi) ** 1.5)
            y += alpha * (noise[i] - y)
            sub = math.sin(2 * math.pi * (95 - 55 * p) * (i / SR)) * env * 0.35
            out.append((y * 0.9 + sub) * env)
        return _normalize_samples(out, 0.88)

    if name == "pop":
        d = duration or 0.09
        n = n_fn(d)
        out = []
        phase = 0.0
        for i in range(n):
            p = i / n
            f = 520 * (1 - 0.62 * p) + 180
            phase += 2 * math.pi * f / SR
            out.append(math.sin(phase) * math.exp(-p * 7.5))
        return _normalize_samples(out, 0.78)

    if name == "click":
        d = duration or 0.05
        n = n_fn(d)
        return _normalize_samples(
            [(math.sin(2 * math.pi * 1900 * (i / SR)) + rng.uniform(-0.4, 0.4)) * math.exp(-(i / n) * 14.0) for i in range(n)],
            0.75,
        )

    if name == "tick":
        d = duration or 0.06
        n = n_fn(d)
        return _normalize_samples(
            [math.sin(2 * math.pi * 1250 * (i / SR)) * math.exp(-i / (n * 0.18)) for i in range(n)],
            0.70,
        )

    if name == "boom":
        d = duration or 0.72
        n = n_fn(d)
        out = []
        phase = 0.0
        for i in range(n):
            p = i / n
            f = 135 * math.exp(-p * 2.8) + 36
            phase += 2 * math.pi * f / SR
            env = math.exp(-p * 4.2)
            punch = rng.uniform(-1, 1) * math.exp(-p * 30.0) * 0.35
            out.append((math.sin(phase) * 0.85 + punch) * env)
        return _normalize_samples(out, 0.94)

    if name == "wind_rush":
        d = duration or 1.50
        n = n_fn(d)
        buf = _bandpass([rng.uniform(-1, 1) for _ in range(n)], 0.11, 0.025)
        out = []
        for i in range(n):
            p = i / n
            env = math.sin(min(1.0, p * 4.5) * math.pi * 0.5) * math.sin(min(1.0, (1 - p) * 4.0) * math.pi * 0.5)
            mod = 0.7 + 0.3 * math.sin(2 * math.pi * 1.4 * (i / SR))
            out.append(buf[i] * env * mod)
        return _normalize_samples(out, 0.75)

    if name == "breath_puff":
        d = duration or 0.48
        n = n_fn(d)
        buf = _bandpass([rng.uniform(-1, 1) for _ in range(n)], 0.18, 0.04)
        return _normalize_samples([buf[i] * (math.sin((i / n) * math.pi) ** 1.7) for i in range(n)], 0.75)

    if name == "fire_roar":
        d = duration or 1.35
        n = n_fn(d)
        noise = [rng.uniform(-1, 1) for _ in range(n)]
        rumble = _lowpass(noise, 0.045)
        crackle_base = _highpass(noise, 0.35)
        out = []
        for i in range(n):
            p = i / n
            env = math.sin(min(1.0, p * 6.0) * math.pi * 0.5) * math.sin(min(1.0, (1 - p) * 3.0) * math.pi * 0.5)
            flicker = 0.75 + 0.25 * math.sin(2 * math.pi * 9.5 * (i / SR))
            crackle = crackle_base[i] * 0.12 if rng.random() < 0.015 else 0.0
            out.append((rumble[i] * 1.35 * flicker + crackle) * env)
        return _normalize_samples(out, 0.85)

    if name == "chime":
        d = duration or 0.72
        n = n_fn(d)
        out = []
        for i in range(n):
            t = i / SR
            env = math.exp(-(i / n) * 5.2)
            out.append((math.sin(2 * math.pi * 880 * t) * 0.45 + math.sin(2 * math.pi * 1318.5 * t) * 0.35 + math.sin(2 * math.pi * 1760 * t) * 0.2) * env)
        return _normalize_samples(out, 0.82)

    if name == "pulse":
        d = duration or 0.65
        n = n_fn(d)
        out = [0.0] * n
        for offset, amp in ((0.0, 0.9), (0.20, 0.6)):
            st = int(offset * SR)
            dur = int(0.18 * SR)
            for k in range(dur):
                if st + k >= n:
                    break
                p = k / dur
                out[st + k] += math.sin(2 * math.pi * (68 - 22 * p) * (k / SR)) * math.exp(-p * 6.5) * amp
        return _normalize_samples(out, 0.88)

    raise ValueError(f"Unknown SFX preset: {name}")


def _custom_index_path(root: Path) -> Path:
    return root / "sfx_library" / "custom" / "index.json"


def load_custom_sfx(root: Path) -> list[dict[str, Any]]:
    idx_path = _custom_index_path(root)
    if not idx_path.exists():
        return []
    try:
        data = json.loads(idx_path.read_text(encoding="utf-8"))
        return [item for item in data if (root / "sfx_library" / "custom" / item["file"]).exists()]
    except (json.JSONDecodeError, OSError, KeyError):
        return []


def save_custom_sfx(root: Path, items: list[dict[str, Any]]) -> None:
    idx_path = _custom_index_path(root)
    idx_path.parent.mkdir(parents=True, exist_ok=True)
    idx_path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def list_all_sfx(root: Path) -> list[dict[str, Any]]:
    custom = load_custom_sfx(root)
    custom_ids = {c["id"] for c in custom}
    result: list[dict[str, Any]] = []
    for c in custom:
        result.append({
            **c,
            "source": "custom",
        })
    for b in BUILTIN_SFX_CATALOG:
        if b["id"] in custom_ids:
            continue
        result.append({
            **b,
            "source": "builtin",
        })
    return result


def resolve_sfx_id(root: Path, query: str) -> str | None:
    q = query.strip().lower()
    if not q:
        return None
    q_slug = re.sub(r"[\s\-]+", "_", q)

    # Check custom uploaded SFX first
    for item in load_custom_sfx(root):
        aliases = [item["id"].lower(), item.get("label", "").lower()] + [a.lower() for a in item.get("aliases", [])]
        if q in aliases or q_slug in aliases:
            return item["id"]

    # Check built-in catalog
    for item in BUILTIN_SFX_CATALOG:
        aliases = [item["id"].lower(), item["label"].lower()] + [a.lower() for a in item.get("aliases", [])]
        if q in aliases or q_slug in aliases:
            return item["id"]

    # Partial match fallback
    for item in list_all_sfx(root):
        candidates = [item["id"].lower(), item.get("label", "").lower()] + [a.lower() for a in item.get("aliases", [])]
        if any(q in c or c in q for c in candidates if len(c) >= 3):
            return item["id"]
    return None


def get_sfx_wav_path(root: Path, sfx_id: str) -> Path | None:
    """Return a 48 kHz mono PCM WAV path for any custom or built-in SFX (cached)."""
    custom_dir = root / "sfx_library" / "custom"
    cache_dir = root / "sfx_library" / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)

    for item in load_custom_sfx(root):
        if item["id"] == sfx_id:
            src = custom_dir / item["file"]
            out_wav = cache_dir / f"custom_{sfx_id}.wav"
            if not out_wav.exists() or out_wav.stat().st_mtime < src.stat().st_mtime:
                subprocess.run(
                    [
                        "ffmpeg", "-y", "-v", "error",
                        "-i", str(src),
                        "-ac", "1", "-ar", str(SR),
                        "-c:a", "pcm_s16le",
                        str(out_wav),
                    ],
                    check=True,
                )
            return out_wav

    builtin_ids = {b["id"] for b in BUILTIN_SFX_CATALOG}
    if sfx_id not in builtin_ids:
        return None
    out_wav = cache_dir / f"builtin_{sfx_id}.wav"
    if not out_wav.exists():
        samples = generate_sfx_samples(sfx_id, seed=42)
        _write_wav(out_wav, samples, sr=SR)
    return out_wav


def get_sfx_samples(root: Path, sfx_id: str) -> list[float] | None:
    wav_path = get_sfx_wav_path(root, sfx_id)
    if not wav_path:
        return None
    return _read_wav_mono_float(wav_path)

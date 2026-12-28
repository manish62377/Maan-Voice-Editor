"""Hindi + English Multi-Character Script Parser.

Parses scripts like:
  [कैरेक्टर 1 - गुस्से में]: तुमने यह क्या किया? [SFX: थप्पड़] [कैरेक्टर 2 - रोते हुए, धीमे]: मैंने जानबूझकर नहीं किया!

Also supports:
  - English tags: [Villain - angry, fast]: Stop right there! [SFX: door_slam]
  - Pauses: [PAUSE: 0.6] or [रुकें: 1.0]
  - Standalone SFX lines: [SFX: brake_screech]
  - Multiple emotions separated by commas: [रोते हुए, धीमे]
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .sfx_engine import resolve_sfx_id

# Emotion presets: pitch delta (Hz), rate delta (%), volume delta (%), pause after (ms), extra ffmpeg filter
EMOTION_RULES: list[dict[str, Any]] = [
    {
        "id": "angry",
        "label": "गुस्से में",
        "keywords": ["गुस्से में", "गुस्सा", "क्रोध", "angry", "rage", "furious", "चिल्लाते", "shout", "तेज़ गुस्सा"],
        "pitch_hz": 8,
        "rate_pct": 14,
        "volume_pct": 12,
        "pause_ms": 140,
        "fx": "acompressor=threshold=-24dB:ratio=4.5:attack=3:release=45,equalizer=f=2800:t=q:w=1.2:g=3.2",
    },
    {
        "id": "love",
        "label": "प्यार से",
        "keywords": ["प्यार से", "प्यार", "रोमांटिक", "नरमी", "love", "soft", "romantic", "tender", "gentle"],
        "pitch_hz": -3,
        "rate_pct": -10,
        "volume_pct": -6,
        "pause_ms": 280,
        "fx": "equalizer=f=220:t=q:w=1.0:g=2.5,highshelf=f=7000:g=-1.8",
    },
    {
        "id": "sad",
        "label": "रोते हुए / उदास",
        "keywords": ["रोते हुए", "रोकर", "उदास", "दुख", "दुखी", "sad", "cry", "crying", "sobbing", "भावुक"],
        "pitch_hz": -6,
        "rate_pct": -16,
        "volume_pct": -8,
        "pause_ms": 340,
        "fx": "tremolo=f=5.8:d=0.22,lowpass=f=5600",
    },
    {
        "id": "slow",
        "label": "धीमे",
        "keywords": ["धीमे", "धीरे", "slow", "calm", "शांत", "आराम से"],
        "pitch_hz": -2,
        "rate_pct": -18,
        "volume_pct": -4,
        "pause_ms": 280,
        "fx": "",
    },
    {
        "id": "whisper",
        "label": "फुसफुसाते हुए",
        "keywords": ["फुसफुसा", "धीरे से", "whisper", "secret", "हल्के"],
        "pitch_hz": 4,
        "rate_pct": -12,
        "volume_pct": -22,
        "pause_ms": 260,
        "fx": "highpass=f=280,highshelf=f=5000:g=2.8,lowpass=f=7800",
    },
    {
        "id": "fast",
        "label": "तेज़ / जोश में",
        "keywords": ["तेज़", "तेज", "जल्दी", "जोश", "उत्साह", "fast", "excited", "energetic", "urgent", "rush"],
        "pitch_hz": 6,
        "rate_pct": 22,
        "volume_pct": 6,
        "pause_ms": 110,
        "fx": "equalizer=f=3600:t=q:w=1.1:g=2.5",
    },
    {
        "id": "scared",
        "label": "डरे हुए",
        "keywords": ["डर", "डरे हुए", "घबराते", "घबराकर", "scared", "fear", "nervous", "काँपते", "terrified"],
        "pitch_hz": 12,
        "rate_pct": 10,
        "volume_pct": -4,
        "pause_ms": 240,
        "fx": "tremolo=f=7.5:d=0.18",
    },
    {
        "id": "happy",
        "label": "खुश / हँसते हुए",
        "keywords": ["खुश", "हँसते", "हंसते", "मज़ाक", "मजाक", "happy", "laugh", "cheerful", "smile"],
        "pitch_hz": 10,
        "rate_pct": 8,
        "volume_pct": 5,
        "pause_ms": 180,
        "fx": "equalizer=f=4200:t=q:w=1.2:g=2.2",
    },
    {
        "id": "deep",
        "label": "भारी / गंभीर",
        "keywords": ["भारी", "गंभीर", "डरावना", "खतरनाक", "रहस्य", "deep", "serious", "horror", "villain", "dark", "suspense"],
        "pitch_hz": -14,
        "rate_pct": -10,
        "volume_pct": 4,
        "pause_ms": 260,
        "fx": "equalizer=f=135:t=q:w=1.0:g=4.0,equalizer=f=320:t=q:w=1.1:g=-2.0",
    },
    {
        "id": "normal",
        "label": "नॉर्मल",
        "keywords": ["नॉर्मल", "सामान्य", "normal", "neutral"],
        "pitch_hz": 0,
        "rate_pct": 0,
        "volume_pct": 0,
        "pause_ms": 200,
        "fx": "",
    },
]

# Matches any speaker header like [कैरेक्टर 1 - गुस्से में]: OR [Raj]:
# OR inline SFX/PAUSE tags like [SFX: थप्पड़], [PAUSE: 0.5]
TOKEN_RE = re.compile(
    r"(\[(?:SFX|साउंड|SOUND)\s*:\s*[^\]]+\]"
    r"|\[(?:PAUSE|रुकें|पॉज़|GAP)\s*:\s*[^\]]+\]"
    r"|\[[^\]]+\]\s*[:：])",
    re.IGNORECASE,
)


def resolve_character(raw_name: str, characters: list[dict[str, Any]]) -> dict[str, Any] | None:
    name = raw_name.strip().lower()
    if not name:
        return None
    for ch in characters:
        candidates = [ch["id"].lower(), ch["name"].lower()] + [a.lower() for a in ch.get("aliases", [])]
        if name in candidates:
            return ch
    for ch in characters:
        candidates = [ch["id"].lower(), ch["name"].lower()] + [a.lower() for a in ch.get("aliases", [])]
        if any(name in c or c in name for c in candidates if len(c) >= 2):
            return ch
    return None


def parse_emotions(raw_emotion: str) -> dict[str, Any]:
    raw = raw_emotion.strip().lower()
    if not raw:
        return {
            "ids": ["normal"],
            "labels": ["नॉर्मल"],
            "pitch_hz": 0,
            "rate_pct": 0,
            "volume_pct": 0,
            "pause_ms": 200,
            "fx_chain": [],
        }

    parts = [p.strip() for p in re.split(r"[,/|;+]+", raw) if p.strip()]
    matched_ids: list[str] = []
    matched_labels: list[str] = []
    pitch_hz = 0
    rate_pct = 0
    volume_pct = 0
    pause_ms: list[int] = []
    fx_chain: list[str] = []

    for part in parts:
        found = False
        for rule in EMOTION_RULES:
            if any(kw in part or part in kw for kw in rule["keywords"]):
                if rule["id"] not in matched_ids:
                    matched_ids.append(rule["id"])
                    matched_labels.append(rule["label"])
                    pitch_hz += rule["pitch_hz"]
                    rate_pct += rule["rate_pct"]
                    volume_pct += rule["volume_pct"]
                    pause_ms.append(rule["pause_ms"])
                    if rule["fx"]:
                        fx_chain.append(rule["fx"])
                found = True
                break
        if not found:
            # Allow raw custom numeric pitch/rate tweaks? Keep label visible.
            matched_labels.append(part)

    # Clamp combined shifts so voices stay natural
    return {
        "ids": matched_ids or ["normal"],
        "labels": matched_labels or ["नॉर्मल"],
        "pitch_hz": max(-45, min(55, pitch_hz)),
        "rate_pct": max(-40, min(45, rate_pct)),
        "volume_pct": max(-35, min(20, volume_pct)),
        "pause_ms": int(sum(pause_ms) / len(pause_ms)) if pause_ms else 200,
        "fx_chain": fx_chain,
    }


def parse_script(
    script_text: str,
    characters: list[dict[str, Any]],
    root: Path,
    default_pause_ms: int = 220,
) -> dict[str, Any]:
    """Parse raw Hindi/English script into ordered timeline events."""
    events: list[dict[str, Any]] = []
    warnings: list[str] = []

    if not script_text or not script_text.strip():
        return {"events": [], "warnings": ["स्क्रिप्ट खाली है।"], "stats": {"dialogues": 0, "sfx": 0, "pauses": 0}}

    parts = TOKEN_RE.split(script_text.strip())
    current_char: dict[str, Any] = characters[0] if characters else {
        "id": "char_1",
        "name": "कैरेक्टर 1",
        "edge_voice": "hi-IN-MadhurNeural",
        "base_pitch_hz": 0,
        "base_rate_pct": 4,
        "eq_preset": "crisp_hero",
        "language": "hi",
        "mode": "edge",
        "color": "#38bdf8",
    }
    current_emotion = parse_emotions("")

    for raw_part in parts:
        part = raw_part.strip()
        if not part:
            continue

        # 1) Inline SFX tag
        sfx_match = re.match(r"^\[(?:SFX|साउंड|SOUND)\s*:\s*([^\]]+)\]$", part, re.IGNORECASE)
        if sfx_match:
            raw_sfx = sfx_match.group(1).strip()
            # Support optional gain syntax: थप्पड़ @ 0.9
            gain = 0.9
            if "@" in raw_sfx:
                name_part, gain_part = raw_sfx.rsplit("@", 1)
                raw_sfx = name_part.strip()
                try:
                    gain = max(0.1, min(1.5, float(gain_part.strip())))
                except ValueError:
                    gain = 0.9
            resolved = resolve_sfx_id(root, raw_sfx)
            if not resolved:
                warnings.append(f"SFX नहीं मिला: '{raw_sfx}' (लाइब्रेरी से अपलोड करें या सही नाम चुनें)")
                continue
            events.append({
                "type": "sfx",
                "sfx_id": resolved,
                "raw_name": raw_sfx,
                "gain": gain,
            })
            continue

        # 2) Inline PAUSE tag
        pause_match = re.match(r"^\[(?:PAUSE|रुकें|पॉज़|GAP)\s*:\s*([^\]]+)\]$", part, re.IGNORECASE)
        if pause_match:
            val_str = pause_match.group(1).strip().lower().replace("ms", "").replace("s", "")
            try:
                val = float(val_str)
                ms = int(val if "ms" in pause_match.group(1).lower() else val * 1000)
                ms = max(50, min(5000, ms))
            except ValueError:
                ms = 500
            events.append({"type": "pause", "duration_ms": ms})
            continue

        # 3) Speaker tag [Character - emotion]:
        speaker_match = re.match(r"^\[([^\]]+)\]\s*[:：]$", part)
        if speaker_match:
            inside = speaker_match.group(1).strip()
            if re.search(r"\s[-–—]\s", inside):
                c_raw, e_raw = re.split(r"\s[-–—]\s", inside, maxsplit=1)
            elif "-" in inside:
                c_raw, e_raw = inside.split("-", 1)
            else:
                c_raw, e_raw = inside, ""
            found = resolve_character(c_raw, characters)
            if found:
                current_char = found
            else:
                warnings.append(f"कैरेक्टर '{c_raw.strip()}' नहीं मिला — डिफ़ॉल्ट '{current_char['name']}' इस्तेमाल होगा।")
            current_emotion = parse_emotions(e_raw)
            continue

        # 4) Dialogue text
        text = re.sub(r"\s+", " ", part).strip()
        if not text:
            continue
        events.append({
            "type": "dialogue",
            "character_id": current_char["id"],
            "character_name": current_char["name"],
            "color": current_char.get("color", "#38bdf8"),
            "emotion_ids": current_emotion["ids"],
            "emotion_labels": current_emotion["labels"],
            "text": text,
            "pitch_hz": current_char.get("base_pitch_hz", 0) + current_emotion["pitch_hz"],
            "rate_pct": current_char.get("base_rate_pct", 0) + current_emotion["rate_pct"],
            "volume_pct": current_emotion["volume_pct"],
            "pause_after_ms": current_emotion.get("pause_ms", default_pause_ms),
            "fx_chain": list(current_emotion.get("fx_chain", [])),
        })

    stats = {
        "dialogues": sum(1 for e in events if e["type"] == "dialogue"),
        "sfx": sum(1 for e in events if e["type"] == "sfx"),
        "pauses": sum(1 for e in events if e["type"] == "pause"),
    }
    return {"events": events, "warnings": warnings, "stats": stats}

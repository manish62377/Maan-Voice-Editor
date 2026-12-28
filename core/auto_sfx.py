"""Smart Pro Auto-SFX Director (rule-based, 100% free & offline).

Automatically inserts micro-SFX cues at exact millisecond positions using real
pro-editor rules:
  - Anticipation pause (~100 ms silence before heavy impacts: slap, punch, boom)
  - Reaction breath before emotional shifts (angry, scared, sad)
  - Explainer beat cues (whoosh, click, pop, chime) for Professor-How pacing
  - Mystery cues (dramatic_hit, pulse, tick, wind_rush)
  - Returns human-readable `reasons` explaining WHY each SFX was placed so users
    can learn pro editing directly from every render!
"""

from __future__ import annotations

import re
from typing import Any

# Action & human-reaction keyword map -> (sfx_id, label, gain, offset_ms, reason)
SFX_RULES: list[tuple[list[str], str, str, float, int, str]] = [
    (["sneeze", "achoo", "छींक"], "breath_puff", "Breath/Sneeze", 0.75, -80, "Human reaction cue before sneeze beat"),
    (["cough", "खाँस", "खांस"], "breath_puff", "Breath/Cough", 0.7, -60, "Short reaction puff for cough beat"),
    (["gasp", "shock", "shocked", "हैरान", "चौंक"], "breath_puff", "Gasp/Breath", 0.65, -140, "Shock inhale anticipation before line"),
    (["sigh", "आह", "साँस", "सांस"], "breath_puff", "Sigh", 0.55, -100, "Soft exhale sigh for emotion"),
    (["slap", "slapped", "थप्पड़", "चाँटा", "चांटा"], "slap", "Slap", 0.98, -25, "Hard impact snap synced right on slap word"),
    (["punch", "hit", "मुक्का", "पंच", "घूँसा"], "punch", "Punch", 0.95, -20, "Low-mid body punch on hit action"),
    (["chair", "कुर्सी"], "chair_fall", "Chair Fall", 0.90, 0, "Wood clatter foley on chair action"),
    (["door", "slam", "दरवाज़ा", "दरवाजा"], "door_slam", "Door Slam", 0.92, -30, "Heavy slam overlap for realism"),
    (["brake", "drift", "skid", "tire", "ब्रेक", "ड्रिफ्ट", "गाड़ी"], "brake_screech", "Car Brake", 0.85, -40, "Tire screech cue for vehicle stop"),
    (["glass", "shatter", "काँच", "कांच", "शीशा"], "glass_break", "Glass Break", 0.90, 0, "Sharp crystal shatter transient"),
    (["boom", "blast", "explosion", "धमाका", "बम"], "boom", "Boom", 0.95, -20, "Sub-bass boom impact hit"),
    (["footstep", "steps", "walk", "कदम"], "footsteps", "Footsteps", 0.70, 0, "Movement footsteps ambience"),
    (["clap", "applause", "ताली"], "clap", "Clap", 0.80, 0, "Sharp hand clap accent"),
    (["heart", "pulse", "scared", "दिल", "धड़कन"], "pulse", "Heartbeat", 0.78, -60, "Tension double-thump heartbeat"),
    (["tick", "clock", "time", "seconds", "घड़ी", "समय", "टिक"], "tick", "Clock Tick", 0.60, 0, "Time pressure clock tick"),
    (["phone", "call", "ring", "message", "notify", "फोन", "कॉल"], "notify", "Notification", 0.75, 0, "Clean phone/message ding"),
    (["cash", "money", "dollar", "coin", "price", "पैसा", "रुपये", "करोड़"], "cash_register", "Cash Register", 0.82, 0, "Value/money payoff ping"),
    (["robot", "machine", "engine", "gear", "system", "मशीन", "गियर", "रोबोट"], "servo_buzz", "Servo Buzz", 0.68, 0, "Mechanical servo motion cue"),
    (["fire", "flame", "heat", "burn", "आग", "गर्मी"], "fire_roar", "Fire Roar", 0.70, -40, "Warm combustion texture"),
    (["wind", "storm", "speed", "तूफ़ान", "हवा"], "wind_rush", "Wind Rush", 0.62, -60, "Atmospheric motion air bed"),
    (["do you know", "secret", "mystery", "twist", "क्या आप जानते", "रहस्य"], "dramatic_hit", "Dramatic Hit", 0.85, -80, "Hook/twist tension sting"),
    (["answer", "solution", "idea", "fact", "reason", "जवाब", "तरीका", "आइडिया"], "chime", "Chime / Ding", 0.75, -30, "Payoff reveal ding"),
    (["click", "tap", "button", "press", "क्लिक"], "double_click", "Double Click", 0.72, 0, "UI/interaction precision click"),
]


def auto_direct_clips(
    clips: list[dict[str, Any]],
    style: str = "explainer",
) -> dict[str, Any]:
    """Take existing voice clips and return enriched clips with auto-placed Micro-SFX + reasons."""
    voice_clips = sorted([c for c in clips if c.get("track") == "voice"], key=lambda x: x.get("start_ms", 0))
    if not voice_clips:
        return {"clips": list(clips), "added": 0, "reasons": []}

    new_clips: list[dict[str, Any]] = []
    reasons: list[str] = []
    sfx_count = 0
    cursor_shift = 0

    for i, vc in enumerate(voice_clips):
        c = dict(vc)
        text = str(c.get("text") or "")
        low = text.lower()
        emo = str(c.get("emotion_id") or "normal").lower()
        start = int(c.get("start_ms", 0)) + cursor_shift
        dur = int(c.get("duration_ms", 1800))

        # 1) Hook sting at opening line in mystery/explainer style
        if i == 0 and style in ("mystery", "explainer"):
            sid = "dramatic_hit" if style == "mystery" else "whoosh"
            lbl = "Dramatic Hit" if style == "mystery" else "Whoosh"
            new_clips.append({
                "id": f"auto_sfx_{sfx_count}",
                "track": "sfx",
                "start_ms": max(0, start - 60),
                "duration_ms": 950 if style == "mystery" else 340,
                "sfx_id": sid,
                "label": lbl,
                "gain": 0.72 if style == "mystery" else 0.58,
            })
            reasons.append(f"0.0s → [{lbl}] Opening hook grab ({style} mode)")
            sfx_count += 1

        # 2) Emotional lead-in breath before angry/sad/scared lines
        if emo in ("angry", "sad", "scared") and i > 0:
            new_clips.append({
                "id": f"auto_sfx_{sfx_count}",
                "track": "sfx",
                "start_ms": max(0, start - 180),
                "duration_ms": 380,
                "sfx_id": "breath_puff",
                "label": "Breath Cue",
                "gain": 0.38 if emo == "sad" else 0.48,
            })
            reasons.append(f"{start/1000:.2f}s → [Breath Cue] Soft lead-in before '{emo}' emotion")
            sfx_count += 1

        # 3) Keyword-driven exact-position SFX
        matched_line = False
        for kws, sfx_id, label, gain, offset_ms, why in SFX_RULES:
            hit_kw = next((k for k in kws if k in low), None)
            if not hit_kw:
                continue
            matched_line = True
            # Anticipation gap before heavy hits
            if sfx_id in ("slap", "punch", "boom", "dramatic_hit"):
                cursor_shift += 90
                start += 90
            rel_pos = low.find(hit_kw) / max(1, len(low))
            pos_ms = max(0, int(start + dur * rel_pos + offset_ms))
            new_clips.append({
                "id": f"auto_sfx_{sfx_count}",
                "track": "sfx",
                "start_ms": pos_ms,
                "duration_ms": 550,
                "sfx_id": sfx_id,
                "label": label,
                "gain": gain,
            })
            reasons.append(f"{pos_ms/1000:.2f}s → [{label}] on '{hit_kw}' — {why}")
            sfx_count += 1
            break  # Keep clean density (1 primary foley per line)

        # 4) Subtle Professor-How pacing cue if no keyword hit
        if not matched_line and style == "explainer" and i > 0:
            sid = "pop" if i % 2 == 1 else "click"
            lbl = "Pop" if sid == "pop" else "Click"
            new_clips.append({
                "id": f"auto_sfx_{sfx_count}",
                "track": "sfx",
                "start_ms": max(0, start - 50),
                "duration_ms": 90,
                "sfx_id": sid,
                "label": lbl,
                "gain": 0.42,
            })
            reasons.append(f"{start/1000:.2f}s → [{lbl}] Keeps explainer rhythm crisp (no dead air)")
            sfx_count += 1
        elif not matched_line and style == "mystery" and i > 0:
            new_clips.append({
                "id": f"auto_sfx_{sfx_count}",
                "track": "sfx",
                "start_ms": max(0, start - 80),
                "duration_ms": 650,
                "sfx_id": "pulse",
                "label": "Heartbeat",
                "gain": 0.45,
            })
            reasons.append(f"{start/1000:.2f}s → [Heartbeat] Maintains suspense tension")
            sfx_count += 1

        c["start_ms"] = start
        new_clips.append(c)

    new_clips.sort(key=lambda x: x.get("start_ms", 0))
    return {"clips": new_clips, "added": sfx_count, "reasons": reasons}

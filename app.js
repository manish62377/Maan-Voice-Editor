/* Multi-Voice Studio v2 — English UI (supports English, Hindi & Hinglish scripts) */
(() => {
  "use strict";

  const DEFAULT_CHARACTERS = [
    { id: "char_1", name: "Character 1", aliases: ["character 1", "char 1", "कैरेक्टर 1", "hero", "arjun"], role: "Hero / Lead Male Voice", language: "hi", mode: "edge", edge_voice: "hi-IN-MadhurNeural", base_pitch_hz: 0, base_rate_pct: 4, eq_preset: "crisp_hero", color: "#00e5d4" },
    { id: "char_2", name: "Character 2", aliases: ["character 2", "char 2", "कैरेक्टर 2", "heroine", "priya"], role: "Heroine / Lead Female Voice", language: "hi", mode: "edge", edge_voice: "hi-IN-SwaraNeural", base_pitch_hz: 2, base_rate_pct: 2, eq_preset: "warm_clean", color: "#f472b6" },
    { id: "narrator", name: "Narrator", aliases: ["narrator", "नैरेटर", "storyteller"], role: "Deep Documentary / Mystery", language: "hi", mode: "edge", edge_voice: "hi-IN-MadhurNeural", base_pitch_hz: -10, base_rate_pct: 6, eq_preset: "broadcast_deep", color: "#fbbf24" },
    { id: "villain", name: "Villain", aliases: ["villain", "विलेन", "boss"], role: "Heavy Dark Boss Voice", language: "hi", mode: "edge", edge_voice: "hi-IN-MadhurNeural", base_pitch_hz: -26, base_rate_pct: -6, eq_preset: "villain_heavy", color: "#ef4444" },
    { id: "kid", name: "Kid", aliases: ["kid", "child", "बच्चा"], role: "Playful Bright Kid Voice", language: "hi", mode: "edge", edge_voice: "hi-IN-SwaraNeural", base_pitch_hz: 42, base_rate_pct: 12, eq_preset: "kid_bright", color: "#34d399" },
    { id: "elder", name: "Elder", aliases: ["elder", "grandpa", "दादाजी"], role: "Calm Warm Elder Male", language: "hi", mode: "edge", edge_voice: "hi-IN-MadhurNeural", base_pitch_hz: -18, base_rate_pct: -14, eq_preset: "elder_warm", color: "#a78bfa" },
    { id: "host_energy", name: "Fact Host", aliases: ["host", "होस्ट", "energetic"], role: "Fast Energetic Shorts Host", language: "hi", mode: "edge", edge_voice: "hi-IN-MadhurNeural", base_pitch_hz: 6, base_rate_pct: 18, eq_preset: "energy_crunchy", color: "#fb923c" },
    { id: "dadi", name: "Mom / Grandma", aliases: ["mom", "grandma", "दादी", "माँ"], role: "Warm Motherly Female", language: "hi", mode: "edge", edge_voice: "hi-IN-SwaraNeural", base_pitch_hz: -14, base_rate_pct: -8, eq_preset: "elder_warm", color: "#c084fc" },
    { id: "comic", name: "Comic Friend", aliases: ["comic", "friend", "funny", "दोस्त"], role: "Playful Funny Sidekick", language: "hi", mode: "edge", edge_voice: "hi-IN-MadhurNeural", base_pitch_hz: 18, base_rate_pct: 14, eq_preset: "bright_pop", color: "#2dd4bf" },
    { id: "en_male", name: "Alex (EN)", aliases: ["alex", "english male"], role: "Indian-English Tech Explainer", language: "en", mode: "edge", edge_voice: "en-IN-PrabhatNeural", base_pitch_hz: -2, base_rate_pct: 5, eq_preset: "crisp_hero", color: "#60a5fa" },
    { id: "en_female", name: "Meera (EN)", aliases: ["meera", "english female"], role: "Expressive Indian-English Guide", language: "en", mode: "edge", edge_voice: "en-IN-NeerjaExpressiveNeural", base_pitch_hz: 0, base_rate_pct: 4, eq_preset: "warm_clean", color: "#f9a8d4" },
    { id: "ai_bot", name: "Robot / AI", aliases: ["robot", "ai", "रोबोट"], role: "Futuristic AI Assistant", language: "en", mode: "edge", edge_voice: "en-IN-PrabhatNeural", base_pitch_hz: 4, base_rate_pct: 0, eq_preset: "robot_fx", color: "#22d3ee" },
  ];

  const EMOTIONS = [
    { id: "normal", label: "Normal", kw: ["normal", "neutral", "नॉर्मल"], pitch_hz: 0, rate_pct: 0 },
    { id: "angry", label: "Angry", kw: ["angry", "rage", "shout", "गुस्सा", "गुस्से"], pitch_hz: 8, rate_pct: 14 },
    { id: "love", label: "Soft / Love", kw: ["love", "soft", "gentle", "प्यार"], pitch_hz: -3, rate_pct: -10 },
    { id: "sad", label: "Sad / Crying", kw: ["sad", "cry", "crying", "रोते", "उदास"], pitch_hz: -6, rate_pct: -16 },
    { id: "slow", label: "Slow / Calm", kw: ["slow", "calm", "धीमे", "शांत"], pitch_hz: -2, rate_pct: -18 },
    { id: "whisper", label: "Whisper", kw: ["whisper", "secret", "फुसफुसा"], pitch_hz: 4, rate_pct: -12 },
    { id: "fast", label: "Fast / Excited", kw: ["fast", "excited", "urgent", "तेज़", "जोश"], pitch_hz: 6, rate_pct: 22 },
    { id: "scared", label: "Scared", kw: ["scared", "fear", "डर", "घबरा"], pitch_hz: 12, rate_pct: 10 },
    { id: "happy", label: "Happy / Laugh", kw: ["happy", "laugh", "खुश", "हँस"], pitch_hz: 10, rate_pct: 8 },
    { id: "deep", label: "Deep / Suspense", kw: ["deep", "serious", "horror", "suspense", "गंभीर", "भारी"], pitch_hz: -14, rate_pct: -10 },
  ];

  const DEFAULT_SFX = [
    { id: "slap", label: "Slap", category: "action", duration: 0.28, kw: ["slap", "slapped", "थप्पड़", "चाँटा", "मारा"] },
    { id: "punch", label: "Punch", category: "action", duration: 0.34, kw: ["punch", "hit", "मुक्का", "पंच"] },
    { id: "chair_fall", label: "Chair Fall", category: "foley", duration: 0.92, kw: ["chair", "कुर्सी"] },
    { id: "door_slam", label: "Door Slam", category: "foley", duration: 0.68, kw: ["door", "slam", "दरवाज़ा", "दरवाजा"] },
    { id: "brake_screech", label: "Car Brake", category: "vehicle", duration: 1.15, kw: ["brake", "drift", "skid", "tire", "ब्रेक", "ड्रिफ्ट"] },
    { id: "glass_break", label: "Glass Break", category: "foley", duration: 0.85, kw: ["glass", "shatter", "काँच", "कांच"] },
    { id: "boom", label: "Boom / Blast", category: "cinematic", duration: 0.72, kw: ["boom", "blast", "explosion", "धमाका", "बम"] },
    { id: "dramatic_hit", label: "Dramatic Hit", category: "cinematic", duration: 1.10, kw: ["dramatic", "suspense", "twist", "do you know", "क्या आप जानते"] },
    { id: "whoosh", label: "Whoosh", category: "transition", duration: 0.34, kw: ["whoosh", "swipe", "fast", "वूश"] },
    { id: "swoosh_deep", label: "Deep Swoosh", category: "transition", duration: 0.65, kw: ["swoosh", "स्विश"] },
    { id: "thud", label: "Heavy Thud", category: "foley", duration: 0.42, kw: ["thud", "drop", "fell", "धम्म"] },
    { id: "footsteps", label: "Footsteps", category: "foley", duration: 1.05, kw: ["footstep", "steps", "walk", "कदम"] },
    { id: "clap", label: "Clap", category: "human", duration: 0.26, kw: ["clap", "applause", "ताली"] },
    { id: "breath_puff", label: "Sigh / Breath", category: "human", duration: 0.48, kw: ["sigh", "breath", "आह", "साँस"] },
    { id: "pulse", label: "Heartbeat", category: "human", duration: 0.65, kw: ["heart", "pulse", "दिल", "धड़कन"] },
    { id: "pop", label: "Pop", category: "ui", duration: 0.09, kw: ["pop", "पॉप"] },
    { id: "click", label: "Click", category: "ui", duration: 0.05, kw: ["click", "क्लिक"] },
    { id: "double_click", label: "Double Click", category: "ui", duration: 0.16, kw: ["double click", "mouse", "डबल क्लिक"] },
    { id: "tick", label: "Clock Tick", category: "ui", duration: 0.06, kw: ["tick", "clock", "टिक", "घड़ी"] },
    { id: "chime", label: "Chime / Ding", category: "ui", duration: 0.72, kw: ["chime", "ding", "idea", "answer", "डिंग", "घंटी"] },
    { id: "notify", label: "Notification", category: "ui", duration: 0.45, kw: ["phone", "ring", "call", "notify", "फोन"] },
    { id: "cash_register", label: "Cash Register", category: "ui", duration: 0.62, kw: ["cash", "money", "dollar", "coin", "पैसा", "रुपये"] },
    { id: "servo_buzz", label: "Servo / Robot", category: "tech", duration: 0.38, kw: ["robot", "servo", "gear", "machine", "मशीन"] },
    { id: "fire_roar", label: "Fire Roar", category: "nature", duration: 1.35, kw: ["fire", "flame", "आग"] },
    { id: "wind_rush", label: "Wind Rush", category: "nature", duration: 1.50, kw: ["wind", "storm", "तूफ़ान"] },
  ];

  const DEMO_DRAMA = `[Character 1 - angry]: What did you just do? I slapped him right there!
[Character 2 - sad, slow]: I didn't mean to, the chair fell and the door slammed shut!`;

  const DEMO_FACT = `[Narrator - deep]: Do you know why car tires screech when you hit the brake suddenly?
[Fact Host - fast]: The answer is friction and extreme heat! Like a machine, the rubber locks and grinds!
[Robot / AI - normal]: That is why modern cars use anti-lock braking systems.`;

  const DEMO_MYSTERY = `[Narrator - deep]: At midnight, the phone rang inside the locked room.
[Character 1 - scared]: I heard footsteps outside... my heart stopped!
[Villain - deep]: You thought you could hide the secret?`;

  function applySmartAutoSfx(voiceClips, style = "explainer") {
    const sorted = [...voiceClips].filter((c) => c.track === "voice").sort((a, b) => a.start_ms - b.start_ms);
    if (!sorted.length) return { clips: [...voiceClips], reasons: [], added: 0 };
    const out = [];
    const reasons = [];
    let shift = 0, added = 0;

    sorted.forEach((vc, i) => {
      const c = { ...vc, start_ms: Math.max(0, (vc.start_ms || 0) + shift) };
      const low = (c.text || "").toLowerCase();
      const emo = (c.emotion_id || "normal").toLowerCase();

      if (i === 0 && (style === "mystery" || style === "explainer")) {
        const sid = style === "mystery" ? "dramatic_hit" : "whoosh";
        const lbl = style === "mystery" ? "Dramatic Hit" : "Whoosh";
        out.push({ id: uid(), track: "sfx", start_ms: Math.max(0, c.start_ms - 60), duration_ms: sid === "dramatic_hit" ? 950 : 340, sfx_id: sid, label: lbl, gain: sid === "dramatic_hit" ? 0.72 : 0.58 });
        reasons.push(`0.00s → [${lbl}] Opening hook (${style} style)`);
        added++;
      }

      if (i > 0 && ["angry", "sad", "scared"].includes(emo)) {
        out.push({ id: uid(), track: "sfx", start_ms: Math.max(0, c.start_ms - 180), duration_ms: 380, sfx_id: "breath_puff", label: "Breath Cue", gain: emo === "sad" ? 0.38 : 0.48 });
        reasons.push(`${(c.start_ms / 1000).toFixed(2)}s → [Breath Cue] Emotional lead-in (${emo})`);
        added++;
      }

      let matched = false;
      for (const s of state.sfx) {
        const hit = (s.kw || [s.label]).find((k) => k && low.includes(k.toLowerCase()));
        if (!hit) continue;
        matched = true;
        if (["slap", "punch", "boom", "dramatic_hit"].includes(s.id)) {
          shift += 90; c.start_ms += 90;
        }
        const rel = low.indexOf(hit.toLowerCase()) / Math.max(1, low.length);
        const pos = Math.max(0, Math.round(c.start_ms + (c.duration_ms || 1600) * rel - 30));
        out.push({ id: uid(), track: "sfx", start_ms: pos, duration_ms: Math.round((s.duration || 0.5) * 1000), sfx_id: s.id, label: s.label, gain: 0.9 });
        reasons.push(`${(pos / 1000).toFixed(2)}s → [${s.label}] synced on '${hit}'`);
        added++;
        break;
      }

      if (!matched && i > 0 && style === "explainer") {
        const sid = i % 2 === 1 ? "pop" : "click";
        const lbl = sid === "pop" ? "Pop" : "Click";
        out.push({ id: uid(), track: "sfx", start_ms: Math.max(0, c.start_ms - 50), duration_ms: 90, sfx_id: sid, label: lbl, gain: 0.42 });
        reasons.push(`${(c.start_ms / 1000).toFixed(2)}s → [${lbl}] Keeps explainer rhythm crisp`);
        added++;
      } else if (!matched && i > 0 && style === "mystery") {
        out.push({ id: uid(), track: "sfx", start_ms: Math.max(0, c.start_ms - 80), duration_ms: 650, sfx_id: "pulse", label: "Heartbeat", gain: 0.45 });
        reasons.push(`${(c.start_ms / 1000).toFixed(2)}s → [Heartbeat] Maintains suspense tension`);
        added++;
      }

      out.push(c);
    });

    out.sort((a, b) => a.start_ms - b.start_ms);
    return { clips: out, reasons, added };
  }

  function renderReasonLog(reasons) {
    const box = $("aiReasonLog");
    if (!box) return;
    if (!reasons || !reasons.length) { box.innerHTML = ""; return; }
    box.innerHTML = `<strong>Why each Micro-SFX was placed:</strong>` + reasons.map((r) => `<div>• ${r}</div>`).join("");
  }

  const state = {
    theme: localStorage.getItem("mvs_theme") || "amoled",
    serverUrl: localStorage.getItem("mvs_server_url") || (location.protocol.startsWith("http") && !location.hostname.includes("android") ? "" : "http://127.0.0.1:8765"),
    connected: false,
    characters: [...DEFAULT_CHARACTERS],
    sfx: [...DEFAULT_SFX],
    bgm: [],
    localVoiceUrls: {},
    clips: [
      { id: "c1", track: "voice", start_ms: 100, duration_ms: 1900, character_id: "char_1", character_name: "Character 1", color: "#00e5d4", emotion_id: "angry", emotion_label: "Angry", text: "What did you just do?", pitch_hz: 8, rate_pct: 18 },
      { id: "s1", track: "sfx", start_ms: 2050, duration_ms: 280, sfx_id: "slap", label: "Slap", gain: 0.95 },
      { id: "c2", track: "voice", start_ms: 2380, duration_ms: 2400, character_id: "char_2", character_name: "Character 2", color: "#f472b6", emotion_id: "sad", emotion_label: "Sad / Crying", text: "I did not do it on purpose!", pitch_hz: -4, rate_pct: -14 },
      { id: "s2", track: "sfx", start_ms: 4850, duration_ms: 920, sfx_id: "chair_fall", label: "Chair Fall", gain: 0.9 },
    ],
    selectedClipId: null,
    videoFile: null,
    videoName: "",
    videoDurationMs: 0,
    pxPerSec: 80,
    playheadMs: 0,
    playing: false,
    playRaf: null,
    firedIds: new Set(),
    lastPlayTick: 0,
    pendingRefFile: null,
    audioCtx: null,
  };

  const $ = (id) => document.getElementById(id);
  const uid = () => "k_" + Math.random().toString(36).slice(2, 8);

  function fmtMs(ms) {
    const t = Math.max(0, Math.round(ms));
    return `${String(Math.floor(t / 60000)).padStart(2, "0")}:${String(Math.floor((t % 60000) / 1000)).padStart(2, "0")}.${String(t % 1000).padStart(3, "0")}`;
  }

  function toast(msg) {
    const el = $("toast");
    el.textContent = msg;
    el.classList.remove("hidden");
    clearTimeout(toast._t);
    toast._t = setTimeout(() => el.classList.add("hidden"), 2600);
  }
  function showLoader(msg) { $("loaderText").textContent = msg || "Processing..."; $("loader").classList.remove("hidden"); }
  function hideLoader() { $("loader").classList.add("hidden"); }

  function saveProjectLocal() { localStorage.setItem("mvs_v2_clips", JSON.stringify(state.clips)); }
  function loadProjectLocal() {
    try {
      const saved = JSON.parse(localStorage.getItem("mvs_v2_clips") || "null");
      if (Array.isArray(saved) && saved.length) state.clips = saved;
    } catch (_) {}
  }

  function applyTheme(t) {
    state.theme = t === "teal" ? "teal" : "amoled";
    document.documentElement.setAttribute("data-theme", state.theme);
    $("metaThemeColor").setAttribute("content", state.theme === "teal" ? "#031114" : "#000000");
    $("btnThemeToggle").textContent = state.theme === "teal" ? "Cyber Teal" : "AMOLED";
    document.querySelectorAll("[data-set-theme]").forEach((b) => b.classList.toggle("active", b.dataset.setTheme === state.theme));
    localStorage.setItem("mvs_theme", state.theme);
  }

  function apiBase() {
    const raw = (state.serverUrl || "").trim().replace(/\/+$/, "");
    if (raw) return raw;
    if (location.protocol.startsWith("http")) return "";
    return "http://127.0.0.1:8765";
  }

  async function apiFetch(path, opts = {}) {
    const res = await fetch(`${apiBase()}${path}`, opts);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
    return data;
  }

  function fileToBase64(file) {
    return new Promise((resolve, reject) => {
      const r = new FileReader();
      r.onload = () => resolve(String(r.result || "").split(",")[1] || "");
      r.onerror = reject;
      r.readAsDataURL(file);
    });
  }
  function resolveUrl(p) { return !p ? "" : p.startsWith("http") ? p : `${apiBase()}${p}`; }

  // ---- Offline Web Audio Foley Synth (25 SFX) ----
  function getCtx() {
    if (!state.audioCtx) state.audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    if (state.audioCtx.state === "suspended") state.audioCtx.resume();
    return state.audioCtx;
  }
  function noiseBuf(ctx, dur) {
    const len = Math.max(1, Math.floor(ctx.sampleRate * dur));
    const b = ctx.createBuffer(1, len, ctx.sampleRate);
    const d = b.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
    return b;
  }
  function playSynthSfx(id, gainVal = 0.9) {
    try {
      const ctx = getCtx(), now = ctx.currentTime;
      const m = ctx.createGain();
      m.gain.value = Math.max(0.05, Math.min(1.5, gainVal * (Number($("rngSfxVol").value) / 100 || 0.9)));
      m.connect(ctx.destination);
      const tone = (f1, f2, dur, type = "sine", v = 0.5, off = 0) => {
        const o = ctx.createOscillator(), g = ctx.createGain();
        o.type = type; o.frequency.setValueAtTime(f1, now + off);
        o.frequency.exponentialRampToValueAtTime(Math.max(20, f2), now + off + dur);
        g.gain.setValueAtTime(v, now + off); g.gain.exponentialRampToValueAtTime(0.001, now + off + dur);
        o.connect(g); g.connect(m); o.start(now + off); o.stop(now + off + dur + 0.02);
      };
      const nz = (dur, ft, fr, q = 1, v = 0.6, off = 0) => {
        const s = ctx.createBufferSource(); s.buffer = noiseBuf(ctx, dur);
        const f = ctx.createBiquadFilter(); f.type = ft; f.frequency.setValueAtTime(fr, now + off); f.Q.value = q;
        const g = ctx.createGain(); g.gain.setValueAtTime(v, now + off); g.gain.exponentialRampToValueAtTime(0.001, now + off + dur);
        s.connect(f); f.connect(g); g.connect(m); s.start(now + off);
      };
      if (id === "slap") { nz(0.14, "bandpass", 1900, 0.9, 0.95); tone(220, 68, 0.12, "triangle", 0.55); nz(0.12, "bandpass", 1400, 1, 0.22, 0.055); }
      else if (id === "punch") { tone(165, 42, 0.26, "sine", 0.95); nz(0.14, "bandpass", 750, 0.8, 0.7); }
      else if (id === "chair_fall") { [[0,160,0.85],[0.14,220,0.6],[0.28,300,0.4],[0.43,370,0.25]].forEach(([t,f,v])=>{tone(f,f*0.7,0.14,"triangle",v*0.55,t);nz(0.16,"bandpass",f*2.2,1.5,v*0.65,t);}); }
      else if (id === "door_slam") { tone(125,46,0.38,"sine",0.9); nz(0.28,"lowpass",650,1,0.85); nz(0.12,"bandpass",1200,1.2,0.3,0.07); }
      else if (id === "brake_screech") { tone(2050,1650,0.9,"sawtooth",0.2); tone(3020,2400,0.9,"sine",0.15); nz(0.9,"bandpass",2200,3,0.35); }
      else if (id === "glass_break") { nz(0.2,"highpass",2800,1,0.8); for(let i=0;i<10;i++) tone(2200+Math.random()*4000,1600,0.08,"triangle",0.18,Math.random()*0.35); }
      else if (id === "boom") { tone(140,34,0.65,"sine",1); nz(0.55,"lowpass",420,0.8,0.75); }
      else if (id === "dramatic_hit") { tone(110,36,0.95,"sawtooth",0.55); tone(147,147,0.9,"triangle",0.25); nz(0.75,"lowpass",520,1,0.5); }
      else if (id === "whoosh" || id === "swoosh_deep") { nz(id==="whoosh"?0.34:0.62,"bandpass",id==="whoosh"?900:420,1.2,0.7); if(id==="swoosh_deep") tone(95,40,0.6,"sine",0.45); }
      else if (id === "thud") { tone(98,35,0.35,"sine",0.95); nz(0.22,"lowpass",350,1,0.55); }
      else if (id === "footsteps") { [0,0.34,0.68].forEach((t)=>{tone(120,55,0.09,"sine",0.55,t);nz(0.08,"bandpass",680,1.2,0.45,t);}); }
      else if (id === "clap") { [0,0.012,0.024].forEach((t)=>nz(0.14,"bandpass",1500,0.9,0.65,t)); }
      else if (id === "double_click") { tone(2100,900,0.03,"square",0.35,0); tone(1750,800,0.03,"square",0.32,0.075); }
      else if (id === "click") tone(1900,700,0.04,"square",0.35);
      else if (id === "tick") tone(1250,900,0.04,"sine",0.45);
      else if (id === "pop") tone(520,190,0.085,"sine",0.65);
      else if (id === "chime") { tone(880,880,0.65,"sine",0.35); tone(1318.5,1318.5,0.6,"sine",0.25); }
      else if (id === "notify") { tone(784,784,0.22,"sine",0.4,0); tone(1046.5,1046.5,0.3,"sine",0.42,0.11); }
      else if (id === "cash_register") { nz(0.06,"highpass",2200,1,0.35); tone(1568,1568,0.5,"sine",0.38,0.06); tone(2093,2093,0.5,"sine",0.3,0.06); }
      else if (id === "servo_buzz") { tone(260,420,0.2,"sawtooth",0.22,0); tone(420,220,0.18,"sawtooth",0.22,0.18); }
      else if (id === "pulse") { tone(68,42,0.16,"sine",0.9,0); tone(64,38,0.16,"sine",0.65,0.2); }
      else if (id === "breath_puff") nz(0.42,"bandpass",950,0.7,0.45);
      else if (id === "fire_roar") nz(1.1,"lowpass",420,0.8,0.75);
      else if (id === "wind_rush") nz(1.2,"bandpass",520,0.7,0.55);
      else tone(600,300,0.18,"sine",0.5);
    } catch (_) {}
  }

  function previewSfx(sfxId, gainVal = 0.92) {
    const item = state.sfx.find((x) => x.id === sfxId);
    if (state.connected && item && item.source === "custom") {
      new Audio(resolveUrl(`/api/sfx/preview/${sfxId}`)).play().catch(() => playSynthSfx(sfxId, gainVal));
      return;
    }
    playSynthSfx(sfxId, gainVal);
  }

  function speakOffline(text, pitchHz = 0, ratePct = 0, lang = "hi-IN") {
    const pitch = Math.max(0.55, Math.min(1.85, 1 + pitchHz / 65));
    const rate = Math.max(0.6, Math.min(1.8, 1 + ratePct / 100));
    if (window.AndroidBridge && typeof window.AndroidBridge.speak === "function") {
      window.AndroidBridge.speak(text, pitch, rate, lang);
      return;
    }
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.lang = lang; u.pitch = pitch; u.rate = rate;
      window.speechSynthesis.speak(u);
    }
  }

  function totalDurationMs() {
    const maxClip = state.clips.reduce((m, c) => Math.max(m, (c.start_ms || 0) + (c.duration_ms || 500)), 0);
    return Math.max(10000, state.videoDurationMs || 0, maxClip + 1000);
  }

  function renderTimeline() {
    const totMs = totalDurationMs();
    const widthPx = Math.max(320, Math.ceil((totMs / 1000) * state.pxPerSec));
    $("tlInner").style.width = `${widthPx + 68}px`;
    $("lblTotTime").textContent = fmtMs(totMs);
    $("lblCurTime").textContent = fmtMs(state.playheadMs);
    $("playheadHud").textContent = fmtMs(state.playheadMs);
    $("ttsTimeBadge").textContent = fmtMs(state.playheadMs);

    const stepMs = state.pxPerSec >= 110 ? 500 : 1000;
    let ticks = "";
    for (let ms = 0; ms <= totMs; ms += stepMs) {
      ticks += `<div class="ruler-tick" style="left:${(ms / 1000) * state.pxPerSec}px">${(ms / 1000).toFixed(stepMs < 1000 ? 1 : 0)}s</div>`;
    }
    $("tlRuler").innerHTML = ticks;

    $("laneVideo").innerHTML = state.videoFile
      ? `<div class="tl-clip video" style="left:0;width:${(state.videoDurationMs / 1000) * state.pxPerSec}px">${state.videoName || "Video"}</div>`
      : "";

    $("laneVoice").innerHTML = state.clips.filter((c) => c.track === "voice").map((c) => {
      const l = (c.start_ms / 1000) * state.pxPerSec;
      const w = Math.max(34, (c.duration_ms / 1000) * state.pxPerSec);
      const sel = c.id === state.selectedClipId ? "selected" : "";
      return `<div class="tl-clip voice ${sel}" data-cid="${c.id}" style="left:${l}px;width:${w}px;background:${c.color || "var(--voice-c)"}">${c.character_name}: ${c.text.slice(0, 18)}</div>`;
    }).join("");

    $("laneSfx").innerHTML = state.clips.filter((c) => c.track === "sfx").map((c) => {
      const l = (c.start_ms / 1000) * state.pxPerSec;
      const w = Math.max(28, (c.duration_ms / 1000) * state.pxPerSec);
      const sel = c.id === state.selectedClipId ? "selected" : "";
      return `<div class="tl-clip sfx ${sel}" data-cid="${c.id}" style="left:${l}px;width:${w}px">${c.label}</div>`;
    }).join("");

    const bgmName = $("bgmSelect").value;
    $("laneBgm").innerHTML = bgmName
      ? `<div class="tl-clip bgm" style="left:0;width:${(totMs / 1000) * state.pxPerSec}px">${bgmName} (${$("rngBgmVol").value} dB)</div>`
      : "";

    $("tlPlayhead").style.left = `${68 + (state.playheadMs / 1000) * state.pxPerSec}px`;

    document.querySelectorAll(".tl-clip[data-cid]").forEach((el) => {
      el.onclick = (e) => {
        e.stopPropagation();
        state.selectedClipId = el.dataset.cid;
        const c = state.clips.find((x) => x.id === state.selectedClipId);
        if (c) state.playheadMs = c.start_ms;
        renderTimeline(); renderInspector();
      };
    });
  }

  function renderInspector() {
    const c = state.clips.find((x) => x.id === state.selectedClipId);
    const box = $("clipInspector");
    if (!c) { box.classList.add("hidden"); return; }
    box.classList.remove("hidden");
    $("inspTitle").textContent = c.track === "sfx" ? `SFX • ${fmtMs(c.start_ms)}` : `${c.character_name} • ${fmtMs(c.start_ms)}`;

    if (c.track === "sfx") {
      const opts = state.sfx.map((s) => `<option value="${s.id}" ${s.id === c.sfx_id ? "selected" : ""}>${s.label}</option>`).join("");
      $("inspBody").innerHTML = `
        <div class="two-col">
          <select class="select" id="inSfxId">${opts}</select>
          <input class="input" id="inStartMs" type="number" step="10" min="0" value="${c.start_ms}" />
        </div>
        <label class="slider-row">Gain (${Math.round((c.gain || 0.9) * 100)}%)<input id="inGain" type="range" min="10" max="150" value="${Math.round((c.gain || 0.9) * 100)}" /></label>`;
      $("inSfxId").onchange = (e) => { const s = state.sfx.find((x) => x.id === e.target.value); c.sfx_id = e.target.value; c.label = s ? s.label : e.target.value; c.duration_ms = Math.round(((s && s.duration) || 0.5) * 1000); saveProjectLocal(); renderTimeline(); };
      $("inStartMs").onchange = (e) => { c.start_ms = Math.max(0, Number(e.target.value) || 0); saveProjectLocal(); renderTimeline(); renderInspector(); };
      $("inGain").oninput = (e) => { c.gain = Number(e.target.value) / 100; saveProjectLocal(); };
    } else {
      const chOpts = state.characters.map((ch) => `<option value="${ch.id}" ${ch.id === c.character_id ? "selected" : ""}>${ch.name}</option>`).join("");
      const emOpts = EMOTIONS.map((em) => `<option value="${em.id}" ${em.id === c.emotion_id ? "selected" : ""}>${em.label}</option>`).join("");
      $("inspBody").innerHTML = `
        <div class="two-col">
          <select class="select" id="inChar">${chOpts}</select>
          <select class="select" id="inEmo">${emOpts}</select>
        </div>
        <textarea class="script-box" id="inText" rows="2">${c.text}</textarea>
        <div class="two-col">
          <label class="field-lbl">Start (ms)<input class="input" id="inStartMs" type="number" step="20" min="0" value="${c.start_ms}" /></label>
          <label class="field-lbl">Pitch (Hz)<input class="input" id="inPitch" type="number" min="-50" max="55" value="${c.pitch_hz || 0}" /></label>
        </div>`;
      $("inChar").onchange = (e) => { const ch = state.characters.find((x) => x.id === e.target.value); if (ch) { c.character_id = ch.id; c.character_name = ch.name; c.color = ch.color; c.pitch_hz = ch.base_pitch_hz || 0; c.rate_pct = ch.base_rate_pct || 0; saveProjectLocal(); renderTimeline(); renderInspector(); } };
      $("inEmo").onchange = (e) => { const em = EMOTIONS.find((x) => x.id === e.target.value); const ch = state.characters.find((x) => x.id === c.character_id) || {}; if (em) { c.emotion_id = em.id; c.emotion_label = em.label; c.pitch_hz = (ch.base_pitch_hz || 0) + em.pitch_hz; c.rate_pct = (ch.base_rate_pct || 0) + em.rate_pct; saveProjectLocal(); renderInspector(); } };
      $("inText").oninput = (e) => { c.text = e.target.value; c.duration_ms = Math.max(900, Math.min(9000, c.text.length * 80)); saveProjectLocal(); renderTimeline(); };
      $("inStartMs").onchange = (e) => { c.start_ms = Math.max(0, Number(e.target.value) || 0); saveProjectLocal(); renderTimeline(); renderInspector(); };
      $("inPitch").onchange = (e) => { c.pitch_hz = Number(e.target.value) || 0; saveProjectLocal(); };
    }
  }

  function stopPlayback() {
    state.playing = false;
    cancelAnimationFrame(state.playRaf);
    $("btnPlayPause").textContent = "▶";
    const v = $("videoPreview");
    if (v && !v.paused) v.pause();
    if (window.AndroidBridge && window.AndroidBridge.stopSpeak) window.AndroidBridge.stopSpeak();
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  }

  function startPlayback() {
    const tot = totalDurationMs();
    if (state.playheadMs >= tot - 100) state.playheadMs = 0;
    state.playing = true;
    state.firedIds = new Set();
    state.lastPlayTick = performance.now();
    $("btnPlayPause").textContent = "⏸";

    const v = $("videoPreview");
    if (state.videoFile && v) {
      v.currentTime = state.playheadMs / 1000;
      v.volume = Number($("rngOrigVol").value) / 100;
      v.play().catch(() => {});
    }

    const step = (now) => {
      if (!state.playing) return;
      const dt = now - state.lastPlayTick;
      state.lastPlayTick = now;
      state.playheadMs += dt;
      state.clips.forEach((c) => {
        if (!state.firedIds.has(c.id) && state.playheadMs >= c.start_ms && state.playheadMs < c.start_ms + 300) {
          state.firedIds.add(c.id);
          if (c.track === "sfx") previewSfx(c.sfx_id, c.gain || 0.9);
          else if (c.track === "voice") {
            const localUrl = state.localVoiceUrls[c.id];
            if (localUrl) {
              new Audio(localUrl).play().catch(() => {});
            } else {
              const ch = state.characters.find((x) => x.id === c.character_id) || {};
              speakOffline(c.text, c.pitch_hz || 0, c.rate_pct || 0, ch.language === "en" ? "en-IN" : "hi-IN");
            }
          }
        }
      });
      $("lblCurTime").textContent = fmtMs(state.playheadMs);
      $("playheadHud").textContent = fmtMs(state.playheadMs);
      $("tlPlayhead").style.left = `${68 + (state.playheadMs / 1000) * state.pxPerSec}px`;
      if (state.playheadMs >= tot) { stopPlayback(); state.playheadMs = 0; renderTimeline(); return; }
      state.playRaf = requestAnimationFrame(step);
    };
    state.playRaf = requestAnimationFrame(step);
  }

  function aiAutoBuildFromScript(rawText) {
    const lines = rawText.split(/\n+/).map((l) => l.trim()).filter(Boolean);
    if (!lines.length) { toast("Enter a script first!"); return; }
    const outClips = [];
    let cursor = 120, charToggle = 0;

    lines.forEach((line) => {
      let char = state.characters[charToggle % 2] || state.characters[0];
      let emo = EMOTIONS[0];
      let text = line;

      const m = line.match(/^\[([^\]]+)\]\s*[:：]\s*(.+)$/);
      if (m) {
        const inside = m[1].trim();
        text = m[2].trim();
        let cRaw = inside, eRaw = "";
        if (/\s[-–—]\s/.test(inside)) [cRaw, eRaw] = inside.split(/\s[-–—]\s/, 2);
        else if (inside.includes("-")) [cRaw, eRaw] = inside.split("-", 2);
        const cq = cRaw.trim().toLowerCase();
        const foundC = state.characters.find((c) => [c.id, c.name, ...(c.aliases || [])].some((a) => cq.includes(a.toLowerCase()) || a.toLowerCase().includes(cq)));
        if (foundC) char = foundC;
        const eq = eRaw.trim().toLowerCase();
        const foundE = EMOTIONS.find((e) => e.kw.some((k) => eq.includes(k)));
        if (foundE) emo = foundE;
      } else {
        charToggle++;
        if (/!/.test(text) && /angry|slap|stop|what did you|गुस्सा|मार/.test(text.toLowerCase())) emo = EMOTIONS.find((e) => e.id === "angry");
        else if (/cry|sorry|mistake|sad|रो|गलती/.test(text.toLowerCase())) emo = EMOTIONS.find((e) => e.id === "sad");
        else if (/do you know|secret|mystery|क्या आप जानते/.test(text.toLowerCase())) { char = state.characters[2] || char; emo = EMOTIONS.find((e) => e.id === "deep"); }
      }

      const durMs = Math.max(1200, Math.min(7500, text.length * 76));
      outClips.push({
        id: uid(), track: "voice", start_ms: cursor, duration_ms: durMs,
        character_id: char.id, character_name: char.name, color: char.color,
        emotion_id: emo.id, emotion_label: emo.label, text,
        pitch_hz: (char.base_pitch_hz || 0) + emo.pitch_hz,
        rate_pct: (char.base_rate_pct || 0) + emo.rate_pct,
      });

      let placedAny = false;
      state.sfx.forEach((s) => {
        const hit = (s.kw || [s.label]).find((k) => k && text.toLowerCase().includes(k.toLowerCase()));
        if (hit && !placedAny) {
          placedAny = true;
          const relPos = text.toLowerCase().indexOf(hit.toLowerCase()) / Math.max(1, text.length);
          const sfxAt = Math.max(cursor + 200, Math.round(cursor + durMs * relPos));
          outClips.push({ id: uid(), track: "sfx", start_ms: sfxAt, duration_ms: Math.round((s.duration || 0.5) * 1000), sfx_id: s.id, label: s.label, gain: 0.9 });
        }
      });
      cursor += durMs + (placedAny ? 360 : 220);
    });

    state.clips = outClips; state.playheadMs = 0; state.selectedClipId = outClips[0] ? outClips[0].id : null;
    saveProjectLocal(); renderTimeline(); renderInspector(); switchTab("studio");
    toast(`Built ${outClips.filter((c) => c.track === "voice").length} voices + ${outClips.filter((c) => c.track === "sfx").length} Micro-SFX!`);
  }

  function buildExportEvents() {
    return [...state.clips].sort((a, b) => a.start_ms - b.start_ms).map((c) => {
      if (c.track === "sfx") return { type: "sfx", sfx_id: c.sfx_id, raw_name: c.label, start_ms: c.start_ms, gain: c.gain || 0.9, offset_ms: 0 };
      return {
        type: "dialogue", character_id: c.character_id, character_name: c.character_name,
        color: c.color, emotion_ids: [c.emotion_id || "normal"], emotion_labels: [c.emotion_label || "Normal"],
        text: c.text, audio_file: c.audio_file || "", start_ms: c.start_ms, pitch_hz: c.pitch_hz || 0, rate_pct: c.rate_pct || 0,
        volume_pct: 0, pause_after_ms: 150, fx_chain: [],
      };
    });
  }

  function exportProjectJsonObj() {
    return {
      format: "multi-voice-studio-v2",
      updated_at: new Date().toISOString(),
      theme: state.theme, video_name: state.videoName, video_duration_ms: state.videoDurationMs,
      bgm: $("bgmSelect").value || "", bgm_volume_db: Number($("rngBgmVol").value),
      sfx_volume: Number($("rngSfxVol").value) / 100, clips: state.clips,
    };
  }

  function downloadBlobOrBridge(urlOrText, filename, mime, isRawText = false) {
    if (window.AndroidBridge && typeof window.AndroidBridge.saveBase64File === "function") {
      if (isRawText) {
        window.AndroidBridge.saveBase64File(filename, mime, btoa(unescape(encodeURIComponent(urlOrText))));
        return;
      }
      fetch(resolveUrl(urlOrText)).then((r) => r.blob()).then(fileToBase64).then((b64) => window.AndroidBridge.saveBase64File(filename, mime, b64)).catch((e) => toast("Download error: " + e.message));
      return;
    }
    const a = document.createElement("a");
    a.href = isRawText ? URL.createObjectURL(new Blob([urlOrText], { type: mime })) : resolveUrl(urlOrText);
    a.download = filename; document.body.appendChild(a); a.click(); a.remove();
  }

  async function runExport() {
    if (!state.clips.length) return toast("Timeline is empty!");
    if (!state.connected) { toast("Connect Termux or Colab server in Settings to export MP4/MP3/WAV."); return switchTab("settings"); }
    const events = buildExportEvents();
    try {
      if (state.videoFile) {
        showLoader("Rendering MP4 + AI Voices + Micro-SFX (-14 LUFS)...");
        const b64 = await fileToBase64(state.videoFile);
        const res = await apiFetch("/api/export_video", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            filename: state.videoName || "video.mp4",
            video_base64: b64,
            orig_video_volume: Number($("rngOrigVol").value) / 100,
            bgm: $("bgmSelect").value || "",
            bgm_volume_db: Number($("rngBgmVol").value),
            sfx_volume: Number($("rngSfxVol").value) / 100,
            video_export_quality: $("setVideoQuality") ? $("setVideoQuality").value : "original",
            events,
          }),
        });
        showExportOutput(res, true);
      } else {
        showLoader("Mastering audio (-14 LUFS MP3/WAV)...");
        const res = await apiFetch("/api/generate", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ title: "Timeline Mix", script: "", events, bgm: $("bgmSelect").value || "", bgm_volume_db: Number($("rngBgmVol").value), sfx_volume: Number($("rngSfxVol").value) / 100 }),
        });
        showExportOutput(res, false);
      }
      toast("Export ready!");
    } catch (e) { toast("Export error: " + e.message); } finally { hideLoader(); }
  }

  function showExportOutput(res, isVideo) {
    $("exportCard").classList.remove("hidden");
    const lufs = res.loudness && res.loudness.integrated_lufs != null ? `${res.loudness.integrated_lufs} LUFS` : "-14 LUFS";
    $("loudnessBadge").textContent = `${lufs} • ${res.duration_s}s`;
    if (isVideo) {
      $("finalVideo").src = resolveUrl(res.mp4_url);
      $("finalVideo").classList.remove("hidden"); $("finalAudio").classList.add("hidden");
      $("exportBtns").innerHTML = `<button class="btn primary" id="dlMp4">Download MP4</button><button class="btn secondary" id="dlMp3">Download MP3</button>`;
      $("dlMp4").onclick = () => downloadBlobOrBridge(res.mp4_download, `${res.id}.mp4`, "video/mp4");
      $("dlMp3").onclick = () => downloadBlobOrBridge(res.mp3_download, `${res.id}.mp3`, "audio/mpeg");
    } else {
      $("finalAudio").src = resolveUrl(res.mp3_url);
      $("finalAudio").classList.remove("hidden"); $("finalVideo").classList.add("hidden");
      $("exportBtns").innerHTML = `<button class="btn primary" id="dlMp3">Download MP3</button><button class="btn secondary" id="dlWav">Download WAV</button>`;
      $("dlMp3").onclick = () => downloadBlobOrBridge(res.mp3_download, `${res.id}.mp3`, "audio/mpeg");
      $("dlWav").onclick = () => downloadBlobOrBridge(res.wav_download, `${res.id}.wav`, "audio/wav");
    }
    $("exportCard").scrollIntoView({ behavior: "smooth" });
  }

  function renderCharacters() {
    $("ttsCharSelect").innerHTML = state.characters.map((c) => `<option value="${c.id}">${c.name} — ${c.role}</option>`).join("");
    $("ttsEmoSelect").innerHTML = EMOTIONS.map((e) => `<option value="${e.id}">${e.label}</option>`).join("");
    $("characterList").innerHTML = state.characters.map((c) => `
      <div class="voice-card">
        <div class="voice-top">
          <span class="voice-name"><span class="voice-dot" style="background:${c.color || "#00e5d4"}"></span>${c.name}</span>
          <span class="badge">${c.mode === "edge" ? (c.language || "en").toUpperCase() : c.mode.toUpperCase()}</span>
        </div>
        <div class="voice-role">${c.role || ""}</div>
        <div class="row-gap">
          <button class="btn-mini" data-pv="${c.id}">▶ Preview</button>
          <button class="btn-mini primary-mini" data-pick="${c.id}">Select</button>
        </div>
      </div>`).join("");
    document.querySelectorAll("[data-pv]").forEach((b) => {
      b.onclick = () => {
        const ch = state.characters.find((x) => x.id === b.dataset.pv);
        if (ch) speakOffline(ch.language === "en" ? "Hello! I am ready for your video." : "नमस्ते! मैं आपके वीडियो की आवाज़ के लिए तैयार हूँ।", ch.base_pitch_hz || 0, ch.base_rate_pct || 0, ch.language === "en" ? "en-IN" : "hi-IN");
      };
    });
    document.querySelectorAll("[data-pick]").forEach((b) => {
      b.onclick = () => { $("ttsCharSelect").value = b.dataset.pick; $("ttsTextInput").focus(); toast("Character selected!"); };
    });
  }

  function renderSfx(q = "") {
    const s = q.trim().toLowerCase();
    const list = state.sfx.filter((x) => !s || [x.id, x.label, x.category, ...(x.kw || [])].some((k) => String(k).toLowerCase().includes(s)));
    $("sfxList").innerHTML = list.map((x) => `
      <div class="sfx-card">
        <div class="sfx-title">${x.source === "custom" ? "★ " : ""}${x.label}</div>
        <div class="sfx-sub">${x.category} • ${x.duration || 0.4}s</div>
        <div class="row-gap">
          <button class="btn-mini" data-sp="${x.id}">▶</button>
          <button class="btn-mini primary-mini" data-sa="${x.id}">+ Timeline</button>
        </div>
      </div>`).join("");
    document.querySelectorAll("[data-sp]").forEach((b) => b.onclick = () => previewSfx(b.dataset.sp, 0.95));
    document.querySelectorAll("[data-sa]").forEach((b) => b.onclick = () => {
      const item = state.sfx.find((x) => x.id === b.dataset.sa);
      if (!item) return;
      const nc = { id: uid(), track: "sfx", start_ms: Math.round(state.playheadMs), duration_ms: Math.round((item.duration || 0.5) * 1000), sfx_id: item.id, label: item.label, gain: 0.92 };
      state.clips.push(nc); state.selectedClipId = nc.id;
      saveProjectLocal(); renderTimeline(); renderInspector(); switchTab("studio");
      toast(`Added ${item.label} @ ${fmtMs(nc.start_ms)}`);
    });
  }

  // ---- Pixabay & Mixkit In-App Browser Hub ----
  function updateHubLinks(q = "") {
    const clean = q.trim();
    const enc = encodeURIComponent(clean);
    const pixUrl = clean ? `https://pixabay.com/sound-effects/search/${enc}/` : "https://pixabay.com/sound-effects/";
    const mixUrl = clean ? `https://mixkit.co/free-sound-effects/${enc.replace(/%20/g, "-")}/` : "https://mixkit.co/free-sound-effects/";
    if ($("lnkPixabay")) $("lnkPixabay").href = pixUrl;
    if ($("lnkMixkit")) $("lnkMixkit").href = mixUrl;
  }

  function openBrowserLink(url) {
    if (window.AndroidBridge && typeof window.AndroidBridge.openSfxBrowser === "function") {
      window.AndroidBridge.openSfxBrowser(url);
      return true;
    }
    return false;
  }

  async function importVoiceClipToTimeline(file) {
    if (!file) return;
    const objUrl = URL.createObjectURL(file);
    const tmp = new Audio(objUrl);
    let durMs = 2500;
    await new Promise((resolve) => {
      tmp.onloadedmetadata = () => { if (isFinite(tmp.duration)) durMs = Math.max(300, Math.round(tmp.duration * 1000)); resolve(); };
      tmp.onerror = resolve;
      setTimeout(resolve, 1500);
    });
    let relPath = "";
    if (state.connected) {
      try {
        showLoader("Importing audio clip...");
        const b64 = await fileToBase64(file);
        const res = await apiFetch("/api/voice_clip/upload", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ filename: file.name, audio_base64: b64 }) });
        relPath = res.rel_path || "";
        if (res.duration_ms) durMs = res.duration_ms;
      } catch (e) { toast("Local preview only: " + e.message); } finally { hideLoader(); }
    }
    const ch = state.characters.find((x) => x.id === ($("ttsCharSelect").value || "char_1")) || state.characters[0];
    const cid = uid();
    state.localVoiceUrls[cid] = objUrl;
    const nc = {
      id: cid, track: "voice", start_ms: Math.round(state.playheadMs), duration_ms: durMs,
      character_id: ch.id, character_name: ch.name, color: ch.color,
      emotion_id: "normal", emotion_label: "Imported",
      text: file.name.replace(/\.[^.]+$/, ""), audio_file: relPath, pitch_hz: 0, rate_pct: 0,
    };
    state.clips.push(nc); state.selectedClipId = cid;
    state.playheadMs = nc.start_ms + durMs + 150;
    saveProjectLocal(); renderTimeline(); renderInspector(); switchTab("studio");
    toast(`Imported ${file.name} @ ${fmtMs(nc.start_ms)}`);
  }

  function switchTab(name) {
    document.querySelectorAll(".tab-panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${name}`));
    document.querySelectorAll(".nav-btn").forEach((b) => b.classList.toggle("active", b.dataset.tab === name));
    if (name === "studio") renderTimeline();
    if (name === "tts") $("ttsTimeBadge").textContent = fmtMs(state.playheadMs);
  }

  async function syncServer(quiet = false) {
    try {
      await apiFetch("/api/status");
      state.connected = true;
      $("connStatus").textContent = "Server Connected (MP4/MP3 Ready)";
      $("connStatus").className = "status-pill online";
      const [ch, sf, bg] = await Promise.all([apiFetch("/api/characters"), apiFetch("/api/sfx"), apiFetch("/api/bgm")]);
      if (ch.characters) state.characters = ch.characters;
      if (sf.sfx) state.sfx = sf.sfx.map((x) => ({ ...x, kw: x.aliases || x.kw || [x.label] }));
      if (bg.bgm) {
        state.bgm = bg.bgm;
        $("bgmSelect").innerHTML = `<option value="">No BGM</option>` + bg.bgm.map((b) => `<option value="${b.name}">${b.name}</option>`).join("");
      }
      renderCharacters(); renderSfx($("sfxSearch").value); renderTimeline();
      if (!quiet) toast("Server connected!");
      return true;
    } catch (_) {
      state.connected = false;
      $("connStatus").textContent = "Offline Studio (25 SFX + Android TTS)";
      $("connStatus").className = "status-pill offline";
      if (!quiet) toast("Server not reachable — offline mode active.");
      return false;
    }
  }

  function loadVideoFile(file) {
    if (!file) return;
    state.videoFile = file; state.videoName = file.name;
    const v = $("videoPreview"); v.src = URL.createObjectURL(file);
    v.classList.remove("hidden"); $("monitorEmpty").classList.add("hidden");
    v.onloadedmetadata = () => { state.videoDurationMs = Math.round(v.duration * 1000); renderTimeline(); toast(`Video loaded: ${file.name}`); };
  }

  function init() {
    applyTheme(state.theme);
    loadProjectLocal();
    $("setServerUrl").value = state.serverUrl;
    setTimeout(() => { $("splashScreen").classList.add("done"); }, 950);

    document.querySelectorAll(".nav-btn").forEach((b) => b.onclick = () => switchTab(b.dataset.tab));
    $("btnThemeToggle").onclick = () => applyTheme(state.theme === "amoled" ? "teal" : "amoled");
    document.querySelectorAll("[data-set-theme]").forEach((b) => b.onclick = () => { applyTheme(b.dataset.setTheme); toast(`Theme: ${b.dataset.setTheme === "teal" ? "Cyber Teal Dark" : "Pure Black AMOLED"}`); });

    $("videoFileInput").onchange = (e) => loadVideoFile(e.target.files[0]);
    $("videoFileInput2").onchange = (e) => loadVideoFile(e.target.files[0]);
    $("btnPlayPause").onclick = () => state.playing ? stopPlayback() : startPlayback();
    $("btnStop").onclick = () => { stopPlayback(); state.playheadMs = 0; renderTimeline(); };
    $("btnJumpStart").onclick = () => { state.playheadMs = 0; if ($("videoPreview")) $("videoPreview").currentTime = 0; renderTimeline(); };
    $("btnZoomIn").onclick = () => { state.pxPerSec = Math.min(240, state.pxPerSec + 25); renderTimeline(); };
    $("btnZoomOut").onclick = () => { state.pxPerSec = Math.max(35, state.pxPerSec - 25); renderTimeline(); };
    $("tlRuler").onclick = (e) => {
      const x = Math.max(0, e.clientX - $("tlRuler").getBoundingClientRect().left);
      state.playheadMs = Math.round((x / state.pxPerSec) * 1000);
      if (state.videoFile) $("videoPreview").currentTime = state.playheadMs / 1000;
      renderTimeline();
    };

    $("btnQuickAddTts").onclick = () => switchTab("tts");
    $("btnQuickAddSfx").onclick = () => switchTab("sfx");
    $("btnExportMix").onclick = runExport;
    $("voiceClipInput").onchange = (e) => { importVoiceClipToTimeline(e.target.files[0]); e.target.value = ""; };
    $("voiceClipInput2").onchange = (e) => { importVoiceClipToTimeline(e.target.files[0]); e.target.value = ""; };

    // Bark bracket emotion tag toolbar
    document.querySelectorAll("[data-btag]").forEach((btn) => {
      btn.onclick = () => {
        const ta = $("ttsTextInput");
        const s = ta.selectionStart || ta.value.length;
        const e = ta.selectionEnd || ta.value.length;
        const tag = btn.dataset.btag;
        ta.value = ta.value.slice(0, s) + (s > 0 && !/\s$/.test(ta.value.slice(0, s)) ? " " : "") + tag + " " + ta.value.slice(e);
        ta.focus();
      };
    });

    $("btnInspTest").onclick = () => {
      const c = state.clips.find((x) => x.id === state.selectedClipId);
      if (!c) return;
      if (c.track === "sfx") previewSfx(c.sfx_id, c.gain || 0.9);
      else speakOffline(c.text, c.pitch_hz || 0, c.rate_pct || 0);
    };
    $("btnInspDup").onclick = () => {
      const c = state.clips.find((x) => x.id === state.selectedClipId); if (!c) return;
      const copy = { ...JSON.parse(JSON.stringify(c)), id: uid(), start_ms: c.start_ms + (c.duration_ms || 500) + 120 };
      state.clips.push(copy); state.selectedClipId = copy.id; saveProjectLocal(); renderTimeline(); renderInspector();
    };
    $("btnInspDel").onclick = () => { state.clips = state.clips.filter((x) => x.id !== state.selectedClipId); state.selectedClipId = null; saveProjectLocal(); renderTimeline(); renderInspector(); };
    document.querySelectorAll("[data-nudge]").forEach((b) => b.onclick = () => {
      const c = state.clips.find((x) => x.id === state.selectedClipId); if (!c) return;
      c.start_ms = Math.max(0, c.start_ms + Number(b.dataset.nudge)); state.playheadMs = c.start_ms;
      saveProjectLocal(); renderTimeline(); renderInspector();
    });

    $("ttsEmoSelect").onchange = () => {
      const ch = state.characters.find((x) => x.id === $("ttsCharSelect").value) || {};
      const em = EMOTIONS.find((x) => x.id === $("ttsEmoSelect").value) || EMOTIONS[0];
      $("ttsPitch").value = (ch.base_pitch_hz || 0) + em.pitch_hz; $("ttsRate").value = (ch.base_rate_pct || 0) + em.rate_pct;
    };
    $("btnTtsPreview").onclick = () => {
      const txt = $("ttsTextInput").value.trim(); if (!txt) return toast("Enter dialogue text!");
      speakOffline(txt, Number($("ttsPitch").value) || 0, Number($("ttsRate").value) || 0);
    };
    $("btnTtsAddTimeline").onclick = () => {
      const txt = $("ttsTextInput").value.trim(); if (!txt) return toast("Enter dialogue text!");
      const ch = state.characters.find((x) => x.id === $("ttsCharSelect").value) || state.characters[0];
      const em = EMOTIONS.find((x) => x.id === $("ttsEmoSelect").value) || EMOTIONS[0];
      const nc = { id: uid(), track: "voice", start_ms: Math.round(state.playheadMs), duration_ms: Math.max(1000, Math.min(8000, txt.length * 78)), character_id: ch.id, character_name: ch.name, color: ch.color, emotion_id: em.id, emotion_label: em.label, text: txt, pitch_hz: Number($("ttsPitch").value) || 0, rate_pct: Number($("ttsRate").value) || 0 };
      state.clips.push(nc); state.selectedClipId = nc.id; state.playheadMs = nc.start_ms + nc.duration_ms + 180; $("ttsTextInput").value = "";
      saveProjectLocal(); renderTimeline(); renderInspector(); switchTab("studio"); toast(`Added ${ch.name} to timeline`);
    };

    $("btnOpenAddChar").onclick = () => $("addCharCard").classList.remove("hidden");
    $("btnCloseCharForm").onclick = () => $("addCharCard").classList.add("hidden");
    $("chRefFile").onchange = (e) => { state.pendingRefFile = e.target.files[0] || null; };
    $("btnSaveChar").onclick = async () => {
      const name = $("chName").value.trim(); if (!name) return toast("Enter character name!");
      const obj = { id: name.toLowerCase().replace(/[^a-z0-9]+/g, "_") || uid(), name, aliases: [name], role: $("chRole").value.trim() || "Custom Voice", language: $("chLang").value, mode: "edge", edge_voice: $("chEdgeVoice").value, base_pitch_hz: Number($("chPitch").value) || 0, base_rate_pct: Number($("chRate").value) || 0, eq_preset: "crisp_hero", color: "#00e5d4" };
      if (state.connected) {
        try {
          const saved = await apiFetch("/api/characters", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(obj) });
          if (state.pendingRefFile && $("chPermCheck").checked) {
            const b64 = await fileToBase64(state.pendingRefFile);
            await apiFetch(`/api/characters/${saved.character.id}/upload_ref`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ filename: state.pendingRefFile.name, audio_base64: b64, ref_text: $("chRefText").value.trim(), permission_confirmed: true }) });
          }
          await syncServer(true);
        } catch (err) { return toast(err.message); }
      } else { state.characters.push(obj); renderCharacters(); }
      $("addCharCard").classList.add("hidden"); toast(`${name} saved!`);
    };

    // Pixabay & Mixkit In-App Browser Hub
    if ($("hubQuery")) $("hubQuery").oninput = (e) => updateHubLinks(e.target.value);
    document.querySelectorAll("[data-hubq]").forEach((btn) => {
      btn.onclick = () => {
        $("hubQuery").value = btn.dataset.hubq;
        updateHubLinks(btn.dataset.hubq);
        toast(`Links updated for "${btn.dataset.hubq}"`);
      };
    });
    if ($("lnkPixabay")) $("lnkPixabay").onclick = (e) => { if (openBrowserLink($("lnkPixabay").href)) e.preventDefault(); };
    if ($("lnkMixkit")) $("lnkMixkit").onclick = (e) => { if (openBrowserLink($("lnkMixkit").href)) e.preventDefault(); };

    const handleSfxUpload = async (e) => {
      const f = e.target.files[0]; if (!f) return;
      if (!state.connected) return toast("Connect server in Settings to import SFX permanently.");
      try { showLoader("Importing SFX..."); const b64 = await fileToBase64(f); const res = await apiFetch("/api/sfx/upload", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ filename: f.name, label: f.name.replace(/\.[^.]+$/, ""), audio_base64: b64 }) }); await syncServer(true); if (res.sfx) { const nc = { id: uid(), track: "sfx", start_ms: Math.round(state.playheadMs), duration_ms: Math.round((res.sfx.duration || 0.5) * 1000), sfx_id: res.sfx.id, label: res.sfx.label, gain: 0.92 }; state.clips.push(nc); saveProjectLocal(); renderTimeline(); } toast("SFX imported!"); } catch (err) { toast(err.message); } finally { hideLoader(); }
    };
    $("sfxFileInput").onchange = handleSfxUpload;
    if ($("sfxFileInputTop")) $("sfxFileInputTop").onchange = handleSfxUpload;

    $("sfxSearch").oninput = (e) => renderSfx(e.target.value);
    $("rngBgmVol").oninput = (e) => { $("lblBgmVol").textContent = `${e.target.value} dB`; renderTimeline(); };
    $("rngSfxVol").oninput = (e) => $("lblSfxVol").textContent = `${e.target.value}%`;
    $("rngOrigVol").oninput = (e) => $("lblOrigVol").textContent = `${e.target.value}%${Number(e.target.value) === 0 ? " (Muted)" : ""}`;
    $("bgmSelect").onchange = renderTimeline;
    $("bgmFileInput").onchange = async (e) => {
      const f = e.target.files[0]; if (!f) return;
      if (!state.connected) return toast("Connect server in Settings to upload BGM.");
      try { showLoader("Uploading BGM..."); const b64 = await fileToBase64(f); const res = await apiFetch("/api/bgm/upload", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ filename: f.name, audio_base64: b64 }) }); await syncServer(true); $("bgmSelect").value = res.name; renderTimeline(); toast("BGM added!"); } catch (err) { toast(err.message); } finally { hideLoader(); }
    };

    // AI Director & AntiGem Agent
    $("btnAiDemoDrama").onclick = () => $("aiScriptInput").value = DEMO_DRAMA;
    $("btnAiDemoFact").onclick = () => $("aiScriptInput").value = DEMO_FACT;
    $("btnAiDemoMystery").onclick = () => $("aiScriptInput").value = DEMO_MYSTERY;
    $("btnAutoSfxTimeline").onclick = async () => {
      const style = $("aiStyleSelect").value || "explainer";
      if (state.connected) {
        try {
          const res = await apiFetch("/api/auto_sfx", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ clips: state.clips, style }) });
          state.clips = res.clips; saveProjectLocal(); renderTimeline(); renderReasonLog(res.reasons);
          toast(`Auto-placed ${res.added} Micro-SFX (${style})!`);
          return;
        } catch (_) {}
      }
      const res = applySmartAutoSfx(state.clips, style);
      state.clips = res.clips; saveProjectLocal(); renderTimeline(); renderReasonLog(res.reasons);
      toast(`Auto-placed ${res.added} Micro-SFX (${style})!`);
    };
    $("btnAiAutoBuild").onclick = () => {
      aiAutoBuildFromScript($("aiScriptInput").value);
      const res = applySmartAutoSfx(state.clips, $("aiStyleSelect").value || "explainer");
      state.clips = res.clips; saveProjectLocal(); renderTimeline(); renderReasonLog(res.reasons);
    };
    $("btnAiBuildAndRender").onclick = async () => {
      if ($("aiScriptInput").value.trim()) {
        aiAutoBuildFromScript($("aiScriptInput").value);
      }
      const style = $("aiStyleSelect").value || "explainer";
      const res = applySmartAutoSfx(state.clips, style);
      state.clips = res.clips; saveProjectLocal(); renderTimeline(); renderReasonLog(res.reasons);
      await runExport();
    };
    $("btnExportProjJson").onclick = () => { downloadBlobOrBridge(JSON.stringify(exportProjectJsonObj(), null, 2), "project.mvs.json", "application/json", true); toast("Exported project.mvs.json"); };
    $("importProjInput").onchange = (e) => {
      const f = e.target.files[0]; if (!f) return;
      const r = new FileReader();
      r.onload = () => { try { const obj = JSON.parse(String(r.result || "{}")); if (Array.isArray(obj.clips)) { state.clips = obj.clips; saveProjectLocal(); renderTimeline(); switchTab("studio"); toast("Project loaded!"); } else toast("Invalid project JSON"); } catch (err) { toast(err.message); } };
      r.readAsText(f);
    };
    $("btnSyncToAgent").onclick = async () => {
      if (!state.connected) return toast("Connect server for live agent sync.");
      try { await apiFetch("/api/agent/save", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ project: exportProjectJsonObj() }) }); toast("Sent to AntiGem agent inbox!"); } catch (e) { toast(e.message); }
    };
    $("btnSyncFromAgent").onclick = async () => {
      if (!state.connected) return toast("Connect server for live agent sync.");
      try { const res = await apiFetch("/api/agent/latest"); if (res.project && Array.isArray(res.project.clips)) { state.clips = res.project.clips; saveProjectLocal(); renderTimeline(); switchTab("studio"); toast("Pulled timeline from agent!"); } else toast("Agent inbox is empty."); } catch (e) { toast(e.message); }
    };

    // Bark / Coqui / IndicF5 Engine Toggle Hub
    function setActiveEngineUI(eng) {
      document.querySelectorAll("[data-engine-card]").forEach((card) => {
        card.classList.toggle("active", card.dataset.engineCard === eng);
      });
      document.querySelectorAll("[data-eng-toggle]").forEach((btn) => {
        const isOn = btn.dataset.engToggle === eng;
        btn.classList.toggle("on", isOn);
        btn.textContent = isOn ? "ON" : "OFF";
      });
      if ($("setEngine")) $("setEngine").value = eng;
    }

    document.querySelectorAll("[data-eng-toggle]").forEach((btn) => {
      btn.onclick = async () => {
        const eng = btn.dataset.engToggle;
        setActiveEngineUI(eng);
        localStorage.setItem("mvs_active_engine", eng);
        if (state.connected) {
          try {
            await apiFetch("/api/settings", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ default_engine: eng }) });
          } catch (_) {}
        }
        toast(`Active engine: ${eng.toUpperCase()}`);
      };
    });

    if ($("hubServerUrl")) $("hubServerUrl").value = state.serverUrl;
    if ($("btnHubConnect")) {
      $("btnHubConnect").onclick = async () => {
        const u = $("hubServerUrl").value.trim();
        state.serverUrl = u; $("setServerUrl").value = u;
        localStorage.setItem("mvs_server_url", u);
        const ok = await syncServer(false);
        if ($("engHubStatus")) {
          $("engHubStatus").textContent = ok ? "Connected" : "Offline";
          $("engHubStatus").className = ok ? "badge green" : "badge";
        }
        if ($("hubConnectMsg")) {
          if (!ok) $("hubConnectMsg").textContent = "Server not reachable — start Colab notebook and paste URL.";
          else {
            try {
              const ch = await apiFetch("/api/colab/health");
              const mods = (ch.info && ch.info.models ? ch.info.models.join(", ") : "ready");
              $("hubConnectMsg").textContent = ch.ok ? `ONLINE: ${mods} on ${ch.info.device || "gpu"}` : "Backend connected (Imported Audio + Render ready).";
            } catch (_) {
              $("hubConnectMsg").textContent = "Backend connected!";
            }
          }
        }
      };
    }
    const savedEng = localStorage.getItem("mvs_active_engine") || "bark";
    setActiveEngineUI(savedEng);

    // One-Tap Connect (Bark + Coqui XTTS-v2 + IndicF5)
    $("btnTestServer").onclick = async () => {
      state.serverUrl = $("setServerUrl").value.trim(); localStorage.setItem("mvs_server_url", state.serverUrl);
      const ok = await syncServer(false);
      if (!ok) {
        $("testResultBox").textContent = "Server not reachable — start Colab notebook and paste its URL.";
        return;
      }
      let extra = "";
      try {
        const ch = await apiFetch("/api/colab/health");
        if (ch.ok && ch.info) {
          const mods = (ch.info.models || [ch.info.model || "gpu"]).join(", ");
          extra = ` • GPU Engine: ONLINE (${mods})`;
        } else extra = " • GPU TTS offline (Imported Audio + Render still work)";
      } catch (_) {}
      $("testResultBox").textContent = `Connected! MP4/MP3/WAV renderer ready${extra}`;
    };
    $("btnSaveSettings").onclick = async () => {
      state.serverUrl = $("setServerUrl").value.trim(); localStorage.setItem("mvs_server_url", state.serverUrl);
      const qPayload = {
        default_engine: $("setEngine").value,
        loudness_target_lufs: Number($("setLufs").value) || -14,
        mp3_bitrate: $("setBitrate") ? $("setBitrate").value : "320k",
        output_sample_rate: $("setSampleRate") ? Number($("setSampleRate").value) : 48000,
        video_export_quality: $("setVideoQuality") ? $("setVideoQuality").value : "original",
        audio_upscale_polish: $("setAudioPolish") ? $("setAudioPolish").checked : true,
      };
      localStorage.setItem("mvs_quality_cfg", JSON.stringify(qPayload));
      if (state.connected) {
        try {
          await apiFetch("/api/settings", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify(qPayload),
          });
          toast("Quality & server settings saved!");
        } catch (e) { toast(e.message); }
      } else toast("Quality settings saved locally!");
    };

    renderCharacters(); renderSfx(); renderTimeline(); syncServer(true);
  }

  document.addEventListener("DOMContentLoaded", init);
})();

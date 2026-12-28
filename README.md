# 🎙️ Multi-Voice Studio v2 (KineMaster-Style AI Audio/Video Editor APK)

**100% फ्री, GitHub Actions से बनने वाला Android APK** — जिसमें वीडियो प्रीव्यू मॉनिटर, **मल्टी-ट्रैक टाइमलाइन** (Video / TTS Voice / Micro-SFX / BGM), **Pure Black AMOLED & Cyber Teal Dark थीम**, **स्मूथ एनिमेटेड लोगो स्प्लैश ओपनिंग**, **बिल्ट-इन ऑफ़लाइन AI डायरेक्टर**, और **AntiGem AI एजेंट लिंक** सब एक साथ हैं!

---

## 📁 पूरा फोल्डर स्ट्रक्चर और फाइल पाथ (GitHub पर यही डालें)

```text
MultiVoiceStudio/
├── .github/
│   └── workflows/
│       └── build-apk.yml          # GitHub Actions ऑटो APK बिल्ड + Release Keystore साइनिंग
├── app/
│   ├── build.gradle               # Android SDK 35, Java 17, 0 भारी डिपेन्डेंसी
│   └── src/main/
│       ├── AndroidManifest.xml    # Permissions, Cleartext, File Picker, Launcher Icon
│       ├── assets/www/            # (GitHub Actions इसे web/ से ऑटो कॉपी करता है)
│       ├── java/com/multivoicestudio/app/
│       │   └── MainActivity.java  # WebView + Offline Hindi TTS + Downloads Save + File Picker
│       └── res/
│           ├── drawable/
│           │   ├── ic_launcher_background.xml  # Pure Black + Cyber Teal बैकग्राउंड
│           │   └── ic_launcher_foreground.xml  # कस्टम Play-Waveform लोगो आइकन
│           ├── mipmap-anydpi-v26/
│           │   └── ic_launcher.xml
│           └── values/
│               ├── strings.xml
│               └── themes.xml
├── colab/
│   └── multi_voice_colab_server.ipynb  # 100% फ्री Google Colab क्लाउड सर्वर
├── core/
│   ├── __init__.py
│   ├── parser.py                  # हिंदी/इंग्लिश स्क्रिप्ट व इमोशन पार्सर
│   ├── sfx_engine.py              # 25 प्रोसीजरल Micro-SFX + कस्टम अपलोड
│   ├── tts_engine.py              # Edge-TTS + IndicF5/XTTS क्लोनिंग ब्रिज
│   └── mixer.py                   # exact ms टाइमलाइन + FFmpeg -14 LUFS मास्टरिंग
├── web/
│   ├── logo.svg                   # स्मूथ वेक्टर लोगो (Splash + Header)
│   ├── index.html                 # KineMaster-स्टाइल UI (5 टैब)
│   ├── style.css                  # Pure Black AMOLED + Cyber Teal Dark थीम
│   ├── app.js                     # मल्टी-ट्रैक प्लेयर, 25 SFX, AI डायरेक्टर, एजेंट सिंक
│   └── manifest.json
├── .gitignore
├── build.gradle
├── characters.json                # 12 ट्रेंडिंग कॉपीराइट-सेफ कैरेक्टर्स
├── config.json
├── gradle.properties
├── settings.gradle
├── server.py                      # Termux/Colab लोकल API (MP4/MP3/WAV + Agent Inbox)
└── README.md
```

---

## 🔐 APK को अच्छे से Sign (सिग्नेचर) कैसे करें?

### तरीका 1 (तुरंत इंस्टॉल के लिए — ऑटो साइन):
GitHub पर पुश करते ही **Actions → Build Android APK → Artifacts → `MultiVoiceStudio-Debug.apk`** मिल जाता है — यह Android Debug Keystore से साइन होकर आता है और फोन में तुरंत इंस्टॉल होता है!

### तरीका 2 (अपना पक्का Release Signature बनाने के लिए — 100% फ्री):
1. किसी भी कंप्यूटर या Termux में अपनी खुद की Keystore फाइल बनाएं:
   ```bash
   keytool -genkey -v -keystore release.jks -keyalg RSA -keysize 2048 -validity 10000 -alias mvskey
   ```
2. उसका Base64 निकालें:
   ```bash
   base64 -w 0 release.jks > keystore.b64
   ```
3. अपने GitHub रिपॉज़िटरी में **Settings → Secrets and variables → Actions → New repository secret** में ये 4 सीक्रेट जोड़ें:
   - `KEYSTORE_BASE64` → `keystore.b64` का पूरा टेक्स्ट
   - `KEYSTORE_PASSWORD` → आपका पासवर्ड
   - `KEY_ALIAS` → `mvskey`
   - `KEY_PASSWORD` → आपका पासवर्ड
4. अब GitHub Actions को दोबारा चलाएं → **`MultiVoiceStudio-Signed-Release.apk`** तैयार होकर `apksigner verify` से वेरिफाई मिलेगा!

---

## 🔗 AntiGem AI एजेंट से कैसे लिंक करें (₹0 खर्च)

1. **फ़ाइल लिंक (बिना सर्वर के):** ऐप में **AI एजेंट → प्रोजेक्ट JSON एक्सपोर्ट** दबाएं → `project.mvs.json` चैट में मुझे भेजें → मैं सटीक ms टाइमिंग/SFX सुधारकर वापस दूँगा → **JSON इम्पोर्ट करें** दबाएं।
2. **लाइव लोकल ब्रिज:** Termux में `python3 server.py` चलाएं → ऐप की **सेटिंग्स** में `http://127.0.0.1:8765` डालें → **एजेंट से लाएं / भेजें** सीधे `out/agent_inbox/project.json` सिंक करेगा!

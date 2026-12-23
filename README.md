# SnapTV Studio — تحكم ذكي في شاشة سامسونج (Samsung Tizen)

مشروع متكامل على **Windows** (متوافق أيضاً مع macOS/Linux) للتحكم الكامل في شاشة **Samsung Smart TV** عبر الواي فاي المحلي — مستلهم من دليل [Control Your TV With Claude](https://growwithazab.com/guides/claude-tv-control-guide) ومطوّر بمجموعة مميزات عملية إضافية:

- **طرقعـة الأصابع (Multi-Snap Acoustic Remote):**
  - طرقعـة واحدة = `KEY_PLAY` / `KEY_PAUSE` صريحة (بدون فتح شريط يوتيوب بـ `OK`).
  - طرقعـتان = تشغيل / إغلاق الشاشة (`Wake-on-LAN` + `KEY_POWER`).
  - 3 طرقعـات = كتم / إلغاء الكتم (`KEY_MUTE`).
  - معايرة ذكية من 3 خطوات (هدوء الغرفة ← كلام عادي ← طرقعـات) لتجاهل الكلام وصوت التلفزيون.
- **Keep-Alive + Auto-Reconnect:** يحل مشكلة فصل اتصال سامسونج التلقائي بعد دقيقة هدوء، بحيث أول طرقعـة ما تضيعش أبداً.
- **ريموت ويب على الموبايل عبر QR Code** (`/remote`) + **الكتابة المباشرة من الكيبورد للشاشة** + **إرسال روابط YouTube**.
- **أتمتة ذكية:**
  - **Bedtime Fade:** خفض الصوت تدريجياً كل دقيقة ثم إغلاق الشاشة.
  - **Screen-Time Limit:** عداد استخدام يومي محفوظ في SQLite مع إحصائيات 7 أيام وإغلاق تلقائي.
  - **مواقيت الصلاة والإفطار (القاهرة):** حساب فلكي يعمل بدون إنترنت + مزامنة اختيارية + كتم تلقائي وقت الأذان + شاشة تلفزيون كاملة `/tv/prayer` بصوت مدفع الإفطار.
  - **Meeting Guard:** يكتم/يوقف الشاشة تلقائياً عند استخدام Zoom / Teams / Google Meet لمايك ويندوز.
- **شاشات عرض على متصفح سامسونج:** `/tv/prayer`، `/tv/slideshow` (ألبوم صور العائلة المتحرك Ken Burns)، و `/tv/ambient` (لوحة Samsung Frame).
- **MCP Server جاهز لـ Claude Desktop / Claude Code** عبر `run_mcp.bat` (14 أداة جاهزة للتحكم بالشاشة بالكلام).

---

## التشغيل السريع على Windows (خلال دقيقتين)

1. تأكد من تثبيت **Python 3.10+** (مع تفعيل خيار **Add Python to PATH** أثناء التثبيت).
2. تأكد أن **اللابتوب وشاشة سامسونج على نفس شبكة الواي فاي**.
3. اضغط مرتين على **`start.bat`** — سيقوم تلقائياً بإنشاء `.venv`، تثبيت المكتبات، تشغيل السيرفر، وفتح التطبيق في نافذة منفصلة (`Edge/Chrome App Mode`).
   - للتجربة بدون شاشة حالياً: شغّل `start.bat --demo`.
4. *(اختياري لريموت الموبايل ومتصفح التلفزيون)* شغّل PowerShell كمسؤول ونفّذ:
   ```powershell
   .\setup_windows.ps1 -CreateShortcut
   ```
   للسماح بالمنفذ `8765` على الشبكة الخاصة (Private Wi-Fi فقط) وإنشاء اختصار على سطح المكتب.

---

## إعداد شاشة سامسونج (مرة واحدة فقط)

1. **عنوان الـ IP:**
   `Settings › Connection › Network › Network Status › IP Settings`
2. **الموافقة على الاتصال:** عند الضغط على **اتصال وحفظ** في تبويب *الربط و Claude MCP*، ستظهر رسالة على الشاشة — اضغط **Allow**. يُحفظ التوكن تلقائياً ولن يُطلب مرة أخرى.
3. **تشغيل الشاشة عبر الواي فاي (Wake-on-LAN):**
   `Settings › General › Network › Expert Settings › Power On with Mobile` → **On**
   *(وفي الشاشات الأحدث: `Settings › Connection › Network › Expert Settings › Power On with Mobile`)*

---

## ربط Claude Desktop / Claude Code (MCP Server)

انسخ الإعداد الجاهز مباشرة من تبويب **الربط و Claude MCP** داخل التطبيق.

**Claude Desktop** (`%APPDATA%\Claude\claude_desktop_config.json`):
```json
{
  "mcpServers": {
    "samsung-snaptv": {
      "command": "C:\\path\\to\\samsung-snap-tv\\run_mcp.bat",
      "args": []
    }
  }
}
```

**Claude Code:**
```bash
claude mcp add samsung-snaptv -- "C:\path\to\samsung-snap-tv\run_mcp.bat"
```

أمثلة أوامر لـ Claude:
- *"افتح يوتيوب على الشاشة"*
- *"اعمل Pause للفيديو ووطّي الصوت 3 درجات"*
- *"شغّل وضع النوم: وطّي الصوت 10 مرات كل دقيقة واطفي الشاشة"*
- *"اعرض شاشة عداد الإفطار على التلفزيون"*
- *"باقي قد إيه على صلاة المغرب في القاهرة؟"*

---

## هيكل المشروع

```text
samsung-snap-tv/
├── start.bat                  # تشغيل بضغطة واحدة على Windows
├── run_mcp.bat                # مشغّل MCP Server (stdio نظيف)
├── setup_windows.ps1          # قاعدة Firewall واختصار سطح المكتب
├── requirements.txt
├── src/snaptv/
│   ├── config.py              # إعدادات Pydantic وحفظ ذري
│   ├── samsung/               # Discovery, WoL, WebSocket Keep-Alive, Apps, YouTube Cast
│   ├── audio/                 # DSP (numpy + Goertzel fallback), Snap Detector, Calibration
│   ├── automations/           # Bedtime, Screen-Time SQLite, Cairo Prayer, Meeting Guard, Scenes
│   ├── server/                # FastAPI REST + WebSockets + Pure-Python QR SVG + Seed Art
│   └── mcp_server.py          # MCP JSON-RPC 2.0 stdio server (14 أداة)
├── web/                       # Studio UI + Mobile Remote + TV Prayer/Slideshow/Ambient
└── tests/                     # اختبارات شاملة مع Mock Samsung Tizen TV
```

## التشغيل والاختبار للمطورين

```bash
PYTHONPATH=src pytest -v
PYTHONPATH=src python -m snaptv serve --demo --port 8765
PYTHONPATH=src python -m snaptv discover
```

## حل المشاكل الشائعة

- **المتصفح أو الموبايل لا يفتح `/remote`:** تأكد من تشغيل `setup_windows.ps1` وأن شبكة الواي فاي في Windows مضبوطة على **Private** وليس Public.
- **المايك لا يلتقط الطرقعـة أو يلقط الكلام:** ادخل تبويب *التحكم والصوت* واضغط خطوات **المعايرة الذكية (3 خطوات)** بالترتيب: هدوء الغرفة ← كلام عادي ← طرقعـات.
- **تشغيل الشاشة بـ Wake-on-LAN يستغرق 8–12 ثانية:** هذا طبيعي في شاشات سامسونج، ولا تضغط مرتين بسرعة بعد الإغلاق مباشرة (التطبيق يعالج التبريد تلقائياً).
- **بعض الشاشات لا تدعم `KEY_PLAY`/`KEY_PAUSE` المنفصلتين:** غيّر `play_pause_mode` في `data/config.json` إلى `"key_play_back"`.

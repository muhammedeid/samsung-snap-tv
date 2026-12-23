/* SnapTV Studio — Bilingual (AR/EN) controller, acoustic meter, browser mic streamer & WebSocket UI */

const I18N = {
  ar: {
    brandSub: "لوحة تحكم سامسونج الذكية بالصوت والأتمتة",
    tabControl: "التحكم والصوت",
    tabScenes: "الأوضاع والشاشات",
    tabAuto: "الأتمتة الذكية",
    tabSetup: "الربط و Claude MCP",
    tvOnline: "متصل بالشاشة",
    tvDemo: "وضع المحاكاة (Demo)",
    tvOffline: "غير متصل",
    qrBtn: "ريموت الموبايل",
    power: "الطاقة",
    mute: "كتم",
    acousticTitle: "مستشعر طرقعـة الأصابع (Snap Remote)",
    acousticSub: "يعزل صوت الطرقعـة عن الكلام وصوت التلفزيون بتحليل التردد والانفجار الصوتي",
    micStart: "تشغيل المايك",
    micStop: "إيقاف المايك",
    browserMicHint: "مايك المتصفح (يعمل فوراً بدون تعريفات)",
    nativeMicHint: "مايك ويندوز المباشر",
    sim1: "اختبار طرقعـة (Play/Pause)",
    sim2: "اختبار طرقعـتين (Power)",
    sim3: "اختبار 3 طرقعـات (Mute)",
    g1: "طرقعـة واحدة",
    g2: "طرقعـتان",
    g3: "3 طرقعـات",
    wizardTitle: "معايرة ذكية للغرفة (3 خطوات)",
    wizardSub: "سجّل ثواني من هدوء الغرفة وكلامك وطرقعـتك ليضبط التطبيق الحساسية تلقائياً",
    wAmbient: "1. هدوء الغرفة",
    wSpeech: "2. كلام عادي",
    wSnaps: "3. طرقعـات",
    wFinish: "حفظ المعايرة",
    wSubAmbient: "3 ثوانٍ بدون صوت",
    wSubSpeech: "تكلم بشكل طبيعي",
    wSubSnaps: "طرقع 3–5 مرات",
    logTitle: "سجل الإيماءات والأحداث",
    logSub: "آخر الأوامر والتنبيهات المباشرة",
    remoteTitle: "الريموت السريع والكيبورد",
    remoteSub: "أزرار Play/Pause صريحة بدون فتح شريط يوتيوب + كتابة مباشرة للشاشة",
    typePlaceholder: "اكتب للبحث على شاشة سامسونج...",
    sendText: "إرسال",
    urlPlaceholder: "رابط YouTube أو أي موقع...",
    castUrl: "عرض على الشاشة",
    appsTitle: "تشغيل التطبيقات السريع",
    scenesTitle: "أوضاع ذكية بضغطة واحدة",
    scenesSub: "تشغيل تطبيقات، أتمتة، أو فتح شاشات خاصة على متصفح سامسونج",
    photosTitle: "ألبوم صور العائلة المتحرك",
    photosSub: "ارفع صورك أو فيديوهاتك القصيرة لتظهر بحركة سينمائية على /tv/slideshow",
    uploadPhoto: "رفع صورة / فيديو",
    bedtimeTitle: "وضع النوم (Bedtime Fade)",
    bedtimeSub: "يخفض الصوت تدريجياً كل دقيقة ثم يغلق الشاشة تلقائياً",
    startNow: "ابدأ التلاشي الآن",
    cancel: "إلغاء",
    save: "حفظ",
    screenTitle: "الحد اليومي لوقت الشاشة",
    screenSub: "متابعة الاستخدام اليومي في SQLite مع إغلاق تلقائي عند انتهاء الحد",
    prayerTitle: "مواقيت الصلاة والإفطار (القاهرة)",
    prayerSub: "حساب فلكي دقيق يعمل بدون إنترنت + مزامنة اختيارية مع AlAdhan",
    openPrayerTv: "فتح شاشة الأذان على التلفزيون",
    refreshPrayer: "مزامنة الآن",
    meetingTitle: "حارس الاجتماعات (Meeting Guard)",
    meetingSub: "يكتم أو يوقف الشاشة تلقائياً عند استخدام Zoom / Teams / Meet للمايك",
    manualMeetingOn: "تفعيل وضع اجتماع الآن",
    manualMeetingOff: "إنهاء وضع الاجتماع",
    setupTitle: "ربط شاشة سامسونج (Tizen Wi-Fi)",
    setupSub: "اكتشف الشاشة تلقائياً أو أدخل الـ IP — وافق بضغط Allow أول مرة فقط",
    discoverBtn: "بحث تلقائي عن الشاشة",
    connectBtn: "اتصال وحفظ",
    demoToggleLabel: "تفعيل وضع المحاكاة (Samsung QLED Demo)",
    qrTitle: "ريموت الموبايل عبر QR",
    qrSub: "امسح الكود بكاميرا موبايلك على نفس الواي فاي للتحكم الكامل باللمس",
    mcpTitle: "ربط Claude / AI عبر MCP Server",
    mcpSub: "انسخ الإعداد التالي في Claude Desktop أو Claude Code للتحكم بالشاشة بالكلام",
    copyJson: "نسخ JSON",
    copyCmd: "نسخ أمر Claude Code",
    copied: "تم النسخ بنجاح",
    close: "إغلاق",
    actionNames: {
      play_pause: "تشغيل / إيقاف مؤقت",
      power_toggle: "تشغيل / إغلاق الشاشة",
      mute_toggle: "كتم / إلغاء الكتم",
      volume_up: "رفع الصوت",
      volume_down: "خفض الصوت",
    },
  },
  en: {
    brandSub: "Smart acoustic & automation suite for Samsung Tizen TV",
    tabControl: "Control & Audio",
    tabScenes: "Scenes & Screens",
    tabAuto: "Automations",
    tabSetup: "TV Setup & MCP",
    tvOnline: "TV Connected",
    tvDemo: "Demo Mode",
    tvOffline: "Offline",
    qrBtn: "Phone Remote",
    power: "Power",
    mute: "Mute",
    acousticTitle: "Finger-Snap Acoustic Remote",
    acousticSub: "Separates sharp snaps from speech and TV audio via spectral ratio & decay check",
    micStart: "Start Mic",
    micStop: "Stop Mic",
    browserMicHint: "Browser Microphone (zero setup)",
    nativeMicHint: "Windows Native Microphone",
    sim1: "Test 1 Snap (Play/Pause)",
    sim2: "Test 2 Snaps (Power)",
    sim3: "Test 3 Snaps (Mute)",
    g1: "1 Snap",
    g2: "2 Snaps",
    g3: "3 Snaps",
    wizardTitle: "3-Step Room Calibration",
    wizardSub: "Capture room silence, speech, and your snaps to auto-tune detection thresholds",
    wAmbient: "1. Room Silence",
    wSpeech: "2. Normal Speech",
    wSnaps: "3. Finger Snaps",
    wFinish: "Apply Calibration",
    wSubAmbient: "3s quiet baseline",
    wSubSpeech: "Talk normally",
    wSubSnaps: "Snap 3–5 times",
    logTitle: "Gesture & Event Log",
    logSub: "Recent triggers and TV notifications",
    remoteTitle: "Quick Remote & Keyboard",
    remoteSub: "Explicit Play/Pause keys (never OK) + direct laptop-to-TV typing",
    typePlaceholder: "Type directly into Samsung TV...",
    sendText: "Send",
    urlPlaceholder: "Paste YouTube or web URL...",
    castUrl: "Cast to TV",
    appsTitle: "Quick App Launcher",
    scenesTitle: "One-Click Smart Scenes",
    scenesSub: "Launch apps, run automations, or open full-screen TV displays",
    photosTitle: "Family Slideshow Media",
    photosSub: "Upload photos or short clips for the Ken Burns TV display at /tv/slideshow",
    uploadPhoto: "Upload Photo / Video",
    bedtimeTitle: "Bedtime Fade",
    bedtimeSub: "Steps volume down gently each minute, then switches the TV off",
    startNow: "Start Fade Now",
    cancel: "Cancel",
    save: "Save",
    screenTitle: "Daily Screen-Time Limit",
    screenSub: "Tracks daily TV usage in SQLite with automatic bedtime/limit cutoff",
    prayerTitle: "Cairo Prayer & Iftar Times",
    prayerSub: "Offline Egyptian Authority calculation with optional AlAdhan live sync",
    openPrayerTv: "Open on TV Browser",
    refreshPrayer: "Refresh Now",
    meetingTitle: "Meeting Guard",
    meetingSub: "Auto-mutes or pauses TV when Zoom / Teams / Meet uses your mic",
    manualMeetingOn: "Simulate Active Meeting",
    manualMeetingOff: "End Meeting Mode",
    setupTitle: "Samsung TV Setup (Tizen Wi-Fi)",
    setupSub: "Auto-discover on Wi-Fi or enter IP — press Allow on the TV once to pair",
    discoverBtn: "Discover TV",
    connectBtn: "Connect & Save",
    demoToggleLabel: "Enable Demo Mode (Samsung QLED Simulator)",
    qrTitle: "Mobile Remote QR Code",
    qrSub: "Scan with your phone camera on the same Wi-Fi for a tactile touch remote",
    mcpTitle: "Claude / AI MCP Server",
    mcpSub: "Paste into Claude Desktop or Claude Code to control your TV in plain language",
    copyJson: "Copy JSON",
    copyCmd: "Copy Claude Code Command",
    copied: "Copied to clipboard",
    close: "Close",
    actionNames: {
      play_pause: "Play / Pause",
      power_toggle: "Power On / Off",
      mute_toggle: "Mute Toggle",
      volume_up: "Volume Up",
      volume_down: "Volume Down",
    },
  },
};

const appState = {
  lang: "ar",
  status: null,
  ws: null,
  micStream: null,
  micCtx: null,
  micWs: null,
  meterHistory: new Array(60).fill(0),
  lastSnapFlash: 0,
  wizardPhase: null,
  scenes: [],
  apps: [],
  mcpConfig: null,
};

const $ = (id) => document.getElementById(id);

function t(key) {
  return (I18N[appState.lang] && I18N[appState.lang][key]) || I18N.en[key] || key;
}

function toast(msg, kind = "info") {
  const wrap = $("toast-container");
  if (!wrap) return;
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  el.textContent = msg;
  wrap.appendChild(el);
  setTimeout(() => {
    el.style.opacity = "0";
    setTimeout(() => el.remove(), 220);
  }, 3600);
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: opts.body instanceof FormData ? undefined : { "Content-Type": "application/json" },
    ...opts,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `HTTP ${res.status}`);
  }
  return data;
}

function fmtSeconds(sec) {
  const s = Math.max(0, Math.floor(sec || 0));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const rem = s % 60;
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
}

function applyLanguage() {
  const dir = appState.lang === "ar" ? "rtl" : "ltr";
  document.documentElement.lang = appState.lang;
  document.documentElement.dir = dir;
  $("lang-toggle").textContent = appState.lang === "ar" ? "EN" : "عربي";

  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const k = el.getAttribute("data-i18n");
    if (k && I18N[appState.lang][k]) {
      el.textContent = t(k);
    }
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
    const k = el.getAttribute("data-i18n-placeholder");
    if (k && I18N[appState.lang][k]) {
      el.placeholder = t(k);
    }
  });
  renderScenes();
  renderApps();
  if (appState.status) {
    renderStatus(appState.status);
  }
}

async function toggleLanguage() {
  appState.lang = appState.lang === "ar" ? "en" : "ar";
  applyLanguage();
  try {
    await api("/api/config/language", {
      method: "PUT",
      body: JSON.stringify({ language: appState.lang }),
    });
  } catch (_) {}
}

function switchTab(tabName) {
  document.querySelectorAll(".tab-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === tabName);
  });
  document.querySelectorAll(".tab-pane").forEach((p) => {
    p.classList.toggle("hidden", p.id !== `pane-${tabName}`);
  });
}

function renderStatus(st) {
  appState.status = st;
  const tv = st.tv || {};
  const chip = $("tv-status-chip");
  const chipText = $("tv-status-text");
  chip.classList.remove("online", "demo");
  if (tv.demo_mode) {
    chip.classList.add("online", "demo");
    chipText.textContent = t("tvDemo");
  } else if (tv.connected) {
    chip.classList.add("online");
    chipText.textContent = `${t("tvOnline")} · ${tv.name || tv.ip}`;
  } else {
    chipText.textContent = t("tvOffline");
  }

  // Demo TV strip
  const strip = $("demo-tv-strip");
  if (strip) {
    const pBadge = tv.power_state === "on" ? "on" : "off";
    const playTxt = tv.is_paused
      ? appState.lang === "ar"
        ? "متوقف مؤقتاً"
        : "Paused"
      : appState.lang === "ar"
      ? "يعمل"
      : "Playing";
    const volTxt = tv.volume !== null && tv.volume !== undefined ? `VOL ${tv.volume}` : "";
    const muteTxt = tv.is_muted ? (appState.lang === "ar" ? "مكتوم" : "MUTED") : "";
    strip.innerHTML = `
      <div class="row">
        <span class="badge-inline ${pBadge}">${(tv.power_state || "unknown").toUpperCase()}</span>
        <strong>${tv.active_app || tv.name || "Samsung TV"}</strong>
        <span class="badge-inline">${playTxt}</span>
        ${volTxt ? `<span class="mono" style="color:var(--ink-muted)">${volTxt}</span>` : ""}
        ${muteTxt ? `<span class="badge-inline off">${muteTxt}</span>` : ""}
      </div>
      <span class="mono" style="color:var(--ink-soft)">${tv.last_key || tv.ip || ""}</span>
    `;
  }

  // Audio button & calibration stats
  const aud = st.audio || {};
  const micBtn = $("mic-toggle-btn");
  if (micBtn) {
    micBtn.textContent = aud.running ? t("micStop") : t("micStart");
    micBtn.className = aud.running ? "btn btn-danger" : "btn btn-primary";
  }
  const cal = aud.calibration || {};
  if ($("cal-noise")) $("cal-noise").textContent = Number(cal.noise_floor || 0).toFixed(4);
  if ($("cal-ratio")) $("cal-ratio").textContent = Number(cal.min_high_low_ratio || 0).toFixed(2);
  if ($("cal-rms")) $("cal-rms").textContent = Number(cal.min_rms || 0).toFixed(3);
  if ($("gesture-1-action"))
    $("gesture-1-action").textContent =
      t("actionNames")[(aud.gesture_map || {})["1"]] || (aud.gesture_map || {})["1"] || "play_pause";
  if ($("gesture-2-action"))
    $("gesture-2-action").textContent =
      t("actionNames")[(aud.gesture_map || {})["2"]] || (aud.gesture_map || {})["2"] || "power_toggle";
  if ($("gesture-3-action"))
    $("gesture-3-action").textContent =
      t("actionNames")[(aud.gesture_map || {})["3"]] || (aud.gesture_map || {})["3"] || "mute_toggle";

  // Bedtime
  const bt = st.bedtime || {};
  if ($("bedtime-enabled")) $("bedtime-enabled").checked = !!bt.enabled;
  if ($("bedtime-time") && document.activeElement !== $("bedtime-time")) $("bedtime-time").value = bt.start_time || "23:00";
  if ($("bedtime-steps") && document.activeElement !== $("bedtime-steps")) $("bedtime-steps").value = bt.steps || 10;
  if ($("bedtime-interval") && document.activeElement !== $("bedtime-interval")) $("bedtime-interval").value = bt.interval_seconds || 60;
  if ($("bedtime-poweroff")) $("bedtime-poweroff").checked = bt.power_off_after !== false;
  if ($("bedtime-live")) {
    $("bedtime-live").textContent = bt.active
      ? `${appState.lang === "ar" ? "نشط — متبقي" : "Active — remaining"}: ${bt.remaining_steps}/${bt.total_steps} (${bt.next_step_in_seconds}s)`
      : appState.lang === "ar"
      ? "غير نشط حالياً"
      : "Idle";
  }

  // Screen-time
  const sc = st.screentime || {};
  if ($("st-enabled")) $("st-enabled").checked = !!sc.enabled;
  if ($("st-limit") && document.activeElement !== $("st-limit")) $("st-limit").value = sc.daily_limit_minutes || 120;
  if ($("st-autooff")) $("st-autooff").checked = sc.auto_power_off !== false;
  if ($("st-usage-label"))
    $("st-usage-label").textContent = `${sc.used_minutes || 0} / ${sc.effective_limit_minutes || 120} min`;
  if ($("st-bar")) {
    $("st-bar").style.width = `${Math.min(100, sc.percent_used || 0)}%`;
    $("st-bar").classList.toggle("warn", (sc.percent_used || 0) >= 85);
  }
  renderScreenChart(sc.history || []);

  // Prayer
  const pr = st.prayer || {};
  if ($("prayer-enabled")) $("prayer-enabled").checked = !!pr.enabled;
  if ($("prayer-automute")) $("prayer-automute").checked = !!pr.auto_mute_on_azan;
  if ($("prayer-restore") && document.activeElement !== $("prayer-restore"))
    $("prayer-restore").value = pr.restore_after_minutes ?? 4;
  if ($("prayer-action")) $("prayer-action").value = pr.action || "mute";
  renderPrayerGrid(pr);

  // Meeting Guard
  const mg = st.meeting || {};
  if ($("mg-enabled")) $("mg-enabled").checked = !!mg.enabled;
  if ($("mg-action")) $("mg-action").value = mg.action || "mute";
  if ($("mg-status-text")) {
    if (mg.in_meeting) {
      $("mg-status-text").textContent =
        appState.lang === "ar"
          ? `في اجتماع الآن ${mg.active_apps.length ? "(" + mg.active_apps.join(", ") + ")" : "(يدوي)"}`
          : `Meeting active ${mg.active_apps.length ? "(" + mg.active_apps.join(", ") + ")" : "(manual)"}`;
      $("mg-status-text").style.color = "var(--amber)";
    } else {
      $("mg-status-text").textContent =
        appState.lang === "ar" ? "لا يوجد اجتماع نشط" : "No active meeting";
      $("mg-status-text").style.color = "var(--ink-muted)";
    }
  }
  if ($("mg-toggle-btn")) {
    $("mg-toggle-btn").textContent = mg.manual_meeting ? t("manualMeetingOff") : t("manualMeetingOn");
    $("mg-toggle-btn").dataset.active = mg.manual_meeting ? "1" : "0";
  }

  // Setup inputs (don't overwrite while editing)
  if ($("cfg-ip") && document.activeElement !== $("cfg-ip")) $("cfg-ip").value = tv.ip && !tv.ip.includes("Demo") ? tv.ip : "";
  if ($("cfg-mac") && document.activeElement !== $("cfg-mac")) $("cfg-mac").value = tv.mac && tv.mac !== "AA:BB:CC:DD:EE:FF" ? tv.mac : "";
  if ($("cfg-name") && document.activeElement !== $("cfg-name")) $("cfg-name").value = tv.name || "";
  if ($("cfg-demo")) $("cfg-demo").checked = !!tv.demo_mode;

  // Initial logs
  if (st.logs && !$("log-list").dataset.loaded) {
    $("log-list").dataset.loaded = "1";
    $("log-list").innerHTML = "";
    st.logs.forEach((entry) => prependLog(entry.type, entry.data, entry.ts));
  }
}

function renderScreenChart(history) {
  const el = $("st-chart");
  if (!el || !history.length) return;
  const maxVal = Math.max(10, ...history.map((h) => h.minutes || 0));
  el.innerHTML = history
    .map((item, idx) => {
      const pct = Math.max(6, Math.round(((item.minutes || 0) / maxVal) * 100));
      const dayLbl = (item.date || "").slice(5);
      return `<div class="bar-col" title="${item.date}: ${item.minutes} min">
        <div class="bar ${idx === history.length - 1 ? "today" : ""}" style="height:${pct}%"></div>
        <span>${dayLbl}</span>
      </div>`;
    })
    .join("");
}

function renderPrayerGrid(pr) {
  const list = $("prayer-grid");
  if (!list || !pr.timings) return;
  const nextName = pr.next_prayer ? pr.next_prayer.name : "";
  const namesAr = { Fajr: "الفجر", Sunrise: "الشروق", Dhuhr: "الظهر", Asr: "العصر", Maghrib: "المغرب", Isha: "العشاء" };
  list.innerHTML = ["Fajr", "Sunrise", "Dhuhr", "Asr", "Maghrib", "Isha"]
    .map(
      (k) => `<div class="prayer-item ${k === nextName ? "next" : ""}">
        <span class="p-name">${appState.lang === "ar" ? namesAr[k] : k}</span>
        <span class="p-time">${pr.timings[k]}</span>
      </div>`
    )
    .join("");
  if ($("prayer-next") && pr.next_prayer) {
    const label = appState.lang === "ar" ? pr.next_prayer.name_ar : pr.next_prayer.name;
    $("prayer-next").textContent = `${label} · ${pr.next_prayer.time} (${fmtSeconds(pr.next_prayer.seconds_until)})`;
  }
}

function renderApps() {
  const wrap = $("apps-grid");
  if (!wrap || !appState.apps.length) return;
  wrap.innerHTML = appState.apps
    .map(
      (a) =>
        `<button class="app-tile" data-app="${a.slug}">${appState.lang === "ar" ? a.name_ar : a.name}</button>`
    )
    .join("");
  wrap.querySelectorAll(".app-tile").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await api("/api/tv/app", { method: "POST", body: JSON.stringify({ app: btn.dataset.app }) });
        toast(`${btn.textContent}`, "success");
      } catch (e) {
        toast(e.message, "error");
      }
    });
  });
}

function renderScenes() {
  const wrap = $("scenes-grid");
  if (!wrap || !appState.scenes.length) return;
  const icons = {
    film: "▶",
    play: "◉",
    moon: "☾",
    clock: "◷",
    image: "▣",
    frame: "▤",
    shield: "◈",
    power: "⏻",
  };
  wrap.innerHTML = appState.scenes
    .map(
      (s) => `<button class="scene-tile" data-scene="${s.id}">
        <div class="scene-icon">${icons[s.icon] || "•"}</div>
        <strong>${appState.lang === "ar" ? s.name_ar : s.name_en}</strong>
        <span>${appState.lang === "ar" ? s.description_ar : s.description_en}</span>
      </button>`
    )
    .join("");
  wrap.querySelectorAll(".scene-tile").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await api(`/api/scenes/${btn.dataset.scene}/run`, { method: "POST" });
        toast(`${btn.querySelector("strong").textContent}`, "success");
        refreshStatus();
      } catch (e) {
        toast(e.message, "error");
      }
    });
  });
}

function prependLog(type, data, ts) {
  const list = $("log-list");
  if (!list) return;
  const timeStr = new Date((ts || Date.now() / 1000) * 1000).toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
  let text = "";
  if (type === "gesture") {
    const act = t("actionNames")[data.action] || data.action;
    text = `${data.snap_count}× Snap → ${act} (${Math.round((data.confidence || 0) * 100)}%)`;
  } else if (type === "notification") {
    text = appState.lang === "ar" ? data.message_ar || data.message_en : data.message_en || data.message_ar;
  } else {
    text = `${type}`;
  }
  const item = document.createElement("div");
  item.className = "log-item";
  item.innerHTML = `<span>${text}</span><span class="log-time">${timeStr}</span>`;
  list.prepend(item);
  while (list.children.length > 25) list.lastChild.remove();
}

/* Acoustic Canvas Renderer */
function drawMeter() {
  const canvas = $("audio-canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  const dpr = window.devicePixelRatio || 1;
  const w = canvas.clientWidth;
  const h = canvas.clientHeight;
  if (canvas.width !== w * dpr || canvas.height !== h * dpr) {
    canvas.width = w * dpr;
    canvas.height = h * dpr;
  }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);

  // Threshold reference line
  ctx.strokeStyle = "rgba(227, 168, 73, 0.28)";
  ctx.setLineDash([4, 4]);
  ctx.beginPath();
  ctx.moveTo(0, h * 0.42);
  ctx.lineTo(w, h * 0.42);
  ctx.stroke();
  ctx.setLineDash([]);

  const hist = appState.meterHistory;
  const barW = w / hist.length;
  const isFlashing = Date.now() - appState.lastSnapFlash < 420;
  for (let i = 0; i < hist.length; i++) {
    const val = Math.max(0.03, Math.min(1, hist[i]));
    const bh = val * (h - 14);
    ctx.fillStyle = isFlashing ? "#3ecf8e" : val > 0.58 ? "#e3a849" : "rgba(243, 240, 232, 0.26)";
    ctx.fillRect(i * barW + 1, h - bh - 4, Math.max(2, barW - 3), bh);
  }
}

/* Browser Mic PCM 16kHz WebSocket Streamer */
async function startBrowserMic() {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    toast("Browser mic unavailable — use Simulation buttons.", "error");
    return false;
  }
  const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false } });
  const ctx = new (window.AudioContext || window.webkitAudioContext)();
  const source = ctx.createMediaStreamSource(stream);
  const proc = ctx.createScriptProcessor(1024, 1, 1);
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  const ws = new WebSocket(`${proto}//${location.host}/ws/mic`);
  ws.binaryType = "arraybuffer";

  const targetRate = 16000;
  const ratio = ctx.sampleRate / targetRate;
  proc.onaudioprocess = (ev) => {
    if (ws.readyState !== 1) return;
    const input = ev.inputBuffer.getChannelData(0);
    const outLen = Math.floor(input.length / ratio);
    const pcm = new Int16Array(outLen);
    for (let i = 0; i < outLen; i++) {
      const sample = Math.max(-1, Math.min(1, input[Math.floor(i * ratio)] || 0));
      pcm[i] = sample < 0 ? sample * 32768 : sample * 32767;
    }
    ws.send(pcm.buffer);
  };
  source.connect(proc);
  proc.connect(ctx.destination);
  appState.micStream = stream;
  appState.micCtx = ctx;
  appState.micWs = ws;
  return true;
}

function stopBrowserMic() {
  if (appState.micWs) {
    appState.micWs.close();
    appState.micWs = null;
  }
  if (appState.micCtx) {
    appState.micCtx.close().catch(() => {});
    appState.micCtx = null;
  }
  if (appState.micStream) {
    appState.micStream.getTracks().forEach((tr) => tr.stop());
    appState.micStream = null;
  }
}

async function toggleMic() {
  const running = appState.status && appState.status.audio && appState.status.audio.running;
  try {
    if (running) {
      stopBrowserMic();
      await api("/api/audio/stop", { method: "POST" });
    } else {
      const devIdx = Number($("mic-device-select").value);
      const source = devIdx === -1 ? "browser" : "auto";
      const res = await api("/api/audio/start", {
        method: "POST",
        body: JSON.stringify({ device_index: devIdx, source }),
      });
      if (res.audio && res.audio.source === "browser") {
        await startBrowserMic();
      }
    }
    refreshStatus();
  } catch (e) {
    toast(e.message, "error");
  }
}

/* Calibration Wizard */
async function runCalibrationStep(phase) {
  try {
    if (!appState.micStream && (!appState.status || appState.status.audio.source !== "native")) {
      await startBrowserMic().catch(() => {});
    }
    await api("/api/audio/calibrate/start", { method: "POST", body: JSON.stringify({ phase }) });
    document.querySelectorAll(".wizard-step").forEach((el) => {
      el.classList.toggle("active", el.dataset.phase === phase);
    });
    toast(
      appState.lang === "ar"
        ? `جاري تسجيل مرحلة: ${phase} لمدة 3.5 ثوانٍ...`
        : `Recording ${phase} for 3.5 seconds...`,
      "info"
    );
    setTimeout(async () => {
      const el = document.querySelector(`.wizard-step[data-phase="${phase}"]`);
      if (el) {
        el.classList.remove("active");
        el.classList.add("done");
      }
      if (phase === "snaps") {
        const fin = await api("/api/audio/calibrate/finish", { method: "POST" });
        toast(
          appState.lang === "ar"
            ? `تمت المعايرة! درجة الفصل: ${fin.report.quality_score}/100`
            : `Calibrated! Separation score: ${fin.report.quality_score}/100`,
          "success"
        );
        refreshStatus();
      }
    }, 3500);
  } catch (e) {
    toast(e.message, "error");
  }
}

/* Photos Manager */
async function loadPhotos() {
  const res = await api("/api/media/photos");
  const wrap = $("photo-grid");
  if (!wrap) return;
  wrap.innerHTML = (res.items || [])
    .map(
      (item) => `<div class="photo-card">
        ${item.kind === "video" ? `<video src="${item.url}" muted loop autoplay></video>` : `<img src="${item.url}" alt="${item.name}" loading="lazy"/>`}
        <button class="photo-del" data-name="${item.name}" title="Delete">✕</button>
      </div>`
    )
    .join("");
  wrap.querySelectorAll(".photo-del").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await api(`/api/media/photos/${encodeURIComponent(btn.dataset.name)}`, { method: "DELETE" });
      loadPhotos();
    });
  });
}

/* QR & MCP Loader */
async function loadQrAndMcp() {
  try {
    const qr = await api("/api/qr?path=/remote");
    if ($("qr-svg-inline")) $("qr-svg-inline").innerHTML = qr.svg;
    if ($("qr-svg-modal")) $("qr-svg-modal").innerHTML = qr.svg;
    if ($("qr-url-inline")) $("qr-url-inline").textContent = qr.url;
    if ($("qr-url-modal")) $("qr-url-modal").textContent = qr.url;
  } catch (_) {}

  try {
    const mcp = await api("/api/mcp-config");
    appState.mcpConfig = mcp;
    if ($("mcp-json-block")) $("mcp-json-block").textContent = JSON.stringify(mcp.claude_desktop_config, null, 2);
    if ($("mcp-cmd-block")) $("mcp-cmd-block").textContent = mcp.claude_code_command;
  } catch (_) {}
}

async function loadAudioDevices() {
  try {
    const res = await api("/api/audio/devices");
    const sel = $("mic-device-select");
    if (!sel) return;
    sel.innerHTML = (res.devices || [])
      .map((d) => `<option value="${d.index}">${d.name}</option>`)
      .join("");
  } catch (_) {}
}

async function refreshStatus() {
  try {
    const st = await api("/api/status");
    renderStatus(st);
  } catch (_) {}
}

function connectEventsWS() {
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  const ws = new WebSocket(`${proto}//${location.host}/ws/events`);
  appState.ws = ws;
  ws.onmessage = (ev) => {
    try {
      const msg = JSON.parse(ev.data);
      if (msg.type === "snapshot") {
        appState.lang = msg.data.language || appState.lang;
        applyLanguage();
        renderStatus(msg.data);
      } else if (msg.type === "tv_status") {
        if (appState.status) {
          appState.status.tv = msg.data;
          renderStatus(appState.status);
        }
      } else if (msg.type === "audio_meter") {
        const d = msg.data;
        const norm = Math.max(0, Math.min(1, (d.db + 70) / 62));
        appState.meterHistory.push(norm);
        appState.meterHistory.shift();
        if ($("m-db")) $("m-db").textContent = `${d.db.toFixed(1)} dB`;
        if ($("m-ratio")) $("m-ratio").textContent = d.ratio.toFixed(2);
        if ($("m-crest")) $("m-crest").textContent = d.crest.toFixed(2);
        if ($("m-floor")) $("m-floor").textContent = d.noise_floor.toFixed(4);
        drawMeter();
      } else if (msg.type === "gesture") {
        appState.lastSnapFlash = Date.now();
        appState.meterHistory[appState.meterHistory.length - 1] = 0.96;
        drawMeter();
        prependLog("gesture", msg.data, msg.data.timestamp);
      } else if (msg.type === "notification") {
        prependLog("notification", msg.data, Date.now() / 1000);
        toast(
          appState.lang === "ar" ? msg.data.message_ar : msg.data.message_en,
          msg.data.level === "error" ? "error" : "info"
        );
      } else if (msg.type === "bedtime_status" || msg.type === "screentime_status" || msg.type === "meeting_status") {
        refreshStatus();
      }
    } catch (_) {}
  };
  ws.onclose = () => setTimeout(connectEventsWS, 2500);
}

/* Wire Events */
function bindEvents() {
  $("lang-toggle").addEventListener("click", toggleLanguage);
  document.querySelectorAll(".tab-btn").forEach((b) =>
    b.addEventListener("click", () => switchTab(b.dataset.tab))
  );

  // Header quick buttons
  $("hdr-power-btn").addEventListener("click", () =>
    api("/api/tv/power", { method: "POST", body: JSON.stringify({ action: "toggle" }) }).catch((e) =>
      toast(e.message, "error")
    )
  );
  $("hdr-mute-btn").addEventListener("click", () =>
    api("/api/tv/volume", { method: "POST", body: JSON.stringify({ action: "mute" }) }).catch((e) =>
      toast(e.message, "error")
    )
  );
  $("hdr-qr-btn").addEventListener("click", () => $("qr-modal").classList.remove("hidden"));
  $("qr-modal-close").addEventListener("click", () => $("qr-modal").classList.add("hidden"));
  $("qr-modal").addEventListener("click", (e) => {
    if (e.target === $("qr-modal")) $("qr-modal").classList.add("hidden");
  });

  // Audio controls
  $("mic-toggle-btn").addEventListener("click", toggleMic);
  [1, 2, 3].forEach((n) => {
    $(`sim-${n}-btn`).addEventListener("click", async () => {
      try {
        await api("/api/audio/simulate", { method: "POST", body: JSON.stringify({ count: n }) });
        refreshStatus();
      } catch (e) {
        toast(e.message, "error");
      }
    });
  });

  // Calibration wizard
  document.querySelectorAll(".wizard-step").forEach((btn) =>
    btn.addEventListener("click", () => runCalibrationStep(btn.dataset.phase))
  );

  // Remote buttons
  document.querySelectorAll("[data-tv-key]").forEach((btn) => {
    btn.addEventListener("click", () =>
      api("/api/tv/key", { method: "POST", body: JSON.stringify({ key: btn.dataset.tvKey }) }).catch((e) =>
        toast(e.message, "error")
      )
    );
  });
  document.querySelectorAll("[data-tv-media]").forEach((btn) => {
    btn.addEventListener("click", () =>
      api("/api/tv/media", { method: "POST", body: JSON.stringify({ action: btn.dataset.tvMedia }) }).catch((e) =>
        toast(e.message, "error")
      )
    );
  });
  $("send-text-btn").addEventListener("click", async () => {
    const inp = $("tv-text-input");
    if (!inp.value.trim()) return;
    try {
      await api("/api/tv/text", { method: "POST", body: JSON.stringify({ text: inp.value, press_enter: true }) });
      inp.value = "";
      toast("Text sent to TV", "success");
    } catch (e) {
      toast(e.message, "error");
    }
  });
  $("tv-text-input").addEventListener("keydown", (e) => {
    if (e.key === "Enter") $("send-text-btn").click();
  });
  $("cast-url-btn").addEventListener("click", async () => {
    const inp = $("tv-url-input");
    if (!inp.value.trim()) return;
    try {
      await api("/api/tv/open-url", { method: "POST", body: JSON.stringify({ url: inp.value }) });
      inp.value = "";
      toast("Opened on TV", "success");
    } catch (e) {
      toast(e.message, "error");
    }
  });

  // Photos upload
  $("photo-upload-input").addEventListener("change", async (e) => {
    const files = Array.from(e.target.files || []);
    for (const file of files) {
      const fd = new FormData();
      fd.append("file", file);
      await api("/api/media/photos/upload", { method: "POST", body: fd }).catch((err) =>
        toast(err.message, "error")
      );
    }
    e.target.value = "";
    loadPhotos();
  });

  // Bedtime
  $("bedtime-save-btn").addEventListener("click", async () => {
    await api("/api/automations/bedtime", {
      method: "PUT",
      body: JSON.stringify({
        enabled: $("bedtime-enabled").checked,
        start_time: $("bedtime-time").value,
        steps: Number($("bedtime-steps").value),
        interval_seconds: Number($("bedtime-interval").value),
        power_off_after: $("bedtime-poweroff").checked,
      }),
    });
    toast(t("save"), "success");
    refreshStatus();
  });
  $("bedtime-start-btn").addEventListener("click", async () => {
    await api("/api/automations/bedtime/start", { method: "POST", body: JSON.stringify({}) });
    refreshStatus();
  });
  $("bedtime-cancel-btn").addEventListener("click", async () => {
    await api("/api/automations/bedtime/cancel", { method: "POST" });
    refreshStatus();
  });

  // Screen-time
  $("st-save-btn").addEventListener("click", async () => {
    await api("/api/automations/screentime", {
      method: "PUT",
      body: JSON.stringify({
        enabled: $("st-enabled").checked,
        daily_limit_minutes: Number($("st-limit").value),
        warn_before_minutes: 5,
        auto_power_off: $("st-autooff").checked,
      }),
    });
    toast(t("save"), "success");
    refreshStatus();
  });
  $("st-extend-btn").addEventListener("click", async () => {
    await api("/api/automations/screentime/extend", { method: "POST", body: JSON.stringify({ minutes: 30 }) });
    refreshStatus();
  });
  $("st-reset-btn").addEventListener("click", async () => {
    await api("/api/automations/screentime/reset", { method: "POST" });
    refreshStatus();
  });

  // Prayer
  $("prayer-save-btn").addEventListener("click", async () => {
    await api("/api/automations/prayer", {
      method: "PUT",
      body: JSON.stringify({
        enabled: $("prayer-enabled").checked,
        auto_mute_on_azan: $("prayer-automute").checked,
        action: $("prayer-action").value,
        restore_after_minutes: Number($("prayer-restore").value),
      }),
    });
    toast(t("save"), "success");
    refreshStatus();
  });
  $("prayer-refresh-btn").addEventListener("click", async () => {
    await api("/api/automations/prayer/refresh", { method: "POST" });
    refreshStatus();
    toast("Updated", "success");
  });
  $("prayer-open-tv-btn").addEventListener("click", () =>
    api("/api/scenes/prayer_screen/run", { method: "POST" })
      .then(() => toast("Opened on TV", "success"))
      .catch((e) => toast(e.message, "error"))
  );

  // Meeting Guard
  $("mg-save-btn").addEventListener("click", async () => {
    await api("/api/automations/meeting", {
      method: "PUT",
      body: JSON.stringify({
        enabled: $("mg-enabled").checked,
        action: $("mg-action").value,
        auto_restore: true,
        poll_interval_seconds: 3,
      }),
    });
    toast(t("save"), "success");
    refreshStatus();
  });
  $("mg-toggle-btn").addEventListener("click", async () => {
    const next = $("mg-toggle-btn").dataset.active !== "1";
    await api("/api/automations/meeting/toggle", { method: "POST", body: JSON.stringify({ active: next }) });
    refreshStatus();
  });

  // Setup Discovery & Connect
  $("discover-btn").addEventListener("click", async () => {
    const box = $("discover-results");
    box.innerHTML = `<div style="color:var(--ink-muted);font-size:12px">Scanning Wi-Fi...</div>`;
    try {
      const res = await api("/api/tv/discover?subnet_scan=true", { method: "POST" });
      if (!res.devices.length) {
        box.innerHTML = `<div style="color:var(--ink-muted);font-size:12px">No Samsung TV found automatically. Enter IP manually or use Demo Mode.</div>`;
        return;
      }
      box.innerHTML = res.devices
        .map(
          (d) => `<div class="tv-item">
            <div><strong>${d.name}</strong> <span class="mono" style="color:var(--ink-muted)">${d.ip}</span><br/><small style="color:var(--ink-soft)">${d.model} · MAC ${d.mac || "n/a"}</small></div>
            <button class="btn btn-sm btn-primary" data-pick-ip="${d.ip}" data-pick-mac="${d.mac}" data-pick-name="${d.name}" data-pick-model="${d.model}">Select</button>
          </div>`
        )
        .join("");
      box.querySelectorAll("[data-pick-ip]").forEach((b) =>
        b.addEventListener("click", () => {
          $("cfg-ip").value = b.dataset.pickIp;
          $("cfg-mac").value = b.dataset.pickMac;
          $("cfg-name").value = b.dataset.pickName;
          $("cfg-demo").checked = false;
        })
      );
    } catch (e) {
      box.innerHTML = `<div style="color:#f4a498;font-size:12px">${e.message}</div>`;
    }
  });

  $("connect-btn").addEventListener("click", async () => {
    try {
      await api("/api/tv/connect", {
        method: "POST",
        body: JSON.stringify({
          ip: $("cfg-ip").value.trim(),
          mac: $("cfg-mac").value.trim(),
          name: $("cfg-name").value.trim(),
          demo_mode: $("cfg-demo").checked,
        }),
      });
      toast("Connected!", "success");
      refreshStatus();
    } catch (e) {
      toast(e.message, "error");
    }
  });

  // Copy MCP
  $("copy-mcp-json").addEventListener("click", async () => {
    await navigator.clipboard.writeText($("mcp-json-block").textContent);
    toast(t("copied"), "success");
  });
  $("copy-mcp-cmd").addEventListener("click", async () => {
    await navigator.clipboard.writeText($("mcp-cmd-block").textContent);
    toast(t("copied"), "success");
  });
}

/* Boot */
(async function init() {
  bindEvents();
  drawMeter();
  await Promise.all([
    api("/api/tv/apps").then((r) => {
      appState.apps = r.apps || [];
      renderApps();
    }),
    api("/api/scenes").then((r) => {
      appState.scenes = r.scenes || [];
      renderScenes();
    }),
    loadAudioDevices(),
    loadPhotos(),
    loadQrAndMcp(),
  ]);
  await refreshStatus();
  applyLanguage();
  connectEventsWS();
  setInterval(() => {
    if (appState.status && appState.status.prayer) {
      if (appState.status.prayer.next_prayer && appState.status.prayer.next_prayer.seconds_until > 0) {
        appState.status.prayer.next_prayer.seconds_until -= 1;
        renderPrayerGrid(appState.status.prayer);
      }
    }
  }, 1000);
})();

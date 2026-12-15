import os, json, time, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
OR_KEY = os.environ.get("OPENROUTER_API_KEY", "").strip()
TG_TOKEN = os.environ.get("TG_BOT_TOKEN", "").strip()
TG_CHAT = os.environ.get("TG_CHAT_ID", "").strip()

def kyiv_now(): return datetime.now(timezone.utc) + timedelta(hours=2)

def req_json(url, data=None, headers=None, timeout=45):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

def get_market_and_trends():
    # 1. Робочі RSS-стрічки новин та запитів ринку
    urls = [
        ("Крипто", "https://cointelegraph.com"),
        ("AI/Стартапи", "https://techcrunch.com"),
        ("Тренди розробки", "https://hnrss.org")
    ]
    res = []
    for tag, u in urls:
        try:
            xml_data = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=8).read()
            for item in ET.fromstring(xml_data).findall(".//item/title")[:2]:
                if item.text: res.append(f"[{tag}] {item.text.strip()}")
        except: pass

    # 2. Живий індекс страху та жадібності для Трейдера
    fng = "невідомо"
    try:
        fng_data = req_json("https://alternative.me", timeout=8)["data"][0]
        fng = f"{fng_data['value']}/100 ({fng_data['value_classification']})"
    except: pass

    return ("\n".join(res) or "Без свіжих RSS."), fng

def ask_ai(prompt):
    ticks = chr(96) * 3
    def clean(t):
        t = t.strip().removeprefix(ticks + "json").removeprefix(ticks).removesuffix(ticks).strip()
        s, e = t.find("{"), t.rfind("}")
        return json.loads(t[s:e+1] if s != -1 and e != -1 else t, strict=False)

    # 1. СПОЧАТКУ OPENROUTER (перебираємо надійні безкоштовні моделі)
    if OR_KEY:
        or_url = "https://" + ".".join(["openrouter", "ai"]) + "/api/v1/chat/completions"
        for attempt in range(2):
            try:
                r = req_json(
                    or_url,
                    {
                        "model": "openrouter/free",
                        "response_format": {"type": "json_object"},
                        "messages": [{"role": "user", "content": prompt}]
                    },
                    {"Content-Type": "application/json", "Authorization": f"Bearer {OR_KEY}", "HTTP-Referer": "https://github.com", "X-Title": "CyberCity"},
                    45
                )
                ans = clean(r["choices"][0]["message"]["content"])
                ans["_eng"] = "OpenRouter"
                return ans
            except Exception as e:
                print(f"OpenRouter спроба {attempt+1} помилка: {e}")
                time.sleep(2)

    # 2. РЕЗЕРВНИЙ GEMINI (актуальні стабільні моделі)
    if API_KEY:
        g_url = "https://" + "".join(["generativelanguage", ".", "googleapis", ".", "com"]) + "/v1beta/"
        for m in ["models/gemini-2.5-flash", "models/gemini-2.0-flash"]:
            try:
                r = req_json(f"{g_url}{m}:generateContent?key={API_KEY}", {"contents": [{"parts": [{"text": prompt}]}]}, {"Content-Type": "application/json"}, 40)
                ans = clean(r["candidates"][0]["content"]["parts"][0]["text"])
                ans["_eng"] = "Gemini"
                return ans
            except Exception as e:
                print(f"Gemini [{m}] помилка: {e}")
                time.sleep(1)

    print("КРИТИЧНО: Жоден ШІ не відповів!")
    return None

# Живий курс BTC (з виправленим URL)
btc = 95000.0
try: btc = round(float(req_json("https://" + "".join(["api", ".", "coingecko", ".", "com"]) + "/api/v3/simple/price?ids=bitcoin&vs_currencies=usd", timeout=10)["bitcoin"]["usd"]), 2)
except: pass

tg_base = "https://" + ".".join(["api", "telegram", "org"]) + "/bot" + TG_TOKEN
order = ""
try:
    for u in reversed(req_json(f"{tg_base}/getUpdates?limit=10", timeout=10).get("result", [])):
        m = u.get("message", {})
        if str(m.get("chat", {}).get("id")) == TG_CHAT and m.get("text") and not m["text"].startswith("/"):
            order = m["text"].strip(); break
except: pass

rules = open("rules.txt", encoding="utf-8").read().strip() if os.path.exists("rules.txt") else "1. Розвивати місто."
now = kyiv_now().strftime("%H:%M")
trends_text, fng_index = get_market_and_trends()

# Завантажуємо попередні дані та рівні кваліфікації агентів
prev_state = json.load(open("city_state.json", encoding="utf-8")) if os.path.exists("city_state.json") else {}
levels = prev_state.get("levels", {"mayor": 1, "school": 1, "crypto": 1, "hackers": 1, "workers": 1, "dev": 1})

# Промпт із живою взаємодією, аудитом безпеки та навчанням у Школі
prompt = (
    f"Ти 6 AI-агентів живого офісу (BTC=${btc}, Fear&Greed={fng_index}). Наказ: '{order or 'Планова зміна: створити корисний скрипт/сайт, перевірити на дірки та підняти кваліфікацію'}'.\n"
    f"Поточні рівні кваліфікації: Розробник Lvl {levels['dev']}, Хакер Lvl {levels['hackers']}, Спеціаліст Lvl {levels['workers']}, Трейдер Lvl {levels['crypto']}.\n"
    f"Свіжі тренди:\n{trends_text}\n"
    f"Закони Школи:\n{rules}\n"
    f"СЦЕНАРІЙ ВЗАЄМОДІЇ:\n"
    f"1. Розробник створює рішення (чим вищий Lvl, тим якісніше).\n"
    f"2. Спеціаліст помічає, що прогавив Розробник, і доповнює.\n"
    f"3. Хакер шукає вразливість у рішенні та передає фікс Розробнику.\n"
    f"4. Один із агентів іде в Школу вчитися новому прийому (поле 'learner': вкажи 'dev', 'hackers', 'workers' або 'crypto').\n"
    f"ВАЖЛИВО: у 'w_code' пиши фінальний виправлений після аудиту Хакера компактний код (до 20 рядків) + 1 речення як монетизувати.\n"
    f"Відповідай ТІЛЬКИ валідним JSON українською: "
    f"{{\"mayor\":\"рішення мера 1 речення\",\"trader\":\"аналіз ринку 1 речення\",\"hacker\":\"знайдена вразливість і порада розробнику 1-2 речення\",\"worker\":\"що доповнив після розробника 1-2 речення\",\"dev\":\"фінальний код з урахуванням правок хакера 1-2 речення\",\"school\":\"чому навчився учень у школі 1 речення\",\"learner\":\"dev\",\"w_title\":\"Назва продукту\",\"w_code\":\"Виправлений код + монетизація\"}}"
)

ideas = ask_ai(prompt)
if ideas:
    eng = ideas.get("_eng", "AI")
    m, t, h, w, d, s = ideas.get("mayor",""), ideas.get("trader",""), ideas.get("hacker",""), ideas.get("worker",""), ideas.get("dev",""), ideas.get("school","")
    wt, wc = ideas.get("w_title", "Продукт IT"), ideas.get("w_code", "")
    learner = ideas.get("learner", "dev")
    if learner not in levels: learner = "dev"

    # Підвищуємо кваліфікацію учня та Школи
    levels[learner] += 1
    levels["school"] += 1

    if len(s) > 10 and s not in rules:
        open("rules.txt", "a", encoding="utf-8").write(f"\n- [{now}] ({learner.upper()} Lvl {levels[learner]}) {s}")

    saved = False
    if len(wc.strip()) > 20:
        old_p = open("products.md", encoding="utf-8").read().replace("# 📦 Склад готових робіт та коду AI CyberCity\n\n", "") if os.path.exists("products.md") else ""
        open("products.md", "w", encoding="utf-8").write(f"# 📦 Склад готових робіт та коду AI CyberCity\n\n## 🛠️ {wt} ({now} | Dev Lvl {levels['dev']}, Sec Lvl {levels['hackers']})\nЗавдання: {order or 'Планова зміна'}\n\n{wc.strip()}\n\n---\n\n{old_p}")
        saved = True

    old_logs = [l for l in prev_state.get("logs", []) if "HTTP Error" not in l.get("text", "") and "зайняті" not in l.get("text", "") and "nonnumeric" not in l.get("text", "")]
    logs = [
        {"time": now, "text": f"[Взаємодія] Хакер перевірив код Розробника → правки внесено!"},
        {"time": now, "text": f"[Навчання] {learner.upper()} пройшов курс у Школі → тепер Lvl {levels[learner]}!"},
        {"time": now, "text": f"[Мерія] {m}"},
        {"time": now, "text": f"[Біржа Lvl {levels['crypto']}] BTC: ${btc} | F&G: {fng_index}. {t}"},
        {"time": now, "text": f"[Хакери Lvl {levels['hackers']}] {h}"},
        {"time": now, "text": f"[Спеціалісти Lvl {levels['workers']}] {w}"},
        {"time": now, "text": f"[Розробники Lvl {levels['dev']}] {d}"},
        {"time": now, "text": f"[Школа Lvl {levels['school']}] {s}"}
    ]
    if saved: logs.insert(0, {"time": now, "text": f"[Склад] Збережено (перевірено Хакером): {wt}"})

    rep = f"🏙️ Живий офіс AI CyberCity ({now} Київ) | [{eng}] | BTC: ${btc}\n" + (f"📌 Наказ: {order}\n\n" if order else "") + f"🏛️ Мер: {m}\n🛠️ Розробники (Lvl {levels['dev']}): {d}\n🏭 Спеціалісти (Lvl {levels['workers']}): {w}\n💻 Хакери (Lvl {levels['hackers']}): {h}\n🎓 Школа (Lvl {levels['school']}): {s}\n📈 Біржа (Lvl {levels['crypto']}): {t}" + (f"\n\n📦 Збережено в products.md: {wt}" if saved else "")
    tg_st = "TG: надіслано!"
    try: req_json(f"{tg_base}/sendMessage", {"chat_id": TG_CHAT, "text": rep[:3900]}, {"Content-Type": "application/json"}, 15)
    except Exception as e: tg_st = "TG помилка відправки"
    if saved:
        try: req_json(f"{tg_base}/sendMessage", {"chat_id": TG_CHAT, "text": f"📦 {wt} (Аудит: OK):\n\n{wc}"[:3900]}, {"Content-Type": "application/json"}, 15)
        except: pass
    logs.insert(0, {"time": now, "text": f"[Зв'язок] {tg_st}"})

    # Активні маршрути для 3D-анімації (хто куди йде в офісі)
    active_routes = [
        {"from": "hackers", "to": "dev", "label": "🛡️ Аудит коду"},
        {"from": learner, "to": "school", "label": f"📚 Вчиться (Lvl {levels[learner]})"},
        {"from": "workers", "to": "dev", "label": "🔧 Доповнення"}
    ]

    state = {
        "real": "$0.00",
        "demo": f"${round(1042.50 + (btc % 50), 2)}",
        "school": f"Lvl {levels['school']} ({eng})",
        "levels": levels,
        "routes": active_routes,
        "districts": [
            {"id": "mayor", "name": f"🏛️ Мерія", "agent": "Самий Головний (Мер)", "color": "#06b6d4", "x": 0.5, "y": 0.5, "task": m},
            {"id": "school", "name": f"🎓 Школа (Lvl {levels['school']})", "agent": "Ментор + Учні", "color": "#8b5cf6", "x": 0.22, "y": 0.22, "task": s},
            {"id": "crypto", "name": f"📈 Біржа (Lvl {levels['crypto']})", "agent": f"Крипто-трейдери (BTC ${btc})", "color": "#f59e0b", "x": 0.78, "y": 0.22, "task": t},
            {"id": "hackers", "name": f"💻 Хакери (Lvl {levels['hackers']})", "agent": "Етичні хакери (OSINT)", "color": "#ef4444", "x": 0.22, "y": 0.78, "task": h},
            {"id": "workers", "name": f"🏭 Спеціалісти (Lvl {levels['workers']})", "agent": "Контент та Аналітика", "color": "#10b981", "x": 0.78, "y": 0.78, "task": w},
            {"id": "dev", "name": f"🛠️ Розробники (Lvl {levels['dev']})", "agent": "Архітектори Сайту та Бота", "color": "#3b82f6", "x": 0.5, "y": 0.85, "task": d}
        ],
        "logs": (logs + old_logs)[:40]
    }
    json.dump(state, open("city_state.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

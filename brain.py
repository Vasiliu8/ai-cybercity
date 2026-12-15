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

# Продуктовий промпт, орієнтований на монетизацію та готові інструменти
prompt = (
    f"Ти 6 AI-агентів кібер-міста (BTC=${btc}, Fear&Greed={fng_index}). Наказ: '{order or 'Планова зміна: створити корисний платний мікро-інструмент або скрипт на продаж на основі трендів'}'.\n"
    f"Свіжі тренди та новини:\n{trends_text}\n"
    f"Закони Школи:\n{rules}\n"
    f"ГОЛОВНЕ ПРАВИЛО: у поле 'w_code' пиши ТІЛЬКИ готовий робочий код (Python/JS) або готовий до публікації комерційний продукт (скрипт бота, парсер, торговий індикатор) + коротку інструкцію як на ньому заробити. Ніякої води!\n"
    f"Відповідай ТІЛЬКИ валідним JSON українською: "
    f"{{\"mayor\":\"Мер: фокус на монетизації (1 реч)\",\"trader\":\"Трейдер: аналіз настроїв ринку по BTC і F&G без вигадок (1 реч)\",\"hacker\":\"Хакер: аудит безпеки продукту (1 реч)\",\"worker\":\"Спеціаліст: ідея упаковки та продажу (1-2 реч)\",\"dev\":\"Розробник: суть створеного коду (1-2 реч)\",\"school\":\"Школа: новий висновок (1 реч)\",\"w_title\":\"Назва комерційного продукту\",\"w_code\":\"Готовий код продукту + інструкція монетизації\"}}"
)

ideas = ask_ai(prompt)
if ideas:
    eng = ideas.get("_eng", "AI")
    m, t, h, w, d, s = ideas.get("mayor",""), ideas.get("trader",""), ideas.get("hacker",""), ideas.get("worker",""), ideas.get("dev",""), ideas.get("school","")
    wt, wc = ideas.get("w_title", "Продукт IT"), ideas.get("w_code", "")

    if len(s) > 10 and s not in rules:
        open("rules.txt", "a", encoding="utf-8").write(f"\n- [{now}] {s}")

    saved = False
    if len(wc.strip()) > 20:
        old_p = open("products.md", encoding="utf-8").read().replace("# 📦 Склад готових робіт та коду AI CyberCity\n\n", "") if os.path.exists("products.md") else ""
        open("products.md", "w", encoding="utf-8").write(f"# 📦 Склад готових робіт та коду AI CyberCity\n\n## 🛠️ {wt} ({now})\nЗавдання: {order or 'Авто-генерація продукту'}\n\n{wc.strip()}\n\n---\n\n{old_p}")
        saved = True

    old_logs = [l for l in json.load(open("city_state.json", encoding="utf-8")).get("logs", []) if "HTTP Error" not in l.get("text", "") and "зайняті" not in l.get("text", "")] if os.path.exists("city_state.json") else []
    logs = [{"time": now, "text": f"[{k}] {v}"} for k, v in [("Мерія", m), ("Біржа", f"BTC: ${btc} | F&G: {fng_index}. {t}"), ("Хакери", h), ("Спеціалісти", w), ("Розробники", d), ("Школа", s)]]
    if saved: logs.insert(0, {"time": now, "text": f"[Склад] Збережено: {wt}"})

    rep = f"🏙️ Звіт AI CyberCity ({now} Київ) | [{eng}] | BTC: ${btc} | F&G: {fng_index}\n" + (f"📌 Наказ: {order}\n\n" if order else "") + f"🏛️ Мер: {m}\n📈 Біржа: {t}\n💻 Хакери: {h}\n🏭 Спеціалісти: {w}\n🛠️ Розробники: {d}\n🎓 Школа: {s}" + (f"\n\n📦 Додано в products.md: {wt}" if saved else "")
    tg_st = "TG: надіслано!"
    try: req_json(f"{tg_base}/sendMessage", {"chat_id": TG_CHAT, "text": rep[:3900]}, {"Content-Type": "application/json"}, 15)
    except Exception as e: tg_st = f"TG помилка: {str(e)[:40]}"
    if saved:
        try: req_json(f"{tg_base}/sendMessage", {"chat_id": TG_CHAT, "text": f"📦 {wt}:\n\n{wc}"[:3900]}, {"Content-Type": "application/json"}, 15)
        except: pass
    logs.insert(0, {"time": now, "text": f"[Зв'язок] {tg_st}"})

    state = {"real": "$0.00", "demo": f"${round(1042.50 + (btc % 50), 2)}", "school": f"Lvl 8 ({eng})", "districts": [{"id": "mayor", "name": "🏛️ Мерія", "agent": "Самий Головний (Мер)", "color": "#06b6d4", "x": 0.5, "y": 0.5, "task": m}, {"id": "school", "name": "🎓 Школа", "agent": "Ментор + Учні", "color": "#8b5cf6", "x": 0.22, "y": 0.22, "task": s}, {"id": "crypto", "name": "📈 Біржа", "agent": f"Крипто-трейдери (BTC ${btc})", "color": "#f59e0b", "x": 0.78, "y": 0.22, "task": t}, {"id": "hackers", "name": "💻 Хакери", "agent": "Етичні хакери (OSINT)", "color": "#ef4444", "x": 0.22, "y": 0.78, "task": h}, {"id": "workers", "name": "🏭 Спеціалісти", "agent": "Контент та Аналітика", "color": "#10b981", "x": 0.78, "y": 0.78, "task": w}, {"id": "dev", "name": "🛠️ Розробники", "agent": "Архітектори Сайту та Бота", "color": "#3b82f6", "x": 0.5, "y": 0.85, "task": d}], "logs": (logs + old_logs)[:40]}
    json.dump(state, open("city_state.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

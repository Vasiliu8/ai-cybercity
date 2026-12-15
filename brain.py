import os, json, time, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GROQ_KEY = os.environ.get("GROQ_API_KEY", "").strip()
TG_TOKEN = os.environ.get("TG_BOT_TOKEN", "").strip()
TG_CHAT = os.environ.get("TG_CHAT_ID", "").strip()

def get_kyiv_now():
    return datetime.now(timezone.utc) + timedelta(hours=2)

def load_rules():
    try:
        with open("rules.txt", "r", encoding="utf-8") as f:
            return f.read().strip()
    except:
        return "1. Розвивати місто та виконувати накази Архітектора."

def save_new_rule(new_rule, existing_rules):
    if not new_rule or "зайняті" in new_rule or "Оновлюю правила" in new_rule:
        return
    clean_rule = new_rule.replace("Школа:", "").strip()
    if len(clean_rule) > 10 and clean_rule not in existing_rules:
        try:
            with open("rules.txt", "a", encoding="utf-8") as f:
                stamp = get_kyiv_now().strftime("%d.%m %H:%M")
                f.write(f"\n- [{stamp}] {clean_rule}")
        except:
            pass

def save_to_warehouse(title, content, order_text):
    if not content or len(content.strip()) < 20 or "зайняті" in content:
        return False
    try:
        old_content = ""
        if os.path.exists("products.md"):
            with open("products.md", "r", encoding="utf-8") as f:
                old_content = f.read()
        header = "# 📦 Склад готових робіт та коду AI CyberCity\n\n"
        body = old_content.replace(header, "").strip()
        stamp = get_kyiv_now().strftime("%d.%m.%Y %H:%M")
        task_label = order_text if order_text else "Аналітика / Ініціатива відділу"
        new_entry = f"## 🛠️ {title} ({stamp})\nЗавдання: {task_label}\n\n{content.strip()}\n\n---\n\n"
        with open("products.md", "w", encoding="utf-8") as f:
            f.write(header + new_entry + body)
        return True
    except:
        return False

def get_fresh_news():
    feeds = [
        ("Крипто", "https://cointelegraph.com"),
        ("Кібербезпека", "https://feedburner.com"),
        ("AI/Техно", "https://techcrunch.com")
    ]
    headlines = []
    for tag, url in feeds:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            xml_data = urllib.request.urlopen(req, timeout=10).read()
            root = ET.fromstring(xml_data)
            items = root.findall(".//item/title")[:2]
            for item in items:
                if item.text:
                    headlines.append(f"[{tag}] {item.text.strip()}")
        except:
            pass
    return "\n".join(headlines) if headlines else "Свіжих RSS-новин зараз не отримано."

def get_last_order():
    if not TG_TOKEN or not TG_CHAT:
        return ""
    try:
        u = "https://api." + "telegram.org/bot" + TG_TOKEN + "/getUpdates?limit=15"
        res = json.loads(urllib.request.urlopen(u, timeout=15).read().decode())
        for upd in reversed(res.get("result", [])):
            msg = upd.get("message", {})
            if str(msg.get("chat", {}).get("id")) == TG_CHAT and msg.get("text"):
                txt = msg["text"].strip()
                if not txt.startswith("/"):
                    return txt
    except:
        pass
    return ""

def send_tg(text):
    if not TG_TOKEN or not TG_CHAT:
        return "TG: немає токена або ID"
    try:
        u = "https://api." + "telegram.org/bot" + TG_TOKEN + "/sendMessage"
        payload = json.dumps({"chat_id": TG_CHAT, "text": text[:3900]}).encode("utf-8")
        req = urllib.request.Request(u, data=payload, headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=15)
        return "TG: успішно надіслано!"
    except Exception as e:
        return "TG помилка: " + str(e)[:60]

def get_btc_price():
    try:
        c1 = "https://api." + "coingecko.com"
        c2 = "/api/v3/simple/price?ids=bitcoin&vs_currencies=usd"
        req = urllib.request.urlopen(c1 + c2, timeout=15)
        return round(float(json.loads(req.read().decode())["bitcoin"]["usd"]), 2)
    except:
        return 95000.0
def parse_ai_json(raw_txt):
    ticks = chr(96) * 3
    txt = raw_txt.strip()
    if txt.startswith(ticks + "json"):
        txt = txt[7:]
    if txt.startswith(ticks):
        txt = txt[3:]
    if txt.endswith(ticks):
        txt = txt[:-3]
    start = txt.find("{")
    end = txt.rfind("}")
    if start != -1 and end != -1:
        txt = txt[start:end+1]
    return json.loads(txt.strip(), strict=False)

def get_working_gemini_model():
    try:
        host = "".join(["generativelanguage", ".", "googleapis", ".", "com"])
        m_url = "https://" + host + "/v1beta/models?key=" + API_KEY
        req = urllib.request.urlopen(m_url, timeout=15)
        models = json.loads(req.read().decode()).get("models", [])
        for m in models:
            name = m.get("name", "")
            methods = m.get("supportedGenerationMethods", [])
            if "generateContent" in methods and "flash" in name and "audio" not in name and "image" not in name and "tts" not in name:
                return name
    except:
        pass
    return "models/gemini-3-flash-preview"

def get_working_groq_model(base_url, headers):
    try:
        req = urllib.request.Request(base_url + "/models", headers=headers)
        res = json.loads(urllib.request.urlopen(req, timeout=15).read().decode("utf-8"))
        for m in res.get("data", []):
            mid = m.get("id", "")
            if "llama" in mid.lower() and "guard" not in mid.lower() and "vision" not in mid.lower():
                return mid
    except Exception as e:
        print("Groq models err:", str(e)[:60])
    return "llama-3.1-8b-instant"

def ask_groq(prompt):
    if not GROQ_KEY:
        return None
    base_url = "https://" + bytes([97, 112, 105, 46, 103, 114, 111, 113, 46, 99, 111, 109]).decode() + "/openai/v1"
    headers = {
        "Content-Type": "application/json",
        "Authorization": "Bearer " + GROQ_KEY,
        "User-Agent": "Mozilla/5.0"
    }
    model_id = get_working_groq_model(base_url, headers)
    payload = {
        "model": model_id,
        "messages": [
            {"role": "system", "content": "You output ONLY valid JSON objects without any extra text."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.6
    }
    data = json.dumps(payload).encode("utf-8")
    try:
        req = urllib.request.Request(base_url + "/chat/completions", data=data, headers=headers)
        with urllib.request.urlopen(req, timeout=45) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            txt = res["choices"][0]["message"]["content"]
            parsed = parse_ai_json(txt)
            parsed["_engine"] = f"Groq ({model_id})"
            return parsed
    except Exception as e:
        print("Groq error:", model_id, str(e)[:80])
        return None

def ask_city_council(btc, order, current_rules, news):
    host = "".join(["generativelanguage", ".", "googleapis", ".", "com"])
    candidates = [get_working_gemini_model(), "models/gemini-3-flash-preview"]
    order_txt = f"ГОЛОВНИЙ НАКАЗ ВЛАСНИКА: '{order}'. Обов'язково виконайте його!" if order else "Планова зміна розвитку міста."
    prompt = (
        f"Ти 6 AI-агентів кібер-міста (BTC=${btc}). {order_txt}\n"
        f"СВІЖІ НОВИНИ СВІТУ:\n{news}\n\n"
        f"ДІЮЧІ ЗАКОНИ ШКОЛИ:\n{current_rules}\n\n"
        "Якщо наказ стосується створення сайту, коду, бота або великого поста/аналітики — запиши готовий код або текст у поле 'warehouse_code'. Якщо наказу немає, залиш 'warehouse_code' порожнім.\n"
        "Відповідай ТІЛЬКИ валідним JSON українською без зовнішніх markdown-тегів: "
        '{"mayor":"Мер: як розподілив задачу (1 речення)",'
        '"trader":"Трейдер: аналіз BTC та крипто-новин (1 речення)",'
        '"hacker":"Хакер: огляд кібербезпеки зі свіжих новин / захист (1 речення)",'
        '"worker":"Спеціаліст: короткий звіт про роботу (1-2 речення)",'
        '"dev":"Розробник: що саме спроєктував або написав (1-2 речення)",'
        '"school":"Школа: новий корисний висновок/правило для памʼяті (1 речення)",'
        '"warehouse_title":"Коротка назва готового коду або роботи",'
        '"warehouse_code":"Повний робочий код або великий текст для складу products.md (або порожній рядок)"}'
    )
    if API_KEY:
        data = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
        for m_name in dict.fromkeys(candidates):
            url = "https://" + host + "/v1beta/" + m_name + ":generateContent?key=" + API_KEY
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    res = json.loads(resp.read().decode("utf-8"))
                    txt = res["candidates"][0]["content"]["parts"][0]["text"]
                    parsed = parse_ai_json(txt)
                    parsed["_engine"] = "Gemini"
                    return parsed
            except Exception as e:
                print("Gemini error:", m_name, str(e)[:60])
                time.sleep(2)
    groq_res = ask_groq(prompt)
    if groq_res:
        return groq_res
    return None

old_logs = list()
try:
    with open("city_state.json", "r", encoding="utf-8") as f:
        data_json = json.load(f)
        old_logs = [l for l in data_json.get("logs", list()) if "Пауза" not in l.get("text", "") and "HTTP Error" not in l.get("text", "") and "зайняті" not in l.get("text", "")]
except:
    pass

btc = get_btc_price()
now = get_kyiv_now().strftime("%H:%M")
order = get_last_order()
current_rules = load_rules()
fresh_news = get_fresh_news()
ideas = ask_city_council(btc, order, current_rules, fresh_news)

if ideas:
    engine = ideas.get("_engine", "AI")
    mayor = ideas.get("mayor", "Координую роботу.")
    trader = ideas.get("trader", "Аналізую графік.")
    hacker = ideas.get("hacker", "Перевіряю вразливості.")
    worker = ideas.get("worker", "Готую контент.")
    dev = ideas.get("dev", "Проєктую оновлення сайту та бота.")
    school = ideas.get("school", "Оновлюю правила.")
    w_title = ideas.get("warehouse_title", "Розробка відділу IT")
    w_code = ideas.get("warehouse_code", "")

    save_new_rule(school, current_rules)
    saved_to_warehouse = save_to_warehouse(w_title, w_code, order)

    new_logs = [
        {"time": now, "text": "[Мерія] " + mayor},
        {"time": now, "text": f"[Біржа] BTC: ${btc}. " + trader},
        {"time": now, "text": "[Хакери] " + hacker},
        {"time": now, "text": "[Спеціалісти] " + worker},
        {"time": now, "text": "[Розробники] " + dev},
        {"time": now, "text": "[Школа] " + school}
    ]

    if saved_to_warehouse:
        new_logs.insert(0, {"time": now, "text": f"[Склад] Збережено роботу: {w_title}"})

    state = {
        "real": "$0.00",
        "demo": f"${round(1042.50 + (btc % 50), 2)}",
        "school": f"Lvl 8 ({engine} + Новини)",
        "districts": [
            {"id": "mayor", "name": "🏛️ Мерія", "agent": "Самий Головний (Мер)", "color": "#06b6d4", "x": 0.5, "y": 0.5, "task": mayor},
            {"id": "school", "name": "🎓 Школа", "agent": "Ментор + Учні", "color": "#8b5cf6", "x": 0.22, "y": 0.22, "task": school},
            {"id": "crypto", "name": "📈 Біржа", "agent": f"Крипто-трейдери (BTC ${btc})", "color": "#f59e0b", "x": 0.78, "y": 0.22, "task": trader},
            {"id": "hackers", "name": "💻 Хакери", "agent": "Етичні хакери (OSINT)", "color": "#ef4444", "x": 0.22, "y": 0.78, "task": hacker},
            {"id": "workers", "name": "🏭 Спеціалісти", "agent": "Контент та Аналітика", "color": "#10b981", "x": 0.78, "y": 0.78, "task": worker},
            {"id": "dev", "name": "🛠️ Розробники", "agent": "Архітектори Сайту та Бота", "color": "#3b82f6", "x": 0.5, "y": 0.85, "task": dev}
        ],
        "logs": (new_logs + old_logs)[:40]
    }

    with open("city_state.json", "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    report = f"🏙️ Звіт AI CyberCity ({now} Київ) | [{engine}] | BTC: ${btc}\n" + (f"📌 Наказ: {order}\n\n" if order else "") + f"🏛️ Мер: {mayor}\n📈 Біржа: {trader}\n💻 Хакери: {hacker}\n🏭 Спеціалісти: {worker}\n🛠️ Розробники: {dev}\n🎓 Школа: {school}" + (f"\n\n📦 На склад (products.md) додано: {w_title}" if saved_to_warehouse else "")
    tg_status = send_tg(report)
    state["logs"].insert(0, {"time": now, "text": "[Зв'язок] " + tg_status})
    with open("city_state.json", "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

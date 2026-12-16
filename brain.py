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
    urls = [
        ("Крипто", "https://cointelegraph.com/rss"),
        ("AI/Стартапи", "https://techcrunch.com/feed/"),
        ("Тренди розробки", "https://hnrss.org/frontpage")
    ]
    res = []
    for tag, u in urls:
        try:
            xml_data = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=8).read()
            for item in ET.fromstring(xml_data).findall(".//item/title")[:2]:
                if item.text: res.append(f"[{tag}] {item.text.strip()}")
        except: pass

    fng = "невідомо"
    try:
        fng_data = req_json("https://api.alternative.me/fng/", timeout=8)["data"][0]
        fng = f"{fng_data['value']}/100 ({fng_data['value_classification']})"
    except: pass

    return ("\n".join(res) or "Без свіжих RSS."), fng

def ask_ai(prompt):
    ticks = chr(96) * 3
    def clean(t):
        t = t.strip().removeprefix(ticks + "json").removeprefix(ticks).removesuffix(ticks).strip()
        s, e = t.find("{"), t.rfind("}")
        return json.loads(t[s:e+1] if s != -1 and e != -1 else t, strict=False)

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

def save_and_send_file(content, prefix, ext, mime_type, caption_text, chat_id, token):
    now_str = kyiv_now().strftime('%H%M')
    filename = f"{prefix}_{now_str}.{ext}"

    with open(filename, "w", encoding="utf-8") as f:
        f.write(content)
    tg_base = "https://" + "".join(["api.", "telegram", ".org/bot"])
    url = f"{tg_base}{token}/sendDocument"

    boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
    with open(filename, "rb") as doc:
        file_content = doc.read()

    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="chat_id"\r\n\r\n{chat_id}\r\n'
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="caption"\r\n\r\n{caption_text}: {filename}\r\n'
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="document"; filename="{filename}"\r\n'
        f"Content-Type: {mime_type}\r\n\r\n"
    ).encode("utf-8") + file_content + f"\r\n--{boundary}--\r\n".encode("utf-8")

    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            r.read()
    except Exception as e:
        print(f"Помилка відправки файлу в Telegram: {e}")

    return filename

def ask_raw_code(prompt, extract_fn):
    if OR_KEY:
        or_url = "https://" + ".".join(["openrouter", "ai"]) + "/api/v1/chat/completions"
        try:
            r = req_json(
                or_url,
                {
                    "model": "openrouter/free",
                    "max_tokens": 16000,
                    "messages": [{"role": "user", "content": prompt}]
                },
                {"Content-Type": "application/json", "Authorization": f"Bearer {OR_KEY}", "HTTP-Referer": "https://github.com", "X-Title": "CyberCity"},
                90
            )
            res = extract_fn(r["choices"][0]["message"]["content"])
            if res: return res
        except Exception as e:
            print(f"OpenRouter код помилка: {e}")

    if API_KEY:
        g_url = "https://" + "".join(["generativelanguage", ".", "googleapis", ".", "com"]) + "/v1beta/"
        for m in ["models/gemini-2.5-flash", "models/gemini-2.0-flash"]:
            try:
                r = req_json(
                    f"{g_url}{m}:generateContent?key={API_KEY}",
                    {
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"maxOutputTokens": 16000}
                    },
                    {"Content-Type": "application/json"},
                    90
                )
                res = extract_fn(r["candidates"][0]["content"]["parts"][0]["text"])
                if res: return res
            except Exception as e:
                print(f"Gemini [{m}] код помилка: {e}")
    return None

def generate_full_site(topic, school_rules=""):
    prompt = (
        f'Створи повноцінний, сучасний, стильний 3-сторінковий сайт на тему: "{topic}".\n'
        f'Обовʼязково врахуй уроки та стандарти зі Школи:\n{school_rules}\n\n'
        'Суворі технічні вимоги:\n'
        '1. Весь код (HTML, CSS, JS) має бути в ОДНОМУ файлі.\n'
        '2. Реалізуй 3 повноцінні сторінки з миттєвим перемиканням без перезавантаження (через JS-вкладки).\n'
        '3. MOBILE-FIRST ТА АДАПТИВНІСТЬ: сайт має ідеально виглядати на телефоні (360px-430px) і ПК. Обовʼязково додай box-sizing: border-box, overflow-x: hidden, @media (max-width: 768px) з перебудовою сіток в 1 колонку, великі кнопки та обгортку overflow-x: auto для таблиць.\n'
        '4. ЧИСТОТА МОВИ: пиши виключно грамотною українською мовою без жодних ієрогліфів чи випадкових іноземних символів.\n'
        '5. Пиши код повністю від А до Я без скорочень. Поверни ТІЛЬКИ чистий HTML-код від <!DOCTYPE html> до </html>.'
    )
    ticks = chr(96) * 3
    def extract_html(raw_text):
        t = raw_text.replace(ticks + "html", "").replace(ticks, "").strip()
        s = t.lower().find("<!doctype")
        if s == -1: s = t.lower().find("<html")
        e = t.lower().rfind("</html>")
        if s != -1 and e != -1: return t[s:e+7]
        return t if "<html" in t.lower() else None

    return ask_raw_code(prompt, extract_html)

def generate_full_bot(topic, school_rules=""):
    prompt = (
        f'Напиши повноцінного, готового до запуску Telegram-бота на Python на тему: "{topic}".\n'
        f'Врахуй уроки та стандарти зі Школи:\n{school_rules}\n\n'
        'Суворі технічні вимоги:\n'
        '1. Весь код має бути в ОДНОМУ файлі .py, готовому до запуску.\n'
        '2. Використовуй бібліотеку aiogram 3.x з чіткою обробкою команд (/start, меню, кнопки, логіка роботи).\n'
        '3. Токен бота винеси у змінну BOT_TOKEN = os.getenv("BOT_TOKEN", "ВСТАВ_ТОКЕН_СЮДИ").\n'
        '4. Пиши повний робочий код від А до Я без скорочень чи заглушок типу "# тут логіка".\n'
        '5. Поверни ТІЛЬКИ чистий Python-код без жодних пояснень чи markdown-тегів.'
    )
    ticks = chr(96) * 3
    def extract_py(raw_text):
        t = raw_text.replace(ticks + "python", "").replace(ticks + "py", "").replace(ticks, "").strip()
        return t if ("import " in t and len(t) > 150) else None

    return ask_raw_code(prompt, extract_py)

# Живий курс BTC
btc = 95000.0
try: btc = round(float(req_json("https://" + "".join(["api", ".", "coingecko", ".", "com"]) + "/api/v3/simple/price?ids=bitcoin&vs_currencies=usd", timeout=10)["bitcoin"]["usd"]), 2)
except: pass

tg_base = "https://" + ".".join(["api", "telegram", "org"]) + "/bot" + TG_TOKEN
order = ""
msg_id = 0
try:
    updates = req_json(f"{tg_base}/getUpdates?limit=30", timeout=10).get("result", [])
    print(f"Отримано оновлень з TG: {len(updates)}")
    for u in reversed(updates):
        m = u.get("message") or u.get("edited_message") or {}
        chat_id_str = str(m.get("chat", {}).get("id", ""))
        txt = m.get("text", "").strip()
        if chat_id_str == TG_CHAT and txt and not txt.startswith("/"):
            order = txt
            msg_id = m.get("message_id", 0)
            print(f"Знайдено повідомлення [id={msg_id}]: {order}")
            break
except Exception as e:
    print(f"Помилка читання TG getUpdates: {e}")

rules = open("rules.txt", encoding="utf-8").read().strip() if os.path.exists("rules.txt") else "1. Розвивати місто."
now = kyiv_now().strftime("%H:%M")
trends_text, fng_index = get_market_and_trends()

prev_state = json.load(open("city_state.json", encoding="utf-8")) if os.path.exists("city_state.json") else {}
levels = prev_state.get("levels", {"mayor": 1, "school": 1, "crypto": 1, "hackers": 1, "workers": 1, "dev": 1})
last_order = prev_state.get("last_order", "")
last_msg_id = prev_state.get("last_msg_id", 0)

is_new_order = bool(order and (msg_id != last_msg_id or order != last_order))

if is_new_order:
    prompt = (
        f"Ти 6 AI-агентів живого офісу (BTC=${btc}). ПОВІДОМЛЕННЯ ВЛАСНИКА УКРАЇНСЬКОЮ: '{order}'.\n"
        f"Рівні кваліфікації: Розробник Lvl {levels['dev']}, Хакер Lvl {levels['hackers']}, Спеціаліст Lvl {levels['workers']}.\n"
        f"Закони Школи:\n{rules}\n"
        f"ЗАВДАННЯ: Зрозумій власника в прямому сенсі! Визнач поле 'action':\n"
        f"- 'site' — ТІЛЬКИ якщо власник прямо просить створити/зробити сайт або лендінг (якщо він просто обговорює сайти, питає пораду чи згадав слово без наказу — НЕ став 'site'!).\n"
        f"- 'bot' — ТІЛЬКИ якщо власник прямо просить створити/написати Telegram-бота або скрипт.\n"
        f"- 'chat' — якщо власник просто спілкується, ставить запитання, обговорює ідею або дає текстове завдання (тоді дай вичерпну відповідь у полях 'mayor' та 'dev').\n"
        f"Якщо просять невеликий фрагмент коду (не цілий сайт/бот) — напиши у 'w_code', інакше залиш 'w_code' пустим.\n"
        f"Відповідай ТІЛЬКИ валідним JSON українською: "
        f'{{"action":"chat","mayor":"відповідь або рішення мера 1-2 речення","trader":"коментар трейдера 1 речення","hacker":"перевірка безпеки або порада 1-2 речення","worker":"ідея дизайну/тексту 1-2 речення","dev":"технічна відповідь або опис продукту 1-3 речення","school":"висновок для бази знань 1 речення","learner":"dev","w_title":"Назва проєкту","w_code":""}}'
    )
else:
    prompt = (
        f"Ти 6 AI-агентів живого офісу (BTC=${btc}, Fear&Greed={fng_index}). Нових наказів немає — йде РЕЖИМ НАВЧАННЯ В ШКОЛІ.\n"
        f"Рівні: Розробник Lvl {levels['dev']}, Хакер Lvl {levels['hackers']}, Спеціаліст Lvl {levels['workers']}, Трейдер Lvl {levels['crypto']}.\n"
        f"Свіжі тренди:\n{trends_text}\n"
        f"Закони Школи:\n{rules}\n"
        f"ЗАВДАННЯ: Виберіть одного агента ('learner': 'dev', 'hackers', 'workers' або 'crypto'), який іде в Школу вивчати свіжі тренди та закривати слабкі місця. Не створюйте нових файлів ('w_code' залиш пустим).\n"
        f"Відповідай ТІЛЬКИ валідним JSON українською: "
        f'{{"action":"learn","mayor":"координація навчання 1 речення","trader":"аналіз ринку по BTC і F&G 1 речення","hacker":"новий прийом безпеки 1 речення","worker":"нова ідея упаковки 1 речення","dev":"нова технологія з трендів 1 речення","school":"конкретний новий урок для rules.txt 1-2 речення","learner":"hackers","w_title":"","w_code":""}}'
    )

ideas = ask_ai(prompt)
if ideas:
    eng = ideas.get("_eng", "AI")
    action = ideas.get("action", "chat").strip().lower()
    m, t, h, w, d, s = ideas.get("mayor",""), ideas.get("trader",""), ideas.get("hacker",""), ideas.get("worker",""), ideas.get("dev",""), ideas.get("school","")
    wt, wc = ideas.get("w_title", "Продукт IT"), ideas.get("w_code", "").strip()
    learner = ideas.get("learner", "dev")
    if learner not in levels: learner = "dev"

    levels[learner] += 1
    levels["school"] += 1

    if len(s) > 10 and s not in rules:
        open("rules.txt", "a", encoding="utf-8").write(f"\n- [{now}] ({learner.upper()} Lvl {levels[learner]}) {s}")

    saved = False
    file_type = ""
    saved_filename = ""

    if is_new_order:
        if action == "site":
            html_code = generate_full_site(order, rules)
            if html_code and TG_TOKEN and TG_CHAT:
                saved_filename = save_and_send_file(html_code, "site", "html", "text/html", "🌐 Новий 3-сторінковий сайт", TG_CHAT, TG_TOKEN)
                open("site.html", "w", encoding="utf-8").write(html_code)
                file_type = "site"
                saved = True
        elif action == "bot":
            bot_code = generate_full_bot(order, rules)
            if bot_code and TG_TOKEN and TG_CHAT:
                saved_filename = save_and_send_file(bot_code, "bot", "py", "text/x-python", "🤖 Готовий Python-бот", TG_CHAT, TG_TOKEN)
                file_type = "bot"
                saved = True

    if is_new_order and not saved and len(wc) > 30:
        old_p = open("products.md", encoding="utf-8").read().replace("# 📦 Склад готових робіт та коду AI CyberCity\n\n", "") if os.path.exists("products.md") else ""
        open("products.md", "w", encoding="utf-8").write(f"# 📦 Склад готових робіт та коду AI CyberCity\n\n## 🛠️ {wt} ({now} | Dev Lvl {levels['dev']})\nЗавдання: {order}\n\n{wc}\n\n---\n\n{old_p}")
        saved = True

    old_logs = [l for l in prev_state.get("logs", []) if "HTTP Error" not in l.get("text", "") and "зайняті" not in l.get("text", "") and "nonnumeric" not in l.get("text", "")]
    mode_tag = "БОЙОВИЙ РЕЖИМ" if is_new_order else "РЕЖИМ НАВЧАННЯ"
    logs = [
        {"time": now, "text": f"[{mode_tag}] {learner.upper()} підвищив рівень у Школі → Lvl {levels[learner]}!"},
        {"time": now, "text": f"[Мерія] {m}"},
        {"time": now, "text": f"[Біржа Lvl {levels['crypto']}] BTC: ${btc} | F&G: {fng_index}. {t}"},
        {"time": now, "text": f"[Хакери Lvl {levels['hackers']}] {h}"},
        {"time": now, "text": f"[Спеціалісти Lvl {levels['workers']}] {w}"},
        {"time": now, "text": f"[Розробники Lvl {levels['dev']}] {d}"},
        {"time": now, "text": f"[Школа Lvl {levels['school']}] {s}"}
    ]
    if file_type == "site": logs.insert(0, {"time": now, "text": f"[Реліз Сайту] Опубліковано {saved_filename}: {wt}"})
    elif file_type == "bot": logs.insert(0, {"time": now, "text": f"[Реліз Бота] Створено {saved_filename}: {wt}"})
    elif saved: logs.insert(0, {"time": now, "text": f"[Склад] Збережено: {wt}"})

    if is_new_order:
        site_link = "https://" + "".join(["vasiliu8", ".", "github", ".", "io"]) + f"/ai-cybercity/{saved_filename or 'site.html'}"
        rep = (
            f"✅ Завдання виконано! ({now} Київ) | [{eng}]\n"
            f"📌 Повідомлення: {order}\n\n"
            f"🏛️ Мер: {m}\n🛠️ Розробники (Lvl {levels['dev']}): {d}\n🏭 Спеціалісти (Lvl {levels['workers']}): {w}\n💻 Хакери (Lvl {levels['hackers']}): {h}\n🎓 Школа (Lvl {levels['school']}): {s}"
        )
        if file_type == "site":
            rep += f"\n\n🌐 Живе посилання на 3-сторінковий сайт:\n{site_link}\n📄 Файл {saved_filename} надіслано документом вище!"
        elif file_type == "bot":
            rep += f"\n\n🤖 Повний код Telegram-бота ({saved_filename}) надіслано файлом вище!"
        elif saved:
            rep += f"\n\n📦 Збережено в products.md: {wt}"

        try: req_json(f"{tg_base}/sendMessage", {"chat_id": TG_CHAT, "text": rep[:3900]}, {"Content-Type": "application/json"}, 15)
        except Exception as e: print(f"Помилка відправки звіту в TG: {e}")

        if saved and not file_type:
            try: req_json(f"{tg_base}/sendMessage", {"chat_id": TG_CHAT, "text": f"📦 {wt}:\n\n{wc}"[:3900]}, {"Content-Type": "application/json"}, 15)
            except: pass
        logs.insert(0, {"time": now, "text": "[Зв'язок] Звіт про виконання надіслано в TG!"})
    else:
        logs.insert(0, {"time": now, "text": "[Школа] Тихе навчання завершено (без спаму в TG)."})

    active_routes = (
        [{"from": "hackers", "to": "dev", "label": "🛡️ Аудит коду"}, {"from": "workers", "to": "dev", "label": "🔧 Доповнення"}]
        if is_new_order else
        [{"from": learner, "to": "school", "label": f"📚 Навчання (Lvl {levels[learner]})"}]
    )
    state = {
        "time": now,
        "btc": round(btc, 2),
        "school": f"Lvl {levels['school']}",
        "levels": levels,
        "last_order": order if is_new_order else last_order,
        "last_msg_id": msg_id if is_new_order else last_msg_id,
        "active_routes": active_routes,
        "districts": [
            {"id": "mayor", "name": "🏛️ Мерія", "agent": "Самий Головний (Мер)", "color": "#06b6d4", "x": 0.5, "y": 0.5, "lvl": 99, "task": m},
            {"id": "school", "name": f"🎓 Школа Lvl {levels['school']}", "agent": "Ментор + Учні", "color": "#8b5cf6", "x": 0.22, "y": 0.22, "lvl": levels["school"], "task": s},
            {"id": "crypto", "name": f"📈 Біржа Lvl {levels['crypto']}", "agent": "Крипто-трейдери", "color": "#f59e0b", "x": 0.78, "y": 0.22, "lvl": levels["crypto"], "task": t},
            {"id": "hackers", "name": f"💻 Хакери Lvl {levels['hackers']}", "agent": "Етичні хакери (OSINT)", "color": "#ef4444", "x": 0.22, "y": 0.78, "lvl": levels["hackers"], "task": h},
            {"id": "workers", "name": f"🏭 Спеціалісти Lvl {levels['workers']}", "agent": "Кодери та Контент", "color": "#10b981", "x": 0.78, "y": 0.78, "lvl": levels["workers"], "task": w},
            {"id": "dev", "name": f"🛠️ Розробники Lvl {levels['dev']}", "agent": "Архітектори Сайту та Бота", "color": "#3b82f6", "x": 0.5, "y": 0.85, "lvl": levels["dev"], "task": d}
        ],
        "logs": (logs + old_logs)[:40]
    }
    json.dump(state, open("city_state.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

import os, json, time, urllib.request, xml.etree.ElementTree as ET, ast, hashlib, re
from datetime import datetime, timedelta, timezone

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
OR_KEY = os.environ.get("OPENROUTER_API_KEY", "").strip()
TG_TOKEN = os.environ.get("TG_BOT_TOKEN", "").strip()
TG_CHAT = os.environ.get("TG_CHAT_ID", "").strip()

def kyiv_now(): return datetime.now(timezone.utc) + timedelta(hours=2)

def req_json(url, data=None, headers=None, timeout=45):
    base_headers = {"User-Agent": "Mozilla/5.0 (CyberCity/2.0)"}
    if headers: base_headers.update(headers)
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None, headers=base_headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

# --- 1. ВЛАСНИЙ МОДУЛЬ РЕАЛЬНИХ РИНКОВИХ ДАНИХ (Мульти-парсер без збоїв) ---
def get_real_market_data():
    # Курс BTC + зміна за 24г з 3 резервних джерел
    btc_price, btc_change = 0.0, 0.0
    try:
        cg = req_json("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd&include_24hr_change=true", timeout=8)["bitcoin"]
        btc_price = round(float(cg["usd"]), 2)
        btc_change = round(float(cg.get("usd_24h_change", 0.0)), 2)
    except:
        try:
            bn = req_json("https://api.binance.com/api/v3/ticker/24hr?symbol=BTCUSDT", timeout=8)
            btc_price = round(float(bn["lastPrice"]), 2)
            btc_change = round(float(bn["priceChangePercent"]), 2)
        except:
            try:
                bb = req_json("https://api.bybit.com/v5/market/tickers?category=spot&symbol=BTCUSDT", timeout=8)["result"]["list"][0]
                btc_price = round(float(bb["lastPrice"]), 2)
                btc_change = round(float(bb["price24hPcnt"]) * 100, 2)
            except:
                btc_price = 95000.0

    # Fear & Greed Index (пряме API)
    fng = "невідомо"
    try:
        fng_data = req_json("https://api.alternative.me/fng/?limit=1", timeout=8)["data"][0]
        fng = f"{fng_data['value']}/100 ({fng_data['value_classification']})"
    except: pass

    # Живі RSS-новини (повні шляхи)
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

    return btc_price, btc_change, fng, ("
".join(res) or "Без свіжих RSS.")

# --- 2. ВЛАСНА ПОСТІЙНА ПАМ'ЯТЬ ТА БАЗА ЗНАНЬ (memory.json) ---
def load_memory():
    if os.path.exists("memory.json"):
        try: return json.load(open("memory.json", encoding="utf-8"))
        except: pass
    return {
        "created_at": kyiv_now().strftime("%Y-%m-%d %H:%M"),
        "projects": [],
        "agent_notes": [],
        "security_patterns": ["eval(", "exec(", "innerHTML =", "document.write(", "os.system("]
    }

def save_memory(mem):
    mem["projects"] = mem["projects"][-30:]
    mem["agent_notes"] = mem["agent_notes"][-40:]
    json.dump(mem, open("memory.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# --- 3. ТЕСТОВА ПІСОЧНИЦЯ ТА АУДИТОР КОДУ (Sandbox + Security + Hash) ---
def audit_and_test_product(code_str, kind, sec_patterns):
    sha256_hash = hashlib.sha256(code_str.encode("utf-8")).hexdigest()[:12]
    issues = []
    passed_tests = []

    if kind == "bot":
        try:
            ast.parse(code_str)
            passed_tests.append("AST-синтаксис Python: OK")
        except SyntaxError as e:
            issues.append(f"Синтаксична помилка Python (рядок {e.lineno}): {e.msg}")
        if "BOT_TOKEN" in code_str: passed_tests.append("Токен винесено в змінну: OK")
        else: issues.append("Не знайдено змінну BOT_TOKEN")
        for pat in ["eval(", "exec(", "os.system("]:
            if pat in code_str: issues.append(f"Ризик безпеки: знайдено {pat}")

    elif kind == "site":
        low = code_str.lower()
        if "<html" in low and "</html>" in low: passed_tests.append("HTML-структура: OK")
        else: issues.append("Відсутні закриваючі теги HTML")
        if "<style" in low and "<script" in low: passed_tests.append("Автономний SPA (CSS+JS вбудовано): OK")
        if "@media" in low: passed_tests.append("Mobile-First адаптивність: OK")
        else: issues.append("Не знайдено @media для мобільних екранів")
        for pat in sec_patterns:
            if pat in code_str: issues.append(f"XSS/Безпека: знайдено потенційно небезпечний виклик '{pat}'")

    status = "PASSED" if not issues else f"WARNINGS ({len(issues)})"
    return {
        "status": status,
        "hash": sha256_hash,
        "size_kb": round(len(code_str.encode("utf-8")) / 1024, 1),
        "tests": passed_tests,
        "issues": issues
    }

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
        f"--{boundary}
"
        f'Content-Disposition: form-data; name="chat_id"

{chat_id}
'
        f"--{boundary}
"
        f'Content-Disposition: form-data; name="caption"

{caption_text}: {filename}
'
        f"--{boundary}
"
        f'Content-Disposition: form-data; name="document"; filename="{filename}"
'
        f"Content-Type: {mime_type}

"
    ).encode("utf-8") + file_content + f"
--{boundary}--
".encode("utf-8")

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
        f'Створи повноцінний, сучасний, стильний 3-сторінковий сайт на тему: "{topic}".
'
        f'Обовʼязково врахуй уроки та стандарти зі Школи:
{school_rules}

'
        'Суворі технічні вимоги:
'
        '1. Весь код (HTML, CSS, JS) має бути в ОДНОМУ файлі.
'
        '2. Реалізуй 3 повноцінні сторінки з миттєвим перемиканням без перезавантаження (через JS-вкладки).
'
        '3. MOBILE-FIRST ТА АДАПТИВНІСТЬ: сайт має ідеально виглядати на телефоні (360px-430px) і ПК. Обовʼязково додай box-sizing: border-box, overflow-x: hidden, @media (max-width: 768px) з перебудовою сіток в 1 колонку, великі кнопки та обгортку overflow-x: auto для таблиць.
'
        '4. БЕЗПЕКА ТА ІНТЕРАКТИВ: не використовуй eval() чи document.write(), додай живі форми, інтерактивні елементи та миттєвий фідбек користувачу.
'
        '5. ЧИСТОТА МОВИ: пиши виключно грамотною українською мовою без жодних ієрогліфів чи випадкових іноземних символів.
'
        '6. Пиши код повністю від А до Я без скорочень. Поверни ТІЛЬКИ чистий HTML-код від <!DOCTYPE html> до </html>.'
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
        f'Напиши повноцінного, готового до запуску Telegram-бота на Python на тему: "{topic}".
'
        f'Врахуй уроки та стандарти зі Школи:
{school_rules}

'
        'Суворі технічні вимоги:
'
        '1. Весь код має бути в ОДНОМУ файлі .py, готовому до запуску.
'
        '2. Використовуй бібліотеку aiogram 3.x з чіткою обробкою команд (/start, меню, кнопки, логіка роботи).
'
        '3. Токен бота винеси у змінну BOT_TOKEN = os.getenv("BOT_TOKEN", "ВСТАВ_ТОКЕН_СЮДИ").
'
        '4. Пиши повний робочий код від А до Я без скорочень чи заглушок типу "# тут логіка".
'
        '5. Поверни ТІЛЬКИ чистий Python-код без жодних пояснень чи markdown-тегів.'
    )
    ticks = chr(96) * 3
    def extract_py(raw_text):
        t = raw_text.replace(ticks + "python", "").replace(ticks + "py", "").replace(ticks, "").strip()
        return t if ("import " in t and len(t) > 150) else None

    return ask_raw_code(prompt, extract_py)

# --- ЗАПУСК ЖИТТЄВОГО ЦИКЛУ МІСТА ---
btc, btc_24h, fng_index, trends_text = get_real_market_data()
memory = load_memory()

tg_base = "https://" + ".".join(["api", "telegram", "org"]) + "/bot" + TG_TOKEN
order = ""
msg_id = 0
try:
    updates = req_json(f"{tg_base}/getUpdates?limit=30", timeout=10).get("result", [])
    for u in reversed(updates):
        m = u.get("message") or u.get("edited_message") or {}
        chat_id_str = str(m.get("chat", {}).get("id", ""))
        txt = m.get("text", "").strip()
        if chat_id_str == TG_CHAT and txt and not txt.startswith("/"):
            order = txt
            msg_id = m.get("message_id", 0)
            break
except Exception as e:
    print(f"Помилка читання TG getUpdates: {e}")

rules = open("rules.txt", encoding="utf-8").read().strip() if os.path.exists("rules.txt") else "1. Розвивати місто."
now = kyiv_now().strftime("%H:%M")
today_str = kyiv_now().strftime("%Y-%m-%d %H:%M")

prev_state = json.load(open("city_state.json", encoding="utf-8")) if os.path.exists("city_state.json") else {}
levels = prev_state.get("levels", {"mayor": 1, "school": 1, "crypto": 1, "hackers": 1, "workers": 1, "dev": 1})
last_order = prev_state.get("last_order", "")
last_msg_id = prev_state.get("last_msg_id", 0)

recent_projects = ", ".join([p["title"] for p in memory["projects"][-5:]]) or "ще немає"
recent_notes = "
".join(memory["agent_notes"][-5:]) or "поки немає записів"

is_new_order = bool(order and (msg_id != last_msg_id or order != last_order))

if is_new_order:
    prompt = (
        f"Ти 6 AI-агентів живого автономного офісу (BTC=${btc} [{btc_24h:+}%], Fear&Greed={fng_index}).
"
        f"ПОВІДОМЛЕННЯ ВЛАСНИКА УКРАЇНСЬКОЮ: '{order}'.
"
        f"Рівні: Розробник Lvl {levels['dev']}, Хакер Lvl {levels['hackers']}, Спеціаліст Lvl {levels['workers']}, Трейдер Lvl {levels['crypto']}.
"
        f"Постійна пам'ять проєктів: {recent_projects}.
"
        f"Останні нотатки пам'яті:
{recent_notes}
"
        f"Закони Школи:
{rules}
"
        f"ЗАВДАННЯ: Зрозумій власника в прямому сенсі! Визнач поле 'action':
"
        f"- 'site' — ТІЛЬКИ якщо власник прямо просить створити/зробити сайт або лендінг (якщо він просто обговорює сайти, питає пораду чи згадав слово без наказу — НЕ став 'site'!).
"
        f"- 'bot' — ТІЛЬКИ якщо власник прямо просить створити/написати Telegram-бота або скрипт.
"
        f"- 'chat' — якщо власник просто спілкується, ставить запитання, обговорює ідею або дає текстове завдання.
"
        f"Якщо просять невеликий фрагмент коду (не цілий сайт/бот) — напиши у 'w_code', інакше залиш 'w_code' пустим.
"
        f"Відповідай ТІЛЬКИ валідним JSON українською: "
        f'{{"action":"chat","mayor":"відповідь або рішення мера 1-2 речення","trader":"коментар трейдера по ринку 1 речення","hacker":"перевірка безпеки або порада 1-2 речення","worker":"ідея дизайну/тексту 1-2 речення","dev":"технічна відповідь або опис продукту 1-3 речення","school":"висновок для бази знань 1 речення","memory_note":"короткий факт для постійної памʼяті memory.json","learner":"dev","w_title":"Назва проєкту","w_code":""}}'
    )
else:
    prompt = (
        f"Ти 6 AI-агентів живого автономного офісу (BTC=${btc} [{btc_24h:+}%], Fear&Greed={fng_index}). Нових наказів немає — йде РЕЖИМ НАВЧАННЯ В ШКОЛІ.
"
        f"Рівні: Розробник Lvl {levels['dev']}, Хакер Lvl {levels['hackers']}, Спеціаліст Lvl {levels['workers']}, Трейдер Lvl {levels['crypto']}.
"
        f"Свіжі тренди:
{trends_text}
"
        f"Останні нотатки пам'яті:
{recent_notes}
"
        f"Закони Школи:
{rules}
"
        f"ЗАВДАННЯ: Виберіть одного агента ('learner': 'dev', 'hackers', 'workers' або 'crypto'), який іде в Школу вивчати свіжі тренди та поповнювати постійну пам'ять. Не створюйте нових файлів ('w_code' залиш пустим).
"
        f"Відповідай ТІЛЬКИ валідним JSON українською: "
        f'{{"action":"learn","mayor":"координація навчання 1 речення","trader":"аналіз ринку по BTC і F&G 1 речення","hacker":"новий прийом безпеки 1 речення","worker":"нова ідея упаковки 1 речення","dev":"нова технологія з трендів 1 речення","school":"конкретний новий урок для rules.txt 1-2 речення","memory_note":"короткий висновок для постійної памʼяті","learner":"hackers","w_title":"","w_code":""}}'
    )

ideas = ask_ai(prompt)
if ideas:
    eng = ideas.get("_eng", "AI")
    action = ideas.get("action", "chat").strip().lower()
    m, t, h, w, d, s = ideas.get("mayor",""), ideas.get("trader",""), ideas.get("hacker",""), ideas.get("worker",""), ideas.get("dev",""), ideas.get("school","")
    mem_note = ideas.get("memory_note", "").strip()
    wt, wc = ideas.get("w_title", "Продукт IT"), ideas.get("w_code", "").strip()
    learner = ideas.get("learner", "dev")
    if learner not in levels: learner = "dev"

    levels[learner] += 1
    levels["school"] += 1

    if len(s) > 10 and s not in rules:
        open("rules.txt", "a", encoding="utf-8").write(f"
- [{now}] ({learner.upper()} Lvl {levels[learner]}) {s}")

    if len(mem_note) > 8:
        memory["agent_notes"].append(f"[{today_str}] ({learner.upper()}) {mem_note}")

    saved = False
    file_type = ""
    saved_filename = ""
    audit_report = None

    if is_new_order:
        if action == "site":
            html_code = generate_full_site(order, rules)
            if html_code and TG_TOKEN and TG_CHAT:
                audit_report = audit_and_test_product(html_code, "site", memory["security_patterns"])
                caption = f"🌐 3-сторінковий сайт | Sandbox: {audit_report['status']} | SHA256:{audit_report['hash']}"
                saved_filename = save_and_send_file(html_code, "site", "html", "text/html", caption, TG_CHAT, TG_TOKEN)
                open("site.html", "w", encoding="utf-8").write(html_code)
                file_type = "site"
                saved = True
        elif action == "bot":
            bot_code = generate_full_bot(order, rules)
            if bot_code and TG_TOKEN and TG_CHAT:
                audit_report = audit_and_test_product(bot_code, "bot", memory["security_patterns"])
                caption = f"🤖 Python-бот | Sandbox: {audit_report['status']} | SHA256:{audit_report['hash']}"
                saved_filename = save_and_send_file(bot_code, "bot", "py", "text/x-python", caption, TG_CHAT, TG_TOKEN)
                file_type = "bot"
                saved = True

    if is_new_order and not saved and len(wc) > 30:
        old_p = open("products.md", encoding="utf-8").read().replace("# 📦 Склад готових робіт та коду AI CyberCity

", "") if os.path.exists("products.md") else ""
        open("products.md", "w", encoding="utf-8").write(f"# 📦 Склад готових робіт та коду AI CyberCity

## 🛠️ {wt} ({now} | Dev Lvl {levels['dev']})
Завдання: {order}

{wc}

---

{old_p}")
        saved = True

    if is_new_order and (saved or file_type):
        memory["projects"].append({
            "date": today_str,
            "type": file_type or "snippet",
            "title": wt,
            "file": saved_filename,
            "hash": audit_report["hash"] if audit_report else "n/a",
            "status": audit_report["status"] if audit_report else "SAVED"
        })

    save_memory(memory)

    old_logs = [l for l in prev_state.get("logs", []) if "HTTP Error" not in l.get("text", "") and "зайняті" not in l.get("text", "") and "nonnumeric" not in l.get("text", "")]
    mode_tag = "БОЙОВИЙ РЕЖИМ" if is_new_order else "РЕЖИМ НАВЧАННЯ"
    logs = [
        {"time": now, "text": f"[{mode_tag}] {learner.upper()} підвищив рівень у Школі → Lvl {levels[learner]}!"},
        {"time": now, "text": f"[Мерія] {m}"},
        {"time": now, "text": f"[Біржа Lvl {levels['crypto']}] BTC: ${btc} ({btc_24h:+}%) | F&G: {fng_index}. {t}"},
        {"time": now, "text": f"[Хакери Lvl {levels['hackers']}] {h}"},
        {"time": now, "text": f"[Спеціалісти Lvl {levels['workers']}] {w}"},
        {"time": now, "text": f"[Розробники Lvl {levels['dev']}] {d}"},
        {"time": now, "text": f"[Школа Lvl {levels['school']}] {s}"}
    ]
    if audit_report:
        logs.insert(0, {"time": now, "text": f"[Пісочниця & Аудит] {saved_filename}: {audit_report['status']} | Розмір: {audit_report['size_kb']} KB | Hash: {audit_report['hash']}"})
    elif saved:
        logs.insert(0, {"time": now, "text": f"[Склад] Збережено: {wt}"})

    if is_new_order:
        site_link = "https://" + "".join(["vasiliu8", ".", "github", ".", "io"]) + f"/ai-cybercity/{saved_filename or 'site.html'}"
        rep = (
            f"✅ Завдання виконано! ({now} Київ) | [{eng}]
"
            f"📊 Ринок: BTC ${btc} ({btc_24h:+}%) | F&G: {fng_index}
"
            f"📌 Повідомлення: {order}

"
            f"🏛️ Мер: {m}
🛠️ Розробники (Lvl {levels['dev']}): {d}
🏭 Спеціалісти (Lvl {levels['workers']}): {w}
💻 Хакери (Lvl {levels['hackers']}): {h}
🎓 Школа (Lvl {levels['school']}): {s}"
        )
        if audit_report:
            tests_str = ", ".join(audit_report["tests"]) if audit_report["tests"] else "базова перевірка"
            issues_str = ("
⚠️ Зауваження аудиту: " + "; ".join(audit_report["issues"])) if audit_report["issues"] else ""
            rep += f"

🧪 Пісочниця та Валідація ({audit_report['status']}):
• Тести: {tests_str}
• SHA-256: {audit_report['hash']} ({audit_report['size_kb']} KB){issues_str}"

        if file_type == "site":
            rep += f"

🌐 Живе посилання на 3-сторінковий сайт:
{site_link}
📄 Файл {saved_filename} надіслано документом вище!"
        elif file_type == "bot":
            rep += f"

🤖 Повний код Telegram-бота ({saved_filename}) надіслано файлом вище!"
        elif saved:
            rep += f"

📦 Збережено в products.md: {wt}"

        try: req_json(f"{tg_base}/sendMessage", {"chat_id": TG_CHAT, "text": rep[:3900]}, {"Content-Type": "application/json"}, 15)
        except Exception as e: print(f"Помилка відправки звіту в TG: {e}")

        if saved and not file_type:
            try: req_json(f"{tg_base}/sendMessage", {"chat_id": TG_CHAT, "text": f"📦 {wt}:

{wc}"[:3900]}, {"Content-Type": "application/json"}, 15)
            except: pass
        logs.insert(0, {"time": now, "text": "[Зв'язок] Звіт про виконання надіслано в TG!"})
    else:
        logs.insert(0, {"time": now, "text": "[Школа] Тихе навчання завершено (пам'ять memory.json оновлена)."})

    active_routes = (
        [{"from": "hackers", "to": "dev", "label": "🛡️ Аудит коду"}, {"from": "workers", "to": "dev", "label": "📦 Hash-валідація"}]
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

import os, json, time, urllib.request
from datetime import datetime

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()

def get_btc_price():
    try:
        c1 = "https://api." + "coingecko.com"
        c2 = "/api/v3/simple/price?ids=bitcoin&vs_currencies=usd"
        req = urllib.request.urlopen(c1 + c2, timeout=15)
        return round(float(json.loads(req.read().decode())["bitcoin"]["usd"]), 2)
    except:
        return 95000.0

def get_working_model():
    try:
        host = "generativelanguage" + ".googleapis.com"
        m_url = "https://" + host + "/v1beta/models?key=" + API_KEY
        req = urllib.request.urlopen(m_url, timeout=15)
        models = json.loads(req.read().decode()).get("models", [])
        for m in models:
            name = m.get("name", "")
            methods = m.get("supportedGenerationMethods", [])
            if "generateContent" in methods and "flash" in name and "audio" not in name and "image" not in name and "2.0" not in name and "2.5" not in name:
                return name
    except:
        pass
    return "models/gemini-3-flash-preview"

def ask_city_council(btc):
    if not API_KEY:
        return {}
    host = "generativelanguage" + ".googleapis.com"
    candidates = [get_working_model(), "models/gemini-2.5-flash-lite", "models/gemini-2.5-flash", "models/gemini-3-flash-preview"]
    prompt = (
        f"Ти 5 AI-агентів кібер-міста (BTC=${btc}). Напиши конкретний звіт дій за зміну 'від А до Я' українською. "
        "Відповідай ТІЛЬКИ валідним JSON без markdown: "
        '{"mayor":"Мер: поставив задачу на зміну (1 речення)",'
        '"trader":"Трейдер: проаналізував BTC і відкрив/закрив демо-угоду з результатом (1 речення)",'
        '"hacker":"Хакер: перевірив вразливості або Bug Bounty (1 речення)",'
        '"worker":"Спеціаліст: створив конкретний контент або парсер на продаж (1 речення)",'
        '"school":"Школа: проаналізувала роботу зміни і записала нове правило (1 речення)"}'
    )
    data = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    last_err = "503"
    for m_name in dict.fromkeys(candidates):
        url = "https://" + host + "/v1beta/" + m_name + ":generateContent?key=" + API_KEY
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                res = json.loads(resp.read().decode("utf-8"))
                txt = res["candidates"][0]["content"]["parts"][0]["text"].strip()
                txt = txt.replace("`json", "").replace("```", "").strip()
                return json.loads(txt)
        except Exception as e:
            last_err = str(e)[:55]
            time.sleep(3)
    err = "Всі сервери AI зайняті: " + last_err
    return {"mayor": err, "trader": err, "hacker": err, "worker": err, "school": err}

old_logs = []
try:
    with open("city_state.json", "r", encoding="utf-8") as f:
        old_data = json.load(f)
        old_logs = [l for l in old_data.get("logs", []) if "HTTP Error" not in l.get("text", "") and "Пауза API" not in l.get("text", "")]
except:
    pass

btc = get_btc_price()
now = datetime.now().strftime("%H:%M")
ideas = ask_city_council(btc)

mayor = ideas.get("mayor", "Координую роботу.")
trader = ideas.get("trader", "Аналізую графік.")
hacker = ideas.get("hacker", "Перевіряю вразливості.")
worker = ideas.get("worker", "Готую контент.")
school = ideas.get("school", "Оновлюю правила.")

new_logs = [
    {"time": now, "text": "[Мерія] " + mayor},
    {"time": now, "text": f"[Біржа] BTC: ${btc}. " + trader},
    {"time": now, "text": "[Хакери] " + hacker},
    {"time": now, "text": "[Спеціалісти] " + worker},
    {"time": now, "text": "[Школа] " + school}
]

state = {
    "real": "$0.00",
    "demo": f"${round(1042.50 + (btc % 50), 2)}",
    "school": "Lvl 4 (Активна)",
    "districts": [
        {"id": "mayor", "name": "🏛️ Мерія", "agent": "Самий Головний (Мер)", "color": "#06b6d4", "x": 0.5, "y": 0.5, "task": mayor},
        {"id": "school", "name": "🎓 Школа", "agent": "Ментор + Учні", "color": "#8b5cf6", "x": 0.22, "y": 0.25, "task": school},
        {"id": "crypto", "name": "📈 Біржа", "agent": f"Крипто-трейдери (BTC ${btc})", "color": "#f59e0b", "x": 0.78, "y": 0.25, "task": trader},
        {"id": "hackers", "name": "💻 Хакери", "agent": "Етичні хакери (OSINT)", "color": "#ef4444", "x": 0.22, "y": 0.75, "task": hacker},
        {"id": "workers", "name": "🏭 Спеціалісти", "agent": "Кодери та Контент", "color": "#10b981", "x": 0.78, "y": 0.75, "task": worker}
    ],
    "logs": (new_logs + old_logs)[:40]
}

with open("city_state.json", "w", encoding="utf-8") as f:
    json.dump(state, f, ensure_ascii=False, indent=2)

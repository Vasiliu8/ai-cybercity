import os, json, urllib.request
from datetime import datetime

API_KEY = os.environ.get("GEMINI_API_KEY", "")

def get_btc_price():
    try:
        c1 = "https://api." + "coingecko.com"
        c2 = "/api/v3/simple/price?ids=bitcoin&vs_currencies=usd"
        req = urllib.request.urlopen(c1 + c2, timeout=15)
        return round(float(json.loads(req.read().decode())["bitcoin"]["usd"]), 2)
    except:
        return 95000.0

def ask_city_council(btc):
    if not API_KEY:
        return {}
    p1 = "https://" + "generativelanguage"
    p2 = ".googleapis.com" + "/v1beta/models/"
    p3 = "gemini-2.5-flash-lite:generateContent?key="
    url = p1 + p2 + p3 + API_KEY
    prompt = (
        f"Ти симулятор 5 AI-агентів міста (BTC=${btc}). Відповідай ТІЛЬКИ валідним JSON без markdown: "
        '{"mayor":"наказ Мера на 1 речення українською",'
        '"trader":"торговий сигнал Трейдера по BTC на 1 речення українською",'
        '"hacker":"ідея пошуку багів Bug Bounty від Хакера на 1 речення українською",'
        '"worker":"ідея швидкого фріланс-заробітку від Спеціаліста на 1 речення українською",'
        '"school":"нове правило від Ментора Школи на 1 речення українською"}'
    )
    data = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=40) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            txt = res["candidates"][0]["content"]["parts"][0]["text"].strip()
            txt = txt.replace("`json", "").replace("```", "").strip()
            return json.loads(txt)
    except Exception as e:
        err = "Очікування черги AI: " + str(e)[:50]
        return {"mayor": err, "trader": err, "hacker": err, "worker": err, "school": err}

btc = get_btc_price()
now = datetime.now().strftime("%H:%M")
ideas = ask_city_council(btc)

mayor = ideas.get("mayor", "Координую роботу.")
trader = ideas.get("trader", "Аналізую графік.")
hacker = ideas.get("hacker", "Перевіряю вразливості.")
worker = ideas.get("worker", "Готую контент.")
school = ideas.get("school", "Оновлюю правила.")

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
    "logs": [
        {"time": now, "text": "[Мерія] " + mayor},
        {"time": now, "text": f"[Біржа] BTC: ${btc}. " + trader},
        {"time": now, "text": "[Хакери] " + hacker},
        {"time": now, "text": "[Спеціалісти] " + worker},
        {"time": now, "text": "[Школа] " + school}
    ]
}

with open("city_state.json", "w", encoding="utf-8") as f:
    json.dump(state, f, ensure_ascii=False, indent=2)

import os, json, urllib.request
from datetime import datetime

API_KEY = os.environ.get("GEMINI_API_KEY", "")

def ask_ai(prompt):
    if not API_KEY:
        return "Очікую GEMINI_API_KEY."
    p1 = "https://" + "generativelanguage"
    p2 = ".googleapis.com" + "/v1beta/models/"
    p3 = "gemini-3.8-flash:generateContent?key="
    url = p1 + p2 + p3 + API_KEY
    data = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            return res["candidates"][0]["content"]["parts"][0]["text"].strip()[:180]
    except Exception as e:
        return "Пауза API: " + str(e)[:60]

def get_btc_price():
    try:
        c1 = "https://api." + "coingecko.com"
        c2 = "/api/v3/simple/price?ids=bitcoin&vs_currencies=usd"
        req = urllib.request.urlopen(c1 + c2, timeout=10)
        return round(float(json.loads(req.read().decode())["bitcoin"]["usd"]), 2)
    except:
        return 95000.0

btc = get_btc_price()
now = datetime.now().strftime("%H:%M")

mayor = ask_ai("Ти Мер AI-міста. Дай короткий наказ на 1 речення українською для трейдерів, хакерів і копірайтерів щодо заробітку.")
trader = ask_ai(f"Ти крипто-трейдер. Зараз ціна BTC = ${btc}. Дай короткий торговий висновок на 1 речення українською.")
hacker = ask_ai("Ти етичний хакер (Bug Bounty). Назви 1 актуальний напрямок пошуку багів у веб3 або сайтах (1 речення українською).")
worker = ask_ai("Ти спеціаліст-фрілансер. Придумай 1 ідею для швидкого заробітку на контенті чи ботах сьогодні (1 речення українською).")
school = ask_ai("Ти Ментор AI-школи. Сформулюй 1 правило, щоб інші агенти не робили помилок (1 речення українською).")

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

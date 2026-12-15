import os, json, urllib.request
from datetime import datetime

API_KEY = os.environ.get("GEMINI_API_KEY", "")

def ask_ai(prompt):
    if not API_KEY:
        return "Очікую підключення GEMINI_API_KEY."
    url = f"https://googleapis.com{API_KEY}"
    data = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            return res["candidates"][0]["content"]["parts"][0]["text"].strip()[:180]
    except Exception as e:
        return f"Пауза API: {str(e)[:60]}"

def get_btc_price():
    try:
        req = urllib.request.urlopen("https://binance.com", timeout=10)
        return round(float(json.loads(req.read().decode())["price"]), 2)
    except:
        return 95000.0
      btc = get_btc_price()
now = datetime.now().strftime("%H:%M")

mayor_thought = ask_ai("Ти Мер AI-міста. Дай короткий наказ на 1 речення українською для трейдерів, хакерів і копірайтерів щодо заробітку.")
trader_thought = ask_ai(f"Ти крипто-трейдер. Зараз ціна BTC = ${btc}. Дай короткий торговий висновок на 1 речення українською.")
hacker_thought = ask_ai("Ти етичний хакер (Bug Bounty). Назви 1 актуальний напрямок пошуку багів у веб3 або сайтах (1 речення українською).")
worker_thought = ask_ai("Ти спеціаліст-фрілансер. Придумай 1 ідею для швидкого заробітку на контенті чи ботах сьогодні (1 речення українською).")
school_thought = ask_ai("Ти Ментор AI-школи. Сформулюй 1 правило, щоб інші агенти не робили помилок (1 речення українською).")

state = {
    "real": "$0.00",
    "demo": f"${round(1042.50 + (btc % 50), 2)}",
    "school": "Lvl 4 (Активна)",
    "districts": [
        {"id": "mayor", "name": "🏛️ Мерія", "agent": "Самий Головний (Мер)", "color": "#06b6d4", "x": 0.5, "y": 0.5, "task": mayor_thought},
        {"id": "school", "name": "🎓 Школа", "agent": "Ментор + Учні", "color": "#8b5cf6", "x": 0.22, "y": 0.25, "task": school_thought},
        {"id": "crypto", "name": "📈 Біржа", "agent": f"Крипто-трейдери (BTC ${btc})", "color": "#f59e0b", "x": 0.78, "y": 0.25, "task": trader_thought},
        {"id": "hackers", "name": "💻 Хакери", "agent": "Етичні хакери (OSINT)", "color": "#ef4444", "x": 0.22, "y": 0.75, "task": hacker_thought},
        {"id": "workers", "name": "🏭 Спеціалісти", "agent": "Кодери та Контент", "color": "#10b981", "x": 0.78, "y": 0.75, "task": worker_thought}
    ],
    "logs": [
        {"time": now, "text": f"[Мерія] {mayor_thought}"},
        {"time": now, "text": f"[Біржа] BTC: ${btc}. {trader_thought}"},
        {"time": now, "text": f"[Хакери] {hacker_thought}"},
        {"time": now, "text": f"[Спеціалісти] {worker_thought}"},
        {"time": now, "text": f"[Школа] {school_thought}"}
    ]
}

with open("city_state.json", "w", encoding="utf-8") as f:
    json.dump(state, f, ensure_ascii=False, indent=2)

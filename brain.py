state = {
    "real": "$0.00",
    "demo": f"${round(1042.50 + (btc % 50), 2)}",
    "school": "Lvl 6 (Склад коду активний)",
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

report = f"🏙️ Звіт AI CyberCity ({now}) | BTC: ${btc}\n"
if order:
    report += f"📌 Наказ: {order}\n\n"
report += f"🏛️ Мер: {mayor}\n📈 Біржа: {trader}\n💻 Хакери: {hacker}\n🏭 Спеціалісти: {worker}\n🛠️ Розробники: {dev}\n🎓 Школа: {school}"
if saved_to_warehouse:
    report += f"\n\n📦 На склад (products.md) додано: {w_title}"

tg_status = send_tg(report)
state["logs"].insert(0, {"time": now, "text": "[Зв'язок] " + tg_status})
with open("city_state.json", "w", encoding="utf-8") as f:
    json.dump(state, f, ensure_ascii=False, indent=2)

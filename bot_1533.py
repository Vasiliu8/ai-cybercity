import os
import asyncio
import requests
import logging
from aiogram import Bot, Dispatcher, types, Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import ReplyKeyboardBuilder

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.getenv("BOT_TOKEN", "ВСТАВ_ТОКЕН_СЮДИ")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
router = Router()
dp.include_router(router)

portfolio = {}  # {user_id: {asset_name: amount}}

class AddAsset(StatesGroup):
    asset = State()
    amount = State()

def get_main_keyboard():
    builder = ReplyKeyboardBuilder()
    builder.button(text="Поточний курс BTC")
    builder.button(text="Мій портфель")
    builder.button(text="Сигнал дня")
    builder.adjust(2, 1)
    return builder.as_keyboard()

async def fetch_btc_price():
    try:
        resp = await asyncio.to_thread(
            requests.get,
            "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usdt",
            timeout=10
        )
        resp.raise_for_status()
        return resp.json().get("bitcoin", {}).get("usdt")
    except Exception:
        return None

async def fetch_fear_greed():
    try:
        resp = await asyncio.to_thread(
            requests.get,
            "https://api.alternative.me.io/fng/?limit=1",
            timeout=10
        )
        resp.raise_for_status()
        data = resp.json().get("data", [])
        if data:
            item = data[0]
            return int(item["value"]), item["class"]
    except Exception:
        pass
    return None, None

@router.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer(
        f"Привіт, {message.from_user.full_name}! 👾\n"
        "Цей бот моніторить курс BTC та твій крипто-портфель.\n"
        "Обери дію нижче:",
        reply_markup=get_main_keyboard()
    )

@router.message(F.text == "Поточний курс BTC")
async def btn_current_btc(message: types.Message):
    price = await fetch_btc_price()
    if price:
        await message.answer(f"Поточний курс BTC: ${price:,.2f} USDT")
    else:
        await message.answer("Не вдалося завантажити курс BTC. Спробуйте пізніше.")

@router.message(F.text == "Мій портфель")
async def btn_my_portfolio(message: types.Message):
    uid = message.from_user.id
    assets = portfolio.get(uid, {})
    if not assets:
        await message.answer("Твій портфель порожній. Напиши 'Додати BTC 1.5', щоб додати актив.", reply_markup=get_main_keyboard())
        return
    lines = ["Твій портфель:"]
    total_usdt = 0.0
    for name, amount in assets.items():
        if name.upper() == "BTC":
            price = await fetch_btc_price()
            if price:
                val = amount * price
                total_usdt += val
                lines.append(f"• {name}: {amount} BTC ≈ {val:.2f} USDT")
            else:
                lines.append(f"• {name}: {amount} BTC ( курс невідомий )")
        else:
            lines.append(f"• {name}: {amount}")
    lines.append(f"Загальна вартість: {total_usdt:.2f} USDT")
    await message.answer("\n".join(lines), reply_markup=get_main_keyboard())

@router.message(F.text == "Сигнал дня")
async def btn_signal_day(message: types.Message):
    value, cls = await fetch_fear_greed()
    if value is not None and cls:
        await message.answer(
            f"Fear & Greed Index: {value} ({cls})\n"
            "Статус: Активний аналіз. Діалог з позиціями обережно.",
            reply_markup=get_main_keyboard()
        )
    else:
        await message.answer(
            "Fear & Greed Index: Невідома.\n"
            "Статус: Очікування. Сигналів до дії не генерується — дані недостатні.",
            reply_markup=get_main_keyboard()
        )

@router.message()
async def handle_text(message: types.Message):
    text = message.text.strip()
    if text.startswith("Додати "):
        parts = text[7:].strip().split(maxsplit=1)
        if len(parts) < 2:
            await message.answer("Формат: 'Додати BTC 1.5'", reply_markup=get_main_keyboard())
            return
        name = parts[0].upper()
        try:
            amt = float(parts[1])
        except ValueError:
            await message.answer("Кількість має бути числом.", reply_markup=get_main_keyboard())
            return
        uid = message.from_user.id
        portfolio.setdefault(uid, {})
        portfolio[uid][name] = portfolio[uid].get(name, 0) + amt
        await message.answer(f"Додано: {name} {amt}. Портфелio оновлено.", reply_markup=get_main_keyboard())
    else:
        await message.answer("Використовуйте меню нижче або напишіть 'Додати BTC 1.5'.", reply_markup=get_main_keyboard())

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
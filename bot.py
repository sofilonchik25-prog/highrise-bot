import asyncio
import json
import os
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message

TOKEN = os.getenv("BOT_TOKEN")  # токен берётся из переменной окружения
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))  # твой Telegram ID

bot = Bot(token=TOKEN)
dp = Dispatcher()

DB_FILE = "database.json"

# ───────────────────────────────────────────────
# БАЗА ДАННЫХ (JSON)
# ───────────────────────────────────────────────

def load_db():
    if not os.path.exists(DB_FILE):
        return {"marriages": {}, "pending": []}
    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_db(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# ───────────────────────────────────────────────
# /start
# ───────────────────────────────────────────────

@dp.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "💍 *Добро пожаловать в Highrise Брак-Систему!*\n\n"
        "Доступные команды:\n\n"
        "💍 `/marry имя1 + имя2` — подать заявку на брак *(100 gold)*\n"
        "👶 `/child имя1 + имя2 + количество` — добавить детей *(+50 gold за ребёнка)*\n"
        "💔 `/divorce имя1 + имя2` — развод *(150 gold)*\n"
        "📋 `/pending` — очередь заявок\n"
        "💍 `/marriage имя` — проверить статус брака\n\n"
        "💰 *Оплата* — через Tips в Highrise с комментарием:\n"
        "`брак имя1 + имя2`",
        parse_mode="Markdown"
    )

# ───────────────────────────────────────────────
# /marry — подать заявку на брак
# ───────────────────────────────────────────────

@dp.message(Command("marry"))
async def cmd_marry(message: Message):
    args = message.text.removeprefix("/marry").strip()

    if "+" not in args:
        await message.answer("❌ Неверный формат!\nИспользуй: `/marry имя1 + имя2`", parse_mode="Markdown")
        return

    parts = [p.strip() for p in args.split("+")]
    if len(parts) != 2 or not all(parts):
        await message.answer("❌ Неверный формат!\nИспользуй: `/marry имя1 + имя2`", parse_mode="Markdown")
        return

    name1, name2 = parts[0], parts[1]
    db = load_db()

    # Проверяем — нет ли уже такой заявки
    for p in db["pending"]:
        if p["type"] == "marry" and {p["name1"], p["name2"]} == {name1, name2}:
            await message.answer("⚠️ Заявка на этот брак уже существует в очереди!")
            return

    # Проверяем — нет ли уже брака
    key = f"{name1}|{name2}" if f"{name1}|{name2}" in db["marriages"] else f"{name2}|{name1}"
    if key in db["marriages"]:
        await message.answer(f"💍 *{name1}* и *{name2}* уже в браке!", parse_mode="Markdown")
        return

    db["pending"].append({
        "type": "marry",
        "name1": name1,
        "name2": name2,
        "user_id": message.from_user.id,
        "username": message.from_user.username or message.from_user.full_name,
        "cost": 100
    })
    save_db(db)

    await message.answer(
        f"📝 *Заявка на брак создана!*\n\n"
        f"👤 *{name1}* + *{name2}*\n"
        f"💰 Стоимость: *100 gold*\n\n"
        f"Отправь оплату через Tips в Highrise с комментарием:\n"
        f"`брак {name1} + {name2}`\n\n"
        f"После оплаты администратор подтвердит заявку ✅",
        parse_mode="Markdown"
    )

# ───────────────────────────────────────────────
# /child — добавить детей
# ───────────────────────────────────────────────

@dp.message(Command("child"))
async def cmd_child(message: Message):
    args = message.text.removeprefix("/child").strip()
    parts = [p.strip() for p in args.split("+")]

    if len(parts) != 3:
        await message.answer("❌ Неверный формат!\nИспользуй: `/child имя1 + имя2 + количество`", parse_mode="Markdown")
        return

    name1, name2 = parts[0], parts[1]
    try:
        count = int(parts[2])
        if count < 1:
            raise ValueError
    except ValueError:
        await message.answer("❌ Количество детей должно быть числом от 1 и выше!")
        return

    db = load_db()
    key = f"{name1}|{name2}" if f"{name1}|{name2}" in db["marriages"] else f"{name2}|{name1}"

    if key not in db["marriages"]:
        await message.answer(f"❌ Брак *{name1}* и *{name2}* не найден!\nСначала нужно оформить брак.", parse_mode="Markdown")
        return

    cost = count * 50
    db["pending"].append({
        "type": "child",
        "name1": name1,
        "name2": name2,
        "count": count,
        "user_id": message.from_user.id,
        "username": message.from_user.username or message.from_user.full_name,
        "cost": cost
    })
    save_db(db)

    await message.answer(
        f"👶 *Заявка на детей создана!*\n\n"
        f"👨‍👩‍👧 *{name1}* + *{name2}*\n"
        f"Количество детей: *{count}*\n"
        f"💰 Стоимость: *{cost} gold* ({count} × 50)\n\n"
        f"Оплати через Tips с комментарием:\n"
        f"`дети {name1} + {name2}`\n\n"
        f"После оплаты администратор подтвердит ✅",
        parse_mode="Markdown"
    )

# ───────────────────────────────────────────────
# /divorce — развод
# ───────────────────────────────────────────────

@dp.message(Command("divorce"))
async def cmd_divorce(message: Message):
    args = message.text.removeprefix("/divorce").strip()

    if "+" not in args:
        await message.answer("❌ Неверный формат!\nИспользуй: `/divorce имя1 + имя2`", parse_mode="Markdown")
        return

    parts = [p.strip() for p in args.split("+")]
    if len(parts) != 2:
        await message.answer("❌ Неверный формат!\nИспользуй: `/divorce имя1 + имя2`", parse_mode="Markdown")
        return

    name1, name2 = parts[0], parts[1]
    db = load_db()
    key = f"{name1}|{name2}" if f"{name1}|{name2}" in db["marriages"] else f"{name2}|{name1}"

    if key not in db["marriages"]:
        await message.answer(f"❌ Брак *{name1}* и *{name2}* не найден!", parse_mode="Markdown")
        return

    db["pending"].append({
        "type": "divorce",
        "name1": name1,
        "name2": name2,
        "user_id": message.from_user.id,
        "username": message.from_user.username or message.from_user.full_name,
        "cost": 150
    })
    save_db(db)

    await message.answer(
        f"💔 *Заявка на развод создана!*\n\n"
        f"👤 *{name1}* + *{name2}*\n"
        f"💰 Стоимость: *150 gold*\n\n"
        f"Оплати через Tips с комментарием:\n"
        f"`развод {name1} + {name2}`\n\n"
        f"После оплаты администратор подтвердит ✅",
        parse_mode="Markdown"
    )

# ───────────────────────────────────────────────
# /pending — очередь заявок (только для всех, инфо)
# ───────────────────────────────────────────────

@dp.message(Command("pending"))
async def cmd_pending(message: Message):
    db = load_db()

    if not db["pending"]:
        await message.answer("✅ Очередь пуста! Нет ожидающих заявок.")
        return

    text = "📋 *Очередь заявок:*\n\n"
    for i, p in enumerate(db["pending"], 1):
        if p["type"] == "marry":
            text += f"{i}. 💍 Брак: *{p['name1']}* + *{p['name2']}* — {p['cost']} gold\n"
        elif p["type"] == "child":
            text += f"{i}. 👶 Дети: *{p['name1']}* + *{p['name2']}* × {p['count']} — {p['cost']} gold\n"
        elif p["type"] == "divorce":
            text += f"{i}. 💔 Развод: *{p['name1']}* + *{p['name2']}* — {p['cost']} gold\n"

    await message.answer(text, parse_mode="Markdown")

# ───────────────────────────────────────────────
# /confirm — подтверждение (только админ)
# ───────────────────────────────────────────────

@dp.message(Command("confirm"))
async def cmd_confirm(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ У тебя нет прав для этой команды!")
        return

    args = message.text.removeprefix("/confirm").strip()

    if "+" not in args:
        await message.answer("❌ Формат: `/confirm имя1 + имя2`", parse_mode="Markdown")
        return

    parts = [p.strip() for p in args.split("+")]
    if len(parts) != 2:
        await message.answer("❌ Формат: `/confirm имя1 + имя2`", parse_mode="Markdown")
        return

    name1, name2 = parts[0], parts[1]
    db = load_db()

    found = None
    found_idx = None
    for i, p in enumerate(db["pending"]):
        if {p["name1"], p["name2"]} == {name1, name2}:
            found = p
            found_idx = i
            break

    if not found:
        await message.answer(f"❌ Заявка для *{name1}* и *{name2}* не найдена в очереди!", parse_mode="Markdown")
        return

    db["pending"].pop(found_idx)

    if found["type"] == "marry":
        key = f"{found['name1']}|{found['name2']}"
        db["marriages"][key] = {
            "name1": found["name1"],
            "name2": found["name2"],
            "children": 0
        }
        save_db(db)
        await message.answer(
            f"✅ *Брак подтверждён!*\n\n"
            f"💍 *{found['name1']}* + *{found['name2']}* теперь женаты!\n"
            f"🎉 Поздравляем молодожёнов!",
            parse_mode="Markdown"
        )

    elif found["type"] == "child":
        key = f"{found['name1']}|{found['name2']}" if f"{found['name1']}|{found['name2']}" in db["marriages"] else f"{found['name2']}|{found['name1']}"
        if key in db["marriages"]:
            db["marriages"][key]["children"] = db["marriages"][key].get("children", 0) + found["count"]
        save_db(db)
        await message.answer(
            f"✅ *Дети подтверждены!*\n\n"
            f"👨‍👩‍👧 *{found['name1']}* + *{found['name2']}*\n"
            f"Добавлено детей: *{found['count']}*",
            parse_mode="Markdown"
        )

    elif found["type"] == "divorce":
        key = f"{found['name1']}|{found['name2']}" if f"{found['name1']}|{found['name2']}" in db["marriages"] else f"{found['name2']}|{found['name1']}"
        if key in db["marriages"]:
            del db["marriages"][key]
        save_db(db)
        await message.answer(
            f"💔 *Развод подтверждён!*\n\n"
            f"*{found['name1']}* и *{found['name2']}* теперь разведены.",
            parse_mode="Markdown"
        )

# ───────────────────────────────────────────────
# /marriage — проверить статус
# ───────────────────────────────────────────────

@dp.message(Command("marriage"))
async def cmd_marriage(message: Message):
    args = message.text.removeprefix("/marriage").strip()

    if not args:
        await message.answer("❌ Укажи имя!\nПример: `/marriage ИмяПользователя`", parse_mode="Markdown")
        return

    db = load_db()
    found = None

    for key, m in db["marriages"].items():
        if m["name1"].lower() == args.lower() or m["name2"].lower() == args.lower():
            found = m
            break

    if not found:
        await message.answer(f"💔 *{args}* сейчас не состоит в браке.", parse_mode="Markdown")
        return

    partner = found["name2"] if found["name1"].lower() == args.lower() else found["name1"]
    children = found.get("children", 0)

    await message.answer(
        f"💍 *Статус брака*\n\n"
        f"👤 *{args}* + *{partner}*\n"
        f"👶 Дети: *{children}*",
        parse_mode="Markdown"
    )

# ───────────────────────────────────────────────
# /cancel — отменить заявку (только админ)
# ───────────────────────────────────────────────

@dp.message(Command("cancel"))
async def cmd_cancel(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ У тебя нет прав!")
        return

    args = message.text.removeprefix("/cancel").strip()
    if "+" not in args:
        await message.answer("❌ Формат: `/cancel имя1 + имя2`", parse_mode="Markdown")
        return

    parts = [p.strip() for p in args.split("+")]
    name1, name2 = parts[0], parts[1]
    db = load_db()

    for i, p in enumerate(db["pending"]):
        if {p["name1"], p["name2"]} == {name1, name2}:
            db["pending"].pop(i)
            save_db(db)
            await message.answer(f"🗑 Заявка *{name1}* + *{name2}* удалена из очереди.", parse_mode="Markdown")
            return

    await message.answer("❌ Заявка не найдена!")

# ───────────────────────────────────────────────
# ЗАПУСК
# ───────────────────────────────────────────────

async def main():
    print("✅ Бот запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

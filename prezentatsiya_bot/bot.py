import asyncio
import json
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN, ADMIN_ID, CARD, CARD_OWNER

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# ========= ORDER RAQAM =========
def get_order_number():
    if not os.path.exists("orders.json"):
        with open("orders.json", "w") as f:
            json.dump({"order": 0}, f)

    with open("orders.json", "r") as f:
        data = json.load(f)

    data["order"] += 1

    with open("orders.json", "w") as f:
        json.dump(data, f)

    return data["order"]

# ========= ORDER -> USER SAQLASH =========
def save_order(order_id, user_id):
    if not os.path.exists("orders_db.json"):
        with open("orders_db.json", "w") as f:
            json.dump({}, f)

    with open("orders_db.json", "r") as f:
        db = json.load(f)

    db[str(order_id)] = user_id

    with open("orders_db.json", "w") as f:
        json.dump(db, f, indent=4)

# ========= HOLATLAR =========
class Order(StatesGroup):
    topic = State()
    info = State()
    slides = State()
    fast = State()
    design = State()
    check = State()

# ========= MENU =========
def main_menu():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📝 Buyurtma berish")]],
        resize_keyboard=True
    )

# ========= START =========
@dp.message(Command("start"))
async def start(msg: types.Message):
    await msg.answer(
"""👋 Assalomu alaykum!

Bu bot orqali siz prezentatsiya buyurtma qilishingiz mumkin.

📌 Individual talab asosida tayyorlanadi
🤖 Admin va AI yordamida yaratiladi
🎨 Dizayn va tahrir qilinadi
🌐 UZ / RU / EN tillarda
⏱ Oddiy va tezkor xizmat mavjud

Boshlash uchun pastdagi tugmani bosing 👇""",
        reply_markup=main_menu()
    )

# ========= BUYURTMA BOSHLASH =========
@dp.message(F.text == "📝 Buyurtma berish")
async def order_start(msg: types.Message, state: FSMContext):
    await state.set_state(Order.topic)
    await msg.answer("📚 Fan va mavzu nomini yozing")

# ========= FAN + MAVZU =========
@dp.message(Order.topic)
async def topic(msg: types.Message, state: FSMContext):
    await state.update_data(topic=msg.text)
    await state.set_state(Order.info)
    await msg.answer("👤 Ism familiya / 🏫 Institut / 📘 Fakultet yozing")

# ========= SHAXSIY MA’LUMOT =========
@dp.message(Order.info)
async def info(msg: types.Message, state: FSMContext):
    await state.update_data(info=msg.text)

    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="10-15 slayd — 10 000 so‘m")],
            [KeyboardButton(text="16-20 slayd — 15 000 so‘m")],
            [KeyboardButton(text="21-25 slayd — 20 000 so‘m")]
        ],
        resize_keyboard=True
    )

    await state.set_state(Order.slides)
    await msg.answer("📊 Slayd sonini tanlang", reply_markup=kb)

# ========= SLAYD TANLASH =========
@dp.message(Order.slides)
async def slides(msg: types.Message, state: FSMContext):
    if "10-15" in msg.text:
        price = 10000
    elif "16-20" in msg.text:
        price = 15000
    else:
        price = 20000

    await state.update_data(price=price)

    kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="Ha +5000"), KeyboardButton(text="Yo‘q")]],
        resize_keyboard=True
    )

    await state.set_state(Order.fast)
    await msg.answer(f"💰 Tanlangan narx: {price} so‘m\n⚡ Tezkor xizmat kerakmi?", reply_markup=kb)

# ========= TEZKOR =========
@dp.message(Order.fast)
async def fast(msg: types.Message, state: FSMContext):
    data = await state.get_data()
    price = data["price"]

    if msg.text == "Ha +5000":
        price += 5000

    await state.update_data(final_price=price)

    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎨 Oddiy dizayn")],
            [KeyboardButton(text="✨ Zamonaviy dizayn")]
        ],
        resize_keyboard=True
    )

    await state.set_state(Order.design)
    await msg.answer("🎨 Dizayn turini tanlang", reply_markup=kb)

# ========= DIZAYN =========
@dp.message(Order.design)
async def design(msg: types.Message, state: FSMContext):
    await state.update_data(design=msg.text)
    data = await state.get_data()

    await msg.answer(
        f"💳 To‘lov uchun karta:\n{CARD}\n{CARD_OWNER}\n\n"
        f"💰 Umumiy summa: {data['final_price']} so‘m\n"
        "📸 Chekni yuboring"
    )

    await state.set_state(Order.check)

# ========= CHEK QABUL QILISH =========
@dp.message(Order.check, F.photo)
async def check(msg: types.Message, state: FSMContext):
    data = await state.get_data()

    user_id = msg.from_user.id
    order_number = get_order_number()

    # Order -> user mapping saqlash
    save_order(order_number, user_id)

    # Admin ga chiroyli xabar
    await bot.send_photo(
        ADMIN_ID,
        msg.photo[-1].file_id,
        caption=f"""
🆕 BUYURTMA #{order_number}

User ID: {user_id}
👤 {msg.from_user.full_name}
📚 {data['topic']}
🎨 {data['design']}
💰 {data['final_price']} so‘m
"""
    )

    # Foydalanuvchiga soddaroq javob
    await msg.answer("✅ Buyurtma qabul qilindi. Admin siz bilan bog‘lanadi.")
    await state.clear()

# ========= ADMIN PREZENTATSIYA YUBORISH (#ID) =========
@dp.message(F.document)
async def admin_send(msg: types.Message):

    # Faqat admin yubora oladi
    if msg.from_user.id != ADMIN_ID:
        return

    if not msg.caption:
        await msg.answer("Buyurtma raqamini yozing: masalan, #102")
        return

    order_id = msg.caption.replace("#", "").strip()

    if not os.path.exists("orders_db.json"):
        await msg.answer("Buyurtmalar bazasi topilmadi.")
        return

    with open("orders_db.json", "r") as f:
        db = json.load(f)

    if order_id not in db:
        await msg.answer("Buyurtma topilmadi.")
        return

    user_id = db[order_id]

    try:
        await bot.send_document(
            user_id,
            msg.document.file_id,
            caption=f"✅ Sizning buyurtmangiz #{order_id} tayyor!"
        )
        await msg.answer("📤 Foydalanuvchiga yuborildi.")
    except Exception as e:
        await msg.answer(f"❌ Yuborilmadi: {e}")

# ========= RUN =========
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

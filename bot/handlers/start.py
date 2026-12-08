from aiogram import Router
from aiogram.types import Message
from aiogram.filters import CommandStart
from bot.keyboards.main import main_kb
from bot.database.db import get_user
router=Router()
@router.message(CommandStart())
async def start(msg: Message):
    u=await get_user(msg.from_user.id)
    if u["is_blocked"]: await msg.answer("Siz bloklangansiz."); return
    await msg.answer(f"Salom, {msg.from_user.first_name}! 👋\n\nTalabalar uchun 10 ta xizmat botiga xush kelibsiz.\n🎁 Birinchi slayd (5 betgacha) - BEPUL!\n\nXizmatni tanlang:", reply_markup=main_kb())

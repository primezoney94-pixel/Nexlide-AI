from aiogram import Router
from aiogram.types import Message
from aiogram.filters import CommandStart
from bot.keyboards.slides_kb import main_reply_kb
from bot.database.db import get_user
router=Router()
@router.message(CommandStart())
async def start(msg: Message):
    u=await get_user(msg.from_user.id)
    if u["is_blocked"]:
        await msg.answer("Siz bloklangansiz.")
        return
    await msg.answer(f"Assalomu alaykum, {msg.from_user.first_name}!\n\nNexlide-AI - Talabalar uchun professional slayd va hujjat boti.\n\nBirinchi slayd (10 tagacha) - BEPUL!\n\nPastdagi menyudan xizmatni tanlang:", reply_markup=main_reply_kb())

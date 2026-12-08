from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from bot.database.db import get_user, update_user, stats, all_user_ids, get_payment, set_payment_status
from bot.config import settings
from aiogram import Bot
router=Router()
def is_admin(uid): return uid in settings.ADMIN_IDS
@router.message(Command("admin"))
async def admin_panel(msg: Message):
    if not is_admin(msg.from_user.id): await msg.answer("Siz admin emassiz."); return
    u,o,t,p=await stats()
    await msg.answer(f"👑 ADMIN PANEL\n\n👥 Userlar: {u}\n📦 Buyurtmalar: {o}\n💰 Jami tushum: {t:,} so'm\n⏳ Kutilayotgan to'lovlar: {p}\n\nBuyruqlar:\n/broadcast - hammaga xabar\n/addbalance <id> <summa>\n/block <id>\n/unblock <id>")
class Broadcast(StatesGroup):
    waiting_text=State()
@router.message(Command("broadcast"))
async def broadcast(msg: Message, state: FSMContext):
    if not is_admin(msg.from_user.id): return
    await state.set_state(Broadcast.waiting_text); await msg.answer("Hammaga yuboriladigan matnni yozing:")
@router.message(Broadcast.waiting_text)
async def do_broadcast(msg: Message, state: FSMContext):
    bot=Bot(token=settings.BOT_TOKEN); ids=await all_user_ids(); sent=0
    for uid in ids:
        try: await bot.send_message(uid, f"📢 Admin xabari:\n\n{msg.text}"); sent+=1
        except: pass
    await msg.answer(f"✅ {sent} ta userga yuborildi."); await state.clear()
@router.message(Command("addbalance"))
async def add_balance(msg: Message):
    if not is_admin(msg.from_user.id): return
    try: _,uid,amount=msg.text.split(); uid=int(uid); amount=int(amount)
    except: await msg.answer("Format: /addbalance 123456 10000"); return
    u=await get_user(uid); await update_user(uid, balance=u["balance"]+amount); await msg.answer(f"✅ {uid} ga {amount:,} so'm qo'shildi.")
@router.message(Command("block"))
async def block(msg: Message):
    if not is_admin(msg.from_user.id): return
    try: uid=int(msg.text.split()[1])
    except: await msg.answer("Format: /block 123456"); return
    await update_user(uid, is_blocked=1); await msg.answer("Bloklandi.")
@router.message(Command("unblock"))
async def unblock(msg: Message):
    if not is_admin(msg.from_user.id): return
    try: uid=int(msg.text.split()[1])
    except: await msg.answer("Format: /unblock 123456"); return
    await update_user(uid, is_blocked=0); await msg.answer("Blokdan chiqarildi.")
@router.callback_query(F.data.startswith("pay_approve:"))
async def approve(cb: CallbackQuery):
    if not is_admin(cb.from_user.id): await cb.answer("Admin emassiz"); return
    pid=int(cb.data.split(":")[1]); p=await get_payment(pid)
    if not p or p["status"]!="pending": await cb.answer("Allaqachon ko'rib chiqilgan"); return
    await set_payment_status(pid,"approved"); u=await get_user(p["telegram_id"]); await update_user(p["telegram_id"], balance=u["balance"]+p["amount"])
    bot=Bot(token=settings.BOT_TOKEN)
    try: await bot.send_message(p["telegram_id"], f"✅ To'lovingiz tasdiqlandi! Balansingizga {p['amount']:,} so'm qo'shildi. 💰")
    except: pass
    await cb.message.edit_caption(caption=f"✅ Tasdiqlandi #{pid} - {p['amount']:,} so'm"); await cb.answer("Tasdiqlandi")
@router.callback_query(F.data.startswith("pay_reject:"))
async def reject(cb: CallbackQuery):
    if not is_admin(cb.from_user.id): await cb.answer("Admin emassiz"); return
    pid=int(cb.data.split(":")[1]); p=await get_payment(pid)
    if not p or p["status"]!="pending": await cb.answer("Allaqachon ko'rib chiqilgan"); return
    await set_payment_status(pid,"rejected")
    bot=Bot(token=settings.BOT_TOKEN)
    try: await bot.send_message(p["telegram_id"], f"❌ To'lovingiz rad etildi ({p['amount']:,} so'm). Chekni qayta tekshirib yuboring.")
    except: pass
    await cb.message.edit_caption(caption=f"❌ Rad etildi #{pid}"); await cb.answer("Rad etildi")

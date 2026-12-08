from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from bot.keyboards.main import topup_kb, admin_approve_kb, back_kb, main_kb
from bot.database.db import get_user, add_payment
from bot.config import settings
from aiogram import Bot
router=Router()
class Topup(StatesGroup):
    waiting_receipt=State()
@router.callback_query(F.data=="balance")
async def balance(cb: CallbackQuery):
    u=await get_user(cb.from_user.id); await cb.message.answer(f"💰 Balansingiz: {u['balance']:,} so'm\n🎁 Bepul slayd: {'ishlatilgan' if u['is_free_used'] else 'mavjud'}", reply_markup=back_kb()); await cb.answer()
@router.callback_query(F.data=="topup")
async def topup(cb: CallbackQuery):
    await cb.message.answer(f"💳 Balans to'ldirish\n\nKarta: {settings.CARD_NUMBER}\nEgasi: {settings.CARD_OWNER}\n\nSummani tanlang, pulni tashlab chekni yuboring.", reply_markup=topup_kb()); await cb.answer()
@router.callback_query(F.data.startswith("topup_amount:"))
async def topup_amount(cb: CallbackQuery, state: FSMContext):
    amount=int(cb.data.split(":")[1]); await state.update_data(topup_amount=amount); await state.set_state(Topup.waiting_receipt)
    await cb.message.answer(f"{amount:,} so'm tanlandi.\n\nEndi {settings.CARD_NUMBER} kartaga pulni tashlab, chek screenshotini shu yerga yuboring (rasm sifatida)."); await cb.answer()
@router.message(Topup.waiting_receipt, F.photo)
async def receipt(msg: Message, state: FSMContext):
    data=await state.get_data(); amount=int(data.get("topup_amount",0)); file_id=msg.photo[-1].file_id
    pid=await add_payment(msg.from_user.id, amount, file_id)
    await msg.answer("✅ Chek qabul qilindi. Admin tasdiqlashini kuting.", reply_markup=main_kb())
    bot=Bot(token=settings.BOT_TOKEN)
    for admin_id in settings.ADMIN_IDS:
        try: await bot.send_photo(admin_id, file_id, caption=f"🧾 Yangi to'lov #{pid}\nUser: @{msg.from_user.username or msg.from_user.id} ({msg.from_user.id})\nSumma: {amount:,} so'm", reply_markup=admin_approve_kb(pid))
        except Exception as e: print(e)
    await state.clear()

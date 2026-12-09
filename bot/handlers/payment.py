"""
NEXLIDE — Balans to'ldirish (tuzatilgan versiya)
Muammolar:
1. Faqat 3 ta tayyor summa edi -> endi "Boshqa summa" tugmasi bor, o'zi xohlagan summani yozadi
2. Rasm (chek) yuborganda bot jim turardi / fayl bo'lib kelsa qabul qilmasdi -> endi darhol javob beradi + adminga yuboradi

O'rnatish:
1. Bu faylni bot/handlers/payment.py ga nusxala
2. main.py da routerni qo'sh:
   from bot.handlers import payment
   dp.include_router(payment.router)
3. Eski to'ldirish tugmalaring callback_data si topup:... bo'lishi shart emas —
   bu fayl o'zining topup_kb() klaviaturasini beradi. Agar eski kodingda
   balans tugmasi boshqa handlerda bo'lsa, o'sha yerdan topup_kb() ni chaqir.
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import html

router = Router()

# ---- Sozlamalar ----
try:
    from bot.config import settings
    CARD_NUMBER = getattr(settings, "CARD_NUMBER", "5614 6821 1744 4929")
    CARD_OWNER = getattr(settings, "CARD_OWNER", "Ibrohim N.")
    # Loyihada ADMIN_IDS (ro'yxat) ishlatiladi — ADMIN_ID (bitta) emas!
    _ids = getattr(settings, "ADMIN_IDS", None)
    if isinstance(_ids, list) and _ids:
        ADMIN_IDS = [int(x) for x in _ids]
    elif getattr(settings, "ADMIN_ID", None):
        ADMIN_IDS = [int(getattr(settings, "ADMIN_ID"))]
    else:
        ADMIN_IDS = []
    ADMIN_ID = ADMIN_IDS[0] if ADMIN_IDS else 0
except Exception:
    CARD_NUMBER = "5614 6821 1744 4929"
    CARD_OWNER = "Ibrohim N."
    ADMIN_IDS = []
    ADMIN_ID = 0

try:
    from bot.database.db import get_user
except Exception:
    async def get_user(uid):
        return {"balance": 0, "is_free_used": True}

MIN_TOPUP = 1000
MAX_TOPUP = 5000000

class TopupState(StatesGroup):
    waiting_custom_amount = State()
    waiting_receipt = State()

def topup_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="10 000 so'm", callback_data="topup:amount:10000")],
        [InlineKeyboardButton(text="20 000 so'm", callback_data="topup:amount:20000")],
        [InlineKeyboardButton(text="50 000 so'm", callback_data="topup:amount:50000")],
        [InlineKeyboardButton(text="✏️ Boshqa summa yozish", callback_data="topup:custom")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="topup:back")],
    ])

def admin_kb(user_id: int, amount: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"✅ Tasdiqlash — {amount:,} so'm", callback_data=f"admin:approve:{user_id}:{amount}")],
        [InlineKeyboardButton(text="❌ Rad etish", callback_data=f"admin:reject:{user_id}:{amount}")],
    ])

async def show_topup_menu(msg_or_cb_msg, amount: int | None = None):
    text = (
        "💳 <b>Balans to'ldirish</b>\n\n"
        f"Karta: <code>{CARD_NUMBER}</code>\n"
        f"Egasi: {CARD_OWNER}\n\n"
        "Summani tanlang, pulni tashlab chekni yuboring."
    )
    if amount:
        text = (
            f"✅ <b>{amount:,} so'm tanlandi.</b>\n\n"
            f"Endi <code>{CARD_NUMBER}</code> kartaga pulni tashlab, "
            "chek screenshotini shu yerga yuboring (rasm sifatida)."
        )
    return text

# --- 1. Balansni to'ldirish tugmasi (eski insufficient_kb dagi tugma bilan bir xil nom) ---
@router.callback_query(F.data.in_(["topup", "topup:start", "balance:topup", "insufficient:topup"]))
async def start_topup(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    await cb.message.answer(
        "💳 <b>Balans to'ldirish</b>\n\n"
        f"Karta: <code>{CARD_NUMBER}</code>\n"
        f"Egasi: {CARD_OWNER}\n\n"
        "Summani tanlang, pulni tashlab chekni yuboring.",
        parse_mode="HTML", reply_markup=topup_kb())
    await cb.answer()

@router.callback_query(F.data == "topup:custom")
async def ask_custom(cb: CallbackQuery, state: FSMContext):
    await state.set_state(TopupState.waiting_custom_amount)
    await cb.message.answer(
        "✏️ <b>O'zingiz xohlagan summani yozing</b>\n\n"
        f"Minimal: {MIN_TOPUP:,} so'm\n"
        "Misol: <code>15000</code> yoki <code>75000</code>\n\n"
        "Faqat raqam yozing.",
        parse_mode="HTML")
    await cb.answer()

@router.message(TopupState.waiting_custom_amount)
async def got_custom_amount(msg: Message, state: FSMContext):
    raw = (msg.text or "").replace(" ", "").replace(",", "").replace("so'm", "").replace("sum", "").strip()
    if not raw.isdigit():
        await msg.answer("❌ Faqat raqam yozing. Misol: <code>15000</code>", parse_mode="HTML")
        return
    amount = int(raw)
    if amount < MIN_TOPUP:
        await msg.answer(f"❌ Minimal summa {MIN_TOPUP:,} so'm. Qayta yozing:", parse_mode="HTML")
        return
    if amount > MAX_TOPUP:
        await msg.answer(f"❌ Juda katta summa. Maksimal {MAX_TOPUP:,} so'm.", parse_mode="HTML")
        return
    await state.update_data(topup_amount=amount)
    await state.set_state(TopupState.waiting_receipt)
    await msg.answer(
        f"✅ <b>{amount:,} so'm tanlandi.</b>\n\n"
        f"Endi <code>{CARD_NUMBER}</code> kartaga pulni tashlab, "
        "chek screenshotini shu yerga yuboring (rasm sifatida).",
        parse_mode="HTML")

@router.callback_query(F.data.startswith("topup:amount:"))
async def choose_amount(cb: CallbackQuery, state: FSMContext):
    amount = int(cb.data.split(":")[-1])
    await state.update_data(topup_amount=amount)
    await state.set_state(TopupState.waiting_receipt)
    await cb.message.answer(
        f"✅ <b>{amount:,} so'm tanlandi.</b>\n\n"
        f"Endi <code>{CARD_NUMBER}</code> kartaga pulni tashlab, "
        "chek screenshotini shu yerga yuboring (rasm sifatida).",
        parse_mode="HTML")
    await cb.answer()

# --- 2. CHEK RASMI KELGANDA — FAYL BO'LIB KELSA HAM QABUL QILADI ---
@router.message(TopupState.waiting_receipt, F.photo | F.document)
async def got_receipt(msg: Message, state: FSMContext):
    data = await state.get_data()
    amount = int(data.get("topup_amount") or 0)
    if amount <= 0:
        await msg.answer("❌ Avval summani tanlang. /start dan qayta boshlang.")
        await state.clear()
        return
    # Fayl bo'lib kelgan bo'lsa — HAR QANDAY faylni qabul qilamiz.
    # Kompyuterdan yuborilgan jpg da mime ba'zan bo'sh / octet-stream bo'ladi,
    # shuning uchun mime va kengaytmani tekshirmaymiz — chek deb qabul qilamiz.
    file_id = None
    is_document = False
    if msg.photo:
        file_id = msg.photo[-1].file_id
    elif msg.document:
        file_id = msg.document.file_id
        is_document = True
        print(f"Chek fayl bo'lib keldi: {msg.document.file_name} mime={msg.document.mime_type}")
    if not file_id:
        await msg.answer("📸 Iltimos, chekni rasm sifatida yuboring.", parse_mode="HTML")
        return
    # Foydalanuvchiga DARHOL javob
    await msg.answer(
        "✅ <b>Chek qabul qilindi!</b>\n\n"
        f"Summa: <b>{amount:,} so'm</b>\n"
        "Admin tekshirib, balansingizga qo'shib beradi.\n"
        "Odatda 5-15 daqiqada tasdiqlanadi.\n\n"
        "Tasdiqlanganda bot sizga xabar beradi. ⏳",
        parse_mode="HTML")
    # Adminga yuborish — fayl bo'lsa document qilib, rasm bo'lsa photo qilib
    print(f"Chek qabul qilindi: user={msg.from_user.id} amount={amount} ADMIN_IDS={ADMIN_IDS}")
    if not ADMIN_IDS:
        print("OGOHLANTIRISH: ADMIN_IDS bo'sh — .env da ADMIN_IDS yozilmagan!")
        await msg.answer("⚠️ Admin ID sozlanmagan, shuning uchun tasdiqlash kechikishi mumkin. Adminga yozing.")
    for admin_id in ADMIN_IDS:
        try:
            safe_name = html.escape(msg.from_user.full_name or "-")
            safe_username = html.escape(msg.from_user.username or "-")
            caption = (
                f"🧾 <b>Yangi to'lov cheki</b>\n\n"
                f"👤 Foydalanuvchi: {safe_name} (ID: <code>{msg.from_user.id}</code>)\n"
                f"💰 Summa: <b>{amount:,} so'm</b>\n"
                f"🆔 Username: @{safe_username}"
            )
            kb = admin_kb(msg.from_user.id, amount)
            if is_document:
                await msg.bot.send_document(admin_id, file_id, caption=caption, parse_mode="HTML", reply_markup=kb)
            else:
                await msg.bot.send_photo(admin_id, file_id, caption=caption, parse_mode="HTML", reply_markup=kb)
            print(f"Adminga yuborildi: {admin_id}")
        except Exception as e:
            print(f"Adminga ({admin_id}) chek yuborishda xato: {e}")
    if ADMIN_IDS:
        pass
    await state.clear()

@router.message(TopupState.waiting_receipt)
async def receipt_wrong_type(msg: Message, state: FSMContext):
    await msg.answer(
        "📸 Iltimos, chekni <b>rasm sifatida</b> yuboring (screenshot).\n"
        "Matn emas — galereyadan rasm tanlab yuboring.",
        parse_mode="HTML")

# --- 3. Admin tasdiqlash / rad etish ---
@router.callback_query(F.data.startswith("admin:approve:"))
async def admin_approve(cb: CallbackQuery):
    try:
        _, _, uid, amount = cb.data.split(":")
        uid, amount = int(uid), int(amount)
    except Exception:
        await cb.answer("Xato format", show_alert=True)
        return
    # Ikki marta bosilsa ikki marta pul qo'shilmasin
    if "TASDIQLANDI" in (cb.message.caption or ""):
        await cb.answer("Allaqachon tasdiqlangan ✅", show_alert=True)
        return
    try:
        from bot.database.db import update_user
        user = await get_user(uid)
        new_balance = int(user.get("balance", 0) or 0) + amount
        await update_user(uid, balance=new_balance)
        print(f"Admin tasdiqladi: user={uid} amount={amount} new_balance={new_balance}")
    except Exception as e:
        print(f"Balansga qo'shishda xato: {e}")
        await cb.answer(f"Balansga qo'shishda xato: {e}", show_alert=True)
        return
    # caption da </> kabi belgilar bo'lishi mumkin — HTML siz tahrirlaymiz, aks holda yana parse xatosi chiqadi
    try:
        await cb.message.edit_caption(
            (cb.message.caption or "") + "\n\n✅ TASDIQLANDI", reply_markup=None)
    except Exception as e:
        print(f"edit_caption xatosi (tasdiqlash): {e}")
        try:
            await cb.message.edit_reply_markup(reply_markup=None)
        except Exception:
            pass
    try:
        await cb.bot.send_message(uid, f"✅ <b>Balans to'ldirildi!</b>\n\n💰 +{amount:,} so'm\nEndi buyurtma berishingiz mumkin. 🎉", parse_mode="HTML")
    except Exception:
        pass
    await cb.answer("Tasdiqlandi ✅")

@router.callback_query(F.data.startswith("admin:reject:"))
async def admin_reject(cb: CallbackQuery):
    try:
        _, _, uid, amount = cb.data.split(":")
        uid, amount = int(uid), int(amount)
    except Exception:
        await cb.answer("Xato format", show_alert=True)
        return
    try:
        await cb.message.edit_caption((cb.message.caption or "") + "\n\n❌ RAD ETILDI", reply_markup=None)
    except Exception as e:
        print(f"edit_caption xatosi (rad): {e}")
        try:
            await cb.message.edit_reply_markup(reply_markup=None)
        except Exception:
            pass
    try:
        await cb.bot.send_message(uid, f"❌ <b>To'lovingiz rad etildi.</b>\n\nSumma: {amount:,} so'm\nSababini bilish uchun adminga yozing.", parse_mode="HTML")
    except Exception:
        pass
    await cb.answer("Rad etildi")

@router.callback_query(F.data == "topup:back")
async def topup_back(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    await cb.message.answer("🏠 Bosh menyu:", reply_markup=None)
    await cb.answer()

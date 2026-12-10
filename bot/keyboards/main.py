from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardRemove
from bot.services_config import SERVICES
from bot.config import price_text

def remove_old_kb():
    """Eski pastki (reply) tugmalarni butunlay o'chiradi — endi faqat inline tugmalar bo'ladi."""
    return ReplyKeyboardRemove()

def main_kb():
    """Yangi Bosh menyu — o'ziga mos, qiziq, psixologik tugmalar."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✨ 🎓 Slayd Yaratish — 1-marta BEPUL 🎁", callback_data="slides:restart")],
        [InlineKeyboardButton(text="📝 Referat", callback_data="svc:referat"), InlineKeyboardButton(text="📄 Maqola", callback_data="svc:article")],
        [InlineKeyboardButton(text="🎓 Kurs ishi", callback_data="svc:coursework"), InlineKeyboardButton(text="👨‍🎓 Diplom yordam", callback_data="svc:diplom")],
        [InlineKeyboardButton(text="📚 Mustaqil ish", callback_data="svc:homework"), InlineKeyboardButton(text="✍️ Insho", callback_data="svc:essay")],
        [InlineKeyboardButton(text="🌐 Tarjima + Tahrir", callback_data="svc:translate"), InlineKeyboardButton(text="❓ Test tuzish", callback_data="svc:test")],
        [InlineKeyboardButton(text="💼 Rezyume / Xat", callback_data="svc:resume")],
        [InlineKeyboardButton(text="💰 Balansim", callback_data="balance"), InlineKeyboardButton(text="💳 Balans to'ldirish", callback_data="topup")],
        [InlineKeyboardButton(text="💛 Kursdoshimga ulashish", callback_data="share"), InlineKeyboardButton(text="🆘 Yordam", callback_data="help")],
    ])

def back_to_menu_text(name="jigar"):
    return (f"Qaytganingdan xursandman, {name}! 😊🔥\n\n"
            "Qani, davom etamiz! ✨ Sen yana to'g'ri joydasan — bu yerda darslaring yengil bo'ladi! 💛\n\n"
            "🎓 Slayd, referat, maqola — hammasini chiroyli va rasmiy qilib yasab beraman.\n"
            "🎁 Birinchi slayding — <b>mutlaqo BEPUL!</b>\n\n"
            "👇 Quyidan keraklisini tanla, boshladik!")

def welcome_text(name):
    return (f"Salom, {name}! 👋😊\n\n"
            "Xush kelibsan, jigar! 🔥 Sen to'g'ri joydasan — bu yerda darslaring ancha yengil bo'ladi! ✨\n\n"
            "🎓 Slayd, referat, maqola — hammasini 1 daqiqada, chiroyli va rasmiy qilib yasab beraman.\n"
            "🎁 Birinchi slayding — <b>mutlaqo BEPUL!</b>\n\n"
            "👇 Quyidan keraklisini tanla, boshladik!")

def pages_kb(service):
    pages=SERVICES[service]["pages"]
    rows=[]
    for i in range(0,len(pages),2):
        row=[]
        for p in pages[i:i+2]:
            label=f"{p} bet" if service!="resume" else "Tayyorlash"
            if service=="slides" and p==5: label="5 bet 🎁 BEPUL"
            row.append(InlineKeyboardButton(text=label, callback_data=f"pages:{service}:{p}"))
        rows.append(row)
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_to_menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def confirm_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Tasdiqlash va tayyorlash", callback_data="confirm_order")],[InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_order")]])

def insufficient_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="💳 Balansni to'ldirish", callback_data="topup")],[InlineKeyboardButton(text="⬅️ Orqaga / Bosh menyu", callback_data="back_to_menu")],[InlineKeyboardButton(text="💰 Balansni ko'rish", callback_data="balance")]])

def topup_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="10 000 so'm", callback_data="topup_amount:10000")],[InlineKeyboardButton(text="20 000 so'm", callback_data="topup_amount:20000")],[InlineKeyboardButton(text="50 000 so'm", callback_data="topup_amount:50000")],[InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_to_menu")]])

def admin_approve_kb(pid):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"pay_approve:{pid}"), InlineKeyboardButton(text="❌ Rad etish", callback_data=f"pay_reject:{pid}")]])

def back_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Bosh menyu", callback_data="back_to_menu")]])

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton

# Pastda doimiy turadigan Menu - videodagidek
def main_reply_kb():
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="📊 Slayd Yaratish"), KeyboardButton(text="📝 Referat Yozish")],
        [KeyboardButton(text="🎓 Kurs Ishi"), KeyboardButton(text="📄 Maqola Yozish")],
        [KeyboardButton(text="🧩 Krossvord Tuzish"), KeyboardButton(text="❓ Test Yaratish")],
        [KeyboardButton(text="👤 Mening Kabinetim")],
    ], resize_keyboard=True, input_field_placeholder="Menyudan tanlang...")

def back_continue_kb(back_cb="slides:back", continue_cb="slides:continue"):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Orqaga", callback_data=back_cb), InlineKeyboardButton(text="Davom etish ➡️", callback_data=continue_cb)]])

def back_kb(back_cb="slides:back"):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Orqaga", callback_data=back_cb)]])

# 4. Slayd soni + narx grid - videodagi narxlar asosida, bizda yanada aniq
SLIDE_PRICES = {10: 3000, 13: 4000, 16: 5000, 20: 6500, 23: 7500, 30: 9000}
def slides_count_kb(selected=15):
    rows=[]
    items=list(SLIDE_PRICES.items())
    for i in range(0, len(items), 2):
        row=[]
        for count, price in items[i:i+2]:
            mark="✅ " if count==selected else ""
            row.append(InlineKeyboardButton(text=f"{mark}{count} slayd - {price:,} so'm", callback_data=f"slides:count:{count}"))
        rows.append(row)
    rows.append([InlineKeyboardButton(text=f"➡️ Davom etish — {selected} slayd", callback_data=f"slides:count_confirm:{selected}")])
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="slides:back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

# 5. Dizayn - 3 ta, videoda 1 ta edi, bizda 3 ta
DESIGNS = {
    "klassik": {"name":"📄 Klassik","desc":"Oddiy, toza, o'qituvchi uchun eng qulay. Oq fon + to'q ko'k sarlavha."},
    "professional": {"name":"💼 Professional","desc":"Biznes uslub. To'q fon + yorqin aksent. Himoya / taqdimot uchun."},
    "premium": {"name":"✨ Premium","desc":"Zamonaviy gradient + katta rasmlar. Eng chiroylisi."},
}
def design_kb(selected="professional"):
    rows=[]
    for key, d in DESIGNS.items():
        mark="✅ " if key==selected else ""
        rows.append([InlineKeyboardButton(text=f"{mark}{d['name']}", callback_data=f"slides:design:{key}")])
    rows.append([InlineKeyboardButton(text=f"➡️ Davom etish — {DESIGNS[selected]['name']}", callback_data=f"slides:design_confirm:{selected}")])
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="slides:back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

# 6. Uslub - videodagi 8 ta + bizda nomlari aniq
STYLES = {
    "toq_kok": {"name":"🔵 To'q ko'k pastel","bg":"1E3A8A","accent":"3B82F6"},
    "yorqin_sariq": {"name":"🟡 Yorqin sariq","bg":"F59E0B","accent":"FDE68A"},
    "yorqin_yashil": {"name":"🟢 Yorqin yashil","bg":"059669","accent":"6EE7B7"},
    "yorqin_qizil": {"name":"🔴 Yorqin qizil","bg":"DC2626","accent":"FCA5A5"},
    "yorqin_kok": {"name":"🔷 Yorqin ko'k","bg":"0284C7","accent":"7DD3FC"},
    "binafsha": {"name":"🟣 Binafsha","bg":"7C3AED","accent":"C4B5FD"},
    "kosmik": {"name":"🌌 Kosmik","bg":"111827","accent":"A78BFA"},
    "oq_qora": {"name":"⚪ Qora-Oq / Minimal","bg":"111111","accent":"E5E7EB"},
}
def style_kb(selected="toq_kok"):
    rows=[]
    items=list(STYLES.items())
    for i in range(0, len(items), 2):
        row=[]
        for key, s in items[i:i+2]:
            mark="✅ " if key==selected else ""
            row.append(InlineKeyboardButton(text=f"{mark}{s['name']}", callback_data=f"slides:style:{key}"))
        rows.append(row)
    rows.append([InlineKeyboardButton(text=f"➡️ Davom etish — {STYLES[selected]['name']}", callback_data=f"slides:style_confirm:{selected}")])
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="slides:back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

# 7. Til - videodagidek 5 ta
LANGS = {"uz":"🇺🇿 O'zbekcha","ru":"🇷🇺 Ruscha","en":"🇬🇧 English","tr":"🇹🇷 Turkcha","qq":"🏳️ Qoraqalpoqcha"}
def lang_kb(selected="uz"):
    rows=[]
    items=list(LANGS.items())
    for i in range(0, len(items), 2):
        row=[]
        for key, name in items[i:i+2]:
            mark="✅ " if key==selected else ""
            row.append(InlineKeyboardButton(text=f"{mark}{name}", callback_data=f"slides:lang:{key}"))
        rows.append(row)
    rows.append([InlineKeyboardButton(text=f"➡️ Davom etish — {LANGS[selected]}", callback_data=f"slides:lang_confirm:{selected}")])
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="slides:back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def summary_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💳 To'lash va Tayyorlash", callback_data="slides:pay")],
        [InlineKeyboardButton(text="✏️ O'zgartirish", callback_data="slides:edit")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="slides:back")],
    ])

def edit_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✏️ Mavzuni o'zgartirish", callback_data="slides:edit:topic")],
        [InlineKeyboardButton(text="🔢 Slayd sonini o'zgartirish", callback_data="slides:edit:count")],
        [InlineKeyboardButton(text="🎨 Dizayn / Uslubni o'zgartirish", callback_data="slides:edit:design")],
        [InlineKeyboardButton(text="🌐 Tilni o'zgartirish", callback_data="slides:edit:lang")],
        [InlineKeyboardButton(text="⬅️ Xulosaga qaytish", callback_data="slides:back_to_summary")],
    ])

def after_done_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Yana slayd yaratish", callback_data="slides:restart")],
        [InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="slides:home")],
    ])

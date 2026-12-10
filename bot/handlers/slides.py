from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from bot.keyboards.slides_kb import *
from bot.keyboards.main import main_kb
from bot.database.db import get_user, update_user, add_order
from bot.services.claude_docs import generate as claude_generate
from bot.config import settings
import os
router=Router()
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
def file_format_kb(selected="pptx"):
    pptx_txt = "✅ 📄 PPTX" if selected=="pptx" else "📄 PPTX"
    pdf_txt = "✅ 📕 PDF" if selected=="pdf" else "📕 PDF"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=pptx_txt, callback_data="slides:file:pptx"),
         InlineKeyboardButton(text=pdf_txt, callback_data="slides:file:pdf")],
        [InlineKeyboardButton(text="💳 To'lash va yaratish", callback_data="slides:pay")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="slides:back")],
    ])

def retry_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text='🔄 Qayta urinish — yana yasash', callback_data='slides:restart')], [InlineKeyboardButton(text='🏠 Bosh menyu', callback_data='slides:home')], [InlineKeyboardButton(text='💬 Yordam / Admin bilan bog\'lanish', callback_data='slides:home')]])
class SlidesState(StatesGroup):
    author=State(); university=State(); faculty=State(); group=State(); teacher=State(); fan=State(); topic=State(); count=State(); design=State(); style=State(); lang=State(); summary=State(); file_format=State()
# Tarix stack - Orqaga bosganda oldingi qadamga qaytish uchun
HISTORY = {"author":"start","university":"author","faculty":"university","group":"faculty","teacher":"group","fan":"teacher","topic":"fan","count":"topic","design":"count","style":"design","lang":"style","summary":"lang","file_format":"summary"}
STEP_TEXT = {"author":"1/11 Muallif","university":"2/11 Universitet","faculty":"3/11 Fakultet / Yo'nalish","group":"4/11 Guruh","teacher":"5/11 O'qituvchi","fan":"6/11 Fan","topic":"7/11 Mavzu","count":"8/11 Slayd soni","design":"9/11 Dizayn","style":"10/11 Uslub","lang":"11/11 Til","file_format":"12/12 Fayl turi"}

async def go_step(msg, state, step):
    await state.update_data(step=step)
    data=await state.get_data()
    if step=="author":
        await state.set_state(SlidesState.author)
        await msg.answer("✨ <b>1/11 — Muallif</b>\n\nZo'r tanlov, jigar! 🔥 Taqdimotingni sening noming bilan bezaymiz 😊\n\nIsm-familiyangizni yozing:\n<i>Misol: Ibrohim Norbutayev</i>", parse_mode="HTML", reply_markup=back_kb("slides:home"))
    elif step=="university":
        await state.set_state(SlidesState.university)
        await msg.answer("🏛️ <b>2/11 — Universitet</b>\n\nAjoyib, davom etamiz! 💪\n\nUniversitet nomini yozing:\n<i>Misol: Toshkent Davlat Iqtisodiyot Universiteti</i>\n\nO'tkazib yuborish uchun: <b>-</b> yozing", parse_mode="HTML", reply_markup=back_kb())
    elif step=="faculty":
        await state.set_state(SlidesState.faculty)
        await msg.answer("🎓 <b>3/11 — Fakultet / Yo'nalish</b>\n\nFakultet va yo'nalishni yozing:\n<i>Misol: Buxgalteriya hisobi va audit fakulteti</i>\n\nO'tkazib yuborish uchun: <b>-</b> yozing", parse_mode="HTML", reply_markup=back_kb())
    elif step=="group":
        await state.set_state(SlidesState.group)
        await msg.answer("👥 <b>4/11 — Guruh</b>\n\nGuruhingizni yozing:\n<i>Misol: BH-23-01</i>\n\nO'tkazib yuborish uchun: <b>-</b> yozing", parse_mode="HTML", reply_markup=back_kb())
    elif step=="teacher":
        await state.set_state(SlidesState.teacher)
        await msg.answer("👨‍🏫 <b>5/11 — O'qituvchi</b>\n\nO'qituvchi ism-familiyasini yozing:\n<i>Misol: A. Karimov</i>\n\nO'tkazib yuborish uchun: <b>-</b> yozing", parse_mode="HTML", reply_markup=back_kb())
    elif step=="fan":
        await state.set_state(SlidesState.fan)
        await msg.answer("📚 <b>6/11 — Fan nomi</b>\n\nQaysi fandan tayyorlaymiz?\n<i>Misol: Matematika, Tarix, Biologiya</i>", parse_mode="HTML", reply_markup=back_kb())
    elif step=="topic":
        await state.set_state(SlidesState.topic)
        await msg.answer("📝 <b>7/11 — Mavzu</b>\n\nMavzuni yozing:\n<i>Misol: Algebra — Kvadrat tenglamalar</i>", parse_mode="HTML", reply_markup=back_kb())
    elif step=="count":
        await state.set_state(SlidesState.count)
        await msg.answer("🔢 <b>8/11 — Nechta slayd kerak?</b>\n\nNarxlar:\n• 10 slayd — 3,000 so'm\n• 13 slayd — 4,000 so'm\n• 16 slayd — 5,000 so'm\n• 20 slayd — 6,500 so'm\n• 23 slayd — 7,500 so'm\n• 30 slayd — 9,000 so'm\n\nTanlang:", parse_mode="HTML", reply_markup=slides_count_kb(data.get("count",15)))
    elif step=="design":
        await state.set_state(SlidesState.design)
        await msg.answer("🎨 <b>9/11 — Dizayn tanlang</b>\n\n📄 <b>Klassik</b> — Oddiy, toza, o'qituvchi uchun qulay\n💼 <b>Professional</b> — To'q fon, himoya uchun\n✨ <b>Premium</b> — Gradient + eng chiroylisi", parse_mode="HTML", reply_markup=design_kb(data.get("design","professional")))
    elif step=="style":
        await state.set_state(SlidesState.style)
        await msg.answer("🌈 <b>10/11 — Uslub (rang) tanlang</b>\n\nSlaydning asosiy rangini tanlang:", parse_mode="HTML", reply_markup=style_kb(data.get("style","toq_kok")))
    elif step=="lang":
        await state.set_state(SlidesState.lang)
        await msg.answer("🌐 <b>11/11 — Til tanlang</b>\n\nSlayd qaysi tilda bo'lsin?", parse_mode="HTML", reply_markup=lang_kb(data.get("lang","uz")))
    elif step=="summary":
        await state.set_state(SlidesState.summary)
        await show_summary(msg, state)
    elif step=="file_format":
        await state.set_state(SlidesState.file_format)
        await msg.answer("📄 <b>12/12 — Fayl turi</b>\n\nQaysi faylda chiqarsin?", parse_mode="HTML", reply_markup=file_format_kb(data.get("file_ext","pptx")))

async def show_summary(msg, state):
    data=await state.get_data()
    count=int(data.get("count",15)); price=SLIDE_PRICES.get(count,5000)
    # MUHIM: cb.message.from_user = BOT, shuning uchun state da saqlangan user_id ni ishlatamiz
    uid = int(data.get("user_id") or getattr(getattr(msg, "from_user", None), "id", 0) or 0)
    user=await get_user(uid)
    is_free = (not user["is_free_used"] and count<=10)
    if is_free: price=0
    await state.update_data(price=price, is_free=is_free)
    price_txt = "🎁 BEPUL (1-marta)" if is_free else f"{price:,} so'm"
    from bot.keyboards.slides_kb import DESIGNS, STYLES, LANGS
    txt=(f"🎉 <b>Buyurtmang deyarli tayyor, qoyil! 👏</b>\n\n"
         f"👤 Muallif: {data.get('author','-')}\n"
         f"🏛️ Universitet: {data.get('university','-')}\n"
         f"🎓 Fakultet: {data.get('faculty','-')}\n"
         f"👥 Guruh: {data.get('group','-')}\n"
         f"👨‍🏫 O'qituvchi: {data.get('teacher','-')}\n"
         f"📚 Fan: {data.get('fan','-')}\n"
         f"📝 Mavzu: {data.get('topic','-')}\n"
         f"🔢 Slaydlar: {count} ta\n"
         f"🎨 Dizayn: {DESIGNS.get(data.get('design','professional'),{}).get('name','-')}\n"
         f"🌈 Uslub: {STYLES.get(data.get('style','toq_kok'),{}).get('name','-')}\n"
         f"🌐 Til: {LANGS.get(data.get('lang','uz'),'-')}\n"
         f"💰 Narx: {price_txt}\n"
         f"💳 Balansingiz: {user['balance']:,} so'm")
    # back_kb dan farqli - summary_kb da To'lash bor
    await msg.answer(txt, parse_mode="HTML", reply_markup=summary_kb())
    await msg.answer("📄 Endi fayl turini tanlang:", reply_markup=file_format_kb(data.get("file_ext","pptx")))
    await state.update_data(step="file_format")


# FALLBACK - agar biror tugma yuqoridagi handlerlarga tushmasa, shu ushlaydi va logga yozadi
@router.callback_query((F.data.startswith("slides:count") | F.data.startswith("slides:design") | F.data.startswith("slides:style") | F.data.startswith("slides:lang")))
async def slides_fallback(cb: CallbackQuery, state: FSMContext):
    print(f"FALLBACK slides callback: {cb.data} | state={await state.get_state()}")
    data = cb.data
    # count_confirm
    if data.startswith("slides:count_confirm:"):
        count = int(data.split(":")[2]); await state.update_data(count=count); await go_step(cb.message, state, "design"); await cb.answer(); return
    if data.startswith("slides:count:"):
        count = int(data.split(":")[2]); await state.update_data(count=count); await cb.message.edit_reply_markup(reply_markup=slides_count_kb(count)); await cb.answer(f"{count} slayd tanlandi"); return
    if data.startswith("slides:design_confirm:"):
        await state.update_data(design=data.split(":")[2]); await go_step(cb.message, state, "style"); await cb.answer(); return
    if data.startswith("slides:design:"):
        await state.update_data(design=data.split(":")[2]); await cb.message.edit_reply_markup(reply_markup=design_kb(data.split(":")[2])); await cb.answer(); return
    if data.startswith("slides:style_confirm:"):
        await state.update_data(style=data.split(":")[2]); await go_step(cb.message, state, "lang"); await cb.answer(); return
    if data.startswith("slides:style:"):
        await state.update_data(style=data.split(":")[2]); await cb.message.edit_reply_markup(reply_markup=style_kb(data.split(":")[2])); await cb.answer(); return
    if data.startswith("slides:lang_confirm:"):
        await state.update_data(lang=data.split(":")[2]); await go_step(cb.message, state, "summary"); await cb.answer(); return
    if data.startswith("slides:lang:"):
        await state.update_data(lang=data.split(":")[2]); await cb.message.edit_reply_markup(reply_markup=lang_kb(data.split(":")[2])); await cb.answer(); return
    await cb.answer(f"Tugma ushlanmadi: {data}")


@router.message(F.text=="📊 Slayd Yaratish")
async def start_slides_msg(msg: Message, state: FSMContext):
    await state.clear(); await state.update_data(step="author", user_id=msg.from_user.id)
    await go_step(msg, state, "author")

@router.callback_query(F.data=="slides:restart")
async def restart(cb: CallbackQuery, state: FSMContext):
    await state.clear(); await state.update_data(user_id=cb.from_user.id); await go_step(cb.message, state, "author"); await cb.answer()

@router.callback_query(F.data=="slides:home")
async def home(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    from aiogram.types import ReplyKeyboardRemove as _RKR
    # Eski pastki tugmalarni o'chir — 1 marta yetarli, keyin yo'qoladi
    await cb.message.answer("👋 Qaytganingdan xursandman, jigar! 😊 Qani, davom etamiz! 🔥", reply_markup=_RKR())
    from bot.keyboards.main import back_to_menu_text as _bt
    try:
        _txt=_bt(cb.from_user.first_name or "jigar")
    except Exception:
        _txt="🏠 Bosh menyu — keraklisini tanla, jigar! ✨"
    await cb.message.answer(_txt, parse_mode="HTML", reply_markup=main_kb()); await cb.answer()

@router.callback_query(F.data=="slides:back")
async def back_handler(cb: CallbackQuery, state: FSMContext):
    data=await state.get_data(); cur=data.get("step","author")
    prev=HISTORY.get(cur,"author")
    if cur=="author":
        await home(cb, state); return
    await go_step(cb.message, state, prev); await cb.answer()

@router.message(SlidesState.author)
async def got_author(msg: Message, state: FSMContext):
    await state.update_data(author=msg.text.strip()); await go_step(msg, state, "university")
@router.message(SlidesState.university)
async def got_university(msg: Message, state: FSMContext):
    v=msg.text.strip(); await state.update_data(university="" if v=="-" else v); await go_step(msg, state, "faculty")
@router.message(SlidesState.faculty)
async def got_faculty(msg: Message, state: FSMContext):
    v=msg.text.strip(); await state.update_data(faculty="" if v=="-" else v); await go_step(msg, state, "group")
@router.message(SlidesState.group)
async def got_group(msg: Message, state: FSMContext):
    v=msg.text.strip(); await state.update_data(group="" if v=="-" else v); await go_step(msg, state, "teacher")
@router.message(SlidesState.teacher)
async def got_teacher(msg: Message, state: FSMContext):
    v=msg.text.strip(); await state.update_data(teacher="" if v=="-" else v); await go_step(msg, state, "fan")
@router.message(SlidesState.fan)
async def got_fan(msg: Message, state: FSMContext):
    await state.update_data(fan=msg.text.strip()); await go_step(msg, state, "topic")
@router.message(SlidesState.topic)
async def got_topic(msg: Message, state: FSMContext):
    await state.update_data(topic=msg.text.strip())
    await msg.answer(f"✅ Mavzu qabul qilindi: <b>{msg.text.strip()}</b>", parse_mode="HTML")
    await go_step(msg, state, "count")

@router.callback_query(F.data.startswith("slides:count:"))
async def choose_count(cb: CallbackQuery, state: FSMContext):
    # slides:count:15 yoki slides:count_confirm:15
    parts=cb.data.split(":")
    if parts[1]=="count_confirm":
        count=int(parts[2]); await state.update_data(count=count); await go_step(cb.message, state, "design"); await cb.answer(); return
    count=int(parts[2]); await state.update_data(count=count)
    # Grid ni yangilash - tanlangan yashil bo'lib turadi
    await cb.message.edit_reply_markup(reply_markup=slides_count_kb(count)); await cb.answer(f"{count} slayd tanlandi")

@router.callback_query(F.data.startswith("slides:design:"))
async def choose_design(cb: CallbackQuery, state: FSMContext):
    parts=cb.data.split(":")
    if parts[1]=="design_confirm":
        await state.update_data(design=parts[2]); await go_step(cb.message, state, "style"); await cb.answer(); return
    await state.update_data(design=parts[2]); await cb.message.edit_reply_markup(reply_markup=design_kb(parts[2])); await cb.answer()

@router.callback_query(F.data.startswith("slides:style:"))
async def choose_style(cb: CallbackQuery, state: FSMContext):
    parts=cb.data.split(":")
    if parts[1]=="style_confirm":
        await state.update_data(style=parts[2]); await go_step(cb.message, state, "lang"); await cb.answer(); return
    await state.update_data(style=parts[2]); await cb.message.edit_reply_markup(reply_markup=style_kb(parts[2])); await cb.answer()

@router.callback_query(F.data.startswith("slides:lang:"))
async def choose_lang(cb: CallbackQuery, state: FSMContext):
    parts=cb.data.split(":")
    if parts[1]=="lang_confirm":
        await state.update_data(lang=parts[2]); await go_step(cb.message, state, "summary"); await cb.answer(); return
    await state.update_data(lang=parts[2]); await cb.message.edit_reply_markup(reply_markup=lang_kb(parts[2])); await cb.answer()

@router.callback_query(F.data.startswith("slides:file:"))
async def choose_file_format(cb: CallbackQuery, state: FSMContext):
    ext = cb.data.split(":")[2]
    if ext not in ("pptx", "pdf"):
        await cb.answer("Noto'g'ri fayl turi"); return
    await state.update_data(file_ext=ext)
    await cb.message.edit_reply_markup(reply_markup=file_format_kb(ext))
    await cb.answer(f"{ext.upper()} tanlandi")

@router.callback_query(F.data=="slides:edit")
async def edit_menu(cb: CallbackQuery):
    await cb.message.answer("✏️ Nimani o'zgartirmoqchisiz?", reply_markup=edit_kb()); await cb.answer()
@router.callback_query(F.data=="slides:edit:topic")
async def edit_topic(cb: CallbackQuery, state: FSMContext):
    await go_step(cb.message, state, "topic"); await cb.answer()
@router.callback_query(F.data=="slides:edit:count")
async def edit_count(cb: CallbackQuery, state: FSMContext):
    await go_step(cb.message, state, "count"); await cb.answer()
@router.callback_query(F.data=="slides:edit:design")
async def edit_design(cb: CallbackQuery, state: FSMContext):
    await go_step(cb.message, state, "design"); await cb.answer()
@router.callback_query(F.data=="slides:edit:lang")
async def edit_lang(cb: CallbackQuery, state: FSMContext):
    await go_step(cb.message, state, "lang"); await cb.answer()
@router.callback_query(F.data=="slides:back_to_summary")
async def back_summary(cb: CallbackQuery, state: FSMContext):
    await show_summary(cb.message, state); await cb.answer()

@router.callback_query(F.data=="slides:pay")
async def pay_slides(cb: CallbackQuery, state: FSMContext):
    data=await state.get_data(); user=await get_user(cb.from_user.id)
    price=int(data.get("price",0)); is_free=data.get("is_free",False); count=int(data.get("count",15))
    file_ext = data.get("file_ext","pptx")
    if file_ext not in ("pptx","pdf"):
        file_ext = "pptx"
    if not is_free and user["balance"] < price:
        from bot.keyboards.main import insufficient_kb
        await cb.message.answer(f"❌ Balans yetarli emas!\n\nKerak: {price:,} so'm\nBalansingiz: {user['balance']:,} so'm\nYetishmayapti: {price-user['balance']:,} so'm", reply_markup=insufficient_kb()); await cb.answer(); return
    if is_free: await update_user(cb.from_user.id, is_free_used=1)
    else: await update_user(cb.from_user.id, balance=user["balance"]-price)
    await cb.message.answer("⏳ Zo'r ish qilyapsan! 🔥\n\nSlayding tayyorlanmoqda... Dizayn chizilmoqda, 30-90 soniya kuting ⏳\n\nKursdoshlaring ham ko'rib havas qiladi, ishon! 😎"); await cb.answer()
    try:
        author = (data.get("author") or cb.from_user.full_name or "Talaba").strip()
        topic = (data.get("topic") or "Slayd").strip()
        # order — generate() ga: author/topic dan fayl nomi yasaladi
        order = {"author": author, "topic": topic, "title": topic,
                 "university": data.get("university",""), "faculty": data.get("faculty",""),
                 "group": data.get("group",""), "teacher": data.get("teacher",""),
                 "fan": data.get("fan",""), "count": count,
                 "design": data.get("design","professional"), "style": data.get("style","toq_kok"),
                 "lang": data.get("lang","uz")}
        lang = data.get("lang","uz")
        # 1-bosqich: kontent (Structured Outputs) — sxema zaxira renderer kalitlariga mos
        schema = {"type":"object","properties":{
            "title":{"type":"string"},"subtitle":{"type":"string"},"author":{"type":"string"},
            "slides":{"type":"array","items":{"type":"object","properties":{
                "title":{"type":"string"},"subtitle":{"type":"string"},
                "bullets":{"type":"array","items":{"type":"string"}},
                "cards":{"type":"array","items":{"type":"object","properties":{
                    "head":{"type":"string"},"body":{"type":"string"}},"required":["head","body"]}},
                "formula":{"type":"string"},
                "rows":{"type":"array","items":{"type":"array","items":{"type":"string"}}}},
                "required":["title","bullets"]}},
            "sources":{"type":"array","items":{"type":"string"}}},
            "required":["title","slides","sources"]}
        content_system = (
            "Sen rasmiy universitet taqdimotlari uchun kontent yozasan. "
            "Hech qanday AI brendi, 'Nexlide', emoji yozma. "
            "Bo'sh qavs [], bo'sh karta yozma. Har bir slayd to'liq, batafsil, tartibli bo'lsin. "
            "Faktlarni o'ylab topma — faqat umumiy qabul qilingan rasmiy bilimlarni yoz. "
            "Javob faqat sxemaga mos JSON bo'lsin. NAMUNA USLUBI: har bir kontent slaydida kamida 1 ta karta (head+body), kerakli joyda formula (masalan Aktiv = Passiv) va kerakli joyda jadval (rows) ber. Faqat bullet bilan to'ldirma."
        )
        content_user = (
            f"Mavzu: {topic}\nFan: {data.get('fan','')}\nMuallif: {author}\n"
            f"Universitet: {data.get('university','')}\nFakultet: {data.get('faculty','')}\n"
            f"Guruh: {data.get('group','')}\nO'qituvchi: {data.get('teacher','')}\n"
            f"Til: {lang}\nSlayd soni: {count} (titul + reja + kontent + manbalar, jami {count} ta)\n"
            f"Dizayn: {data.get('design','professional')}, Uslub/rang: {data.get('style','toq_kok')}\n"
            f"Titul slaydga muallif/universitet/fakultet/guruh/o'qituvchi chiqsin. "
            f"Oxirgi slayd — Foydalanilgan adabiyotlar (kamida 4 ta rasmiy manba)."
        )
        # 2-bosqich: Skills — chiroyli fayl yasaydi
        skill_id = "pptx" if file_ext=="pptx" else "pdf"
        skills_system = (
            "Professional universitet taqdimoti yasang. 16:9, 90 graduslik o'tkir burchaklar, "
            "to'q ko'k #17365D + aksent #A9C4DF. Hech qanday AI brendi, emoji yozma. "
            "Vizual QA qilma: slaydlarni rasmga aylantirma, rasm ko'rma; faqat validate.py bilan tekshir. "
            "Kodnu bir marta yoz va ishga tushir. Natijada faqat bitta fayl qoldir."
        )
        skills_user = (
            f"Quyidagi JSON dan {count} ta slaydli taqdimot yasang. "
            f"Til: {lang}. Fayl nomi muhim emas — bot o'zi nomlaydi.\n"
            f"Kontent JSON shu funksiya chaqiruvidan oldin tayyorlangan va generate() ichida uzatiladi."
        )
        print(f"PAY DATA: author={author} topic={topic} fan={data.get('fan')} count={count} file_ext={file_ext}")
        _bytes, _name = await claude_generate(order, content_system, content_user, schema, skills_system, skills_user, skill_id, file_ext)
        from aiogram.types import BufferedInputFile as _BIF2
        _doc = _BIF2(_bytes, filename=_name)
        await add_order(cb.from_user.id, "slides", topic, count, price)
        pay_txt = "🎁 BEPUL" if is_free else f"{price:,} so'm yechildi"
        await cb.message.answer_document(_doc, caption=f"🎉 Voy, zo'r chiqdi, jigar! 👏🔥\n\n📝 {topic}\n🔢 {count} ta slayd\n🎨 {data.get('design')} / {data.get('style')}\n📄 Fayl: {file_ext.upper()}\n{pay_txt}\n\n💡 Kursdoshlaringga ham ulashib qo'y! 😊\n\nYana yasamoqchimisiz? /start ni bosing ✨", reply_markup=after_done_kb())
        await state.clear()
        return
    except Exception as e:
        if not is_free: await update_user(cb.from_user.id, balance=user["balance"])
        import traceback as _tb; print(f"Slayd xatosi: {e}"); _tb.print_exc()
        await cb.message.answer(f"😔 Uzr jigar, faylni yuborishda kichik xatolik bo'ldi, lekin xavotir olma! 💛\n\nXato: {str(e)[:200]}\n\nPul qaytarildi, qayta urinib ko'r — bu safar albatta chiqadi! ✨", reply_markup=retry_kb()); await state.clear()

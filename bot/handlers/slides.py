from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from bot.keyboards.slides_kb import *
from bot.keyboards.main import main_kb
from bot.database.db import get_user, update_user, add_order
from bot.services.ai_service import make_slides_content, make_text
from bot.services.pptx_service import build_pptx
from bot.config import settings
import os
router=Router()
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
def retry_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text='🔄 Qayta urinish — yana yasash', callback_data='slides:restart')], [InlineKeyboardButton(text='🏠 Bosh menyu', callback_data='slides:home')], [InlineKeyboardButton(text='💬 Yordam / Admin bilan bog\'lanish', callback_data='slides:home')]])
class SlidesState(StatesGroup):
    author=State(); university=State(); faculty=State(); group=State(); teacher=State(); fan=State(); topic=State(); count=State(); design=State(); style=State(); lang=State(); summary=State()
# Tarix stack - Orqaga bosganda oldingi qadamga qaytish uchun
HISTORY = {"author":"start","university":"author","faculty":"university","group":"faculty","teacher":"group","fan":"teacher","topic":"fan","count":"topic","design":"count","style":"design","lang":"style","summary":"lang"}
STEP_TEXT = {"author":"1/11 Muallif","university":"2/11 Universitet","faculty":"3/11 Fakultet / Yo'nalish","group":"4/11 Guruh","teacher":"5/11 O'qituvchi","fan":"6/11 Fan","topic":"7/11 Mavzu","count":"8/11 Slayd soni","design":"9/11 Dizayn","style":"10/11 Uslub","lang":"11/11 Til"}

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
        await msg.answer("📚 <b>2/7 — Fan nomi</b>\n\nQaysi fandan tayyorlaymiz?\n<i>Misol: Matematika, Tarix, Biologiya</i>", parse_mode="HTML", reply_markup=back_kb())
    elif step=="topic":
        await state.set_state(SlidesState.topic)
        await msg.answer("📝 <b>3/7 — Mavzu</b>\n\nMavzuni yozing:\n<i>Misol: Algebra — Kvadrat tenglamalar</i>", parse_mode="HTML", reply_markup=back_kb())
    elif step=="count":
        await state.set_state(SlidesState.count)
        await msg.answer("🔢 <b>4/7 — Nechta slayd kerak?</b>\n\nNarxlar:\n• 10 slayd — 3,000 so'm\n• 13 slayd — 4,000 so'm\n• 16 slayd — 5,000 so'm\n• 20 slayd — 6,500 so'm\n• 23 slayd — 7,500 so'm\n• 30 slayd — 9,000 so'm\n\nTanlang:", parse_mode="HTML", reply_markup=slides_count_kb(data.get("count",15)))
    elif step=="design":
        await state.set_state(SlidesState.design)
        await msg.answer("🎨 <b>5/7 — Dizayn tanlang</b>\n\n📄 <b>Klassik</b> — Oddiy, toza, o'qituvchi uchun qulay\n💼 <b>Professional</b> — To'q fon, himoya uchun\n✨ <b>Premium</b> — Gradient + eng chiroylisi", parse_mode="HTML", reply_markup=design_kb(data.get("design","professional")))
    elif step=="style":
        await state.set_state(SlidesState.style)
        await msg.answer("🌈 <b>6/7 — Uslub (rang) tanlang</b>\n\nSlaydning asosiy rangini tanlang:", parse_mode="HTML", reply_markup=style_kb(data.get("style","toq_kok")))
    elif step=="lang":
        await state.set_state(SlidesState.lang)
        await msg.answer("🌐 <b>7/7 — Til tanlang</b>\n\nSlayd qaysi tilda bo'lsin?", parse_mode="HTML", reply_markup=lang_kb(data.get("lang","uz")))
    elif step=="summary":
        await state.set_state(SlidesState.summary)
        await show_summary(msg, state)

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
    if not is_free and user["balance"] < price:
        from bot.keyboards.main import insufficient_kb
        await cb.message.answer(f"❌ Balans yetarli emas!\n\nKerak: {price:,} so'm\nBalansingiz: {user['balance']:,} so'm\nYetishmayapti: {price-user['balance']:,} so'm", reply_markup=insufficient_kb()); await cb.answer(); return
    if is_free: await update_user(cb.from_user.id, is_free_used=1)
    else: await update_user(cb.from_user.id, balance=user["balance"]-price)
    await cb.message.answer("⏳ Zo'r ish qilyapsan! 🔥\n\nSlayding tayyorlanmoqda... Dizayn chizilmoqda, 30-60 soniya kuting ⏳\n\nKursdoshlaring ham ko'rib havas qiladi, ishon! 😎"); await cb.answer()
    try:
        # AI ga to'liq ma'lumot bilan so'rov
        ai_data={"topic":data.get("topic",""),"pages":count,"grade":data.get("fan",""),"fan":data.get("fan",""),"lang":data.get("lang","uz"),"author":data.get("author",""),"university":data.get("university",""),"faculty":data.get("faculty",""),"group":data.get("group",""),"teacher":data.get("teacher",""),"design_level":data.get("design","professional"),"color_style":data.get("style","toq_kok"),"education_level":"Universitet talabasi","additional_requirements":"Rasmiy format, batafsil va tartibli, namuna videodagidek"}
        print(f"PAY DATA: author={data.get('author')} topic={data.get('topic')} fan={data.get('fan')} count={count}")
        if not data.get("author"): await state.update_data(author=cb.from_user.full_name or "Talaba")
        if not data.get("topic"): await state.update_data(topic="Slayd")
        data=await state.get_data()
        # YANGI YO'L: Claude Skills — Claude O'ZI .pptx yasaydi (eng zo'r sifat)
        _order = {"topic": data.get("topic",""), "fan": data.get("fan",""), "author": data.get("author",""), "university": data.get("university",""), "faculty": data.get("faculty",""), "group": data.get("group",""), "teacher": data.get("teacher",""), "count": count, "design": data.get("design","professional"), "style": data.get("style","toq_kok"), "lang": data.get("lang","uz")}
        import re as _re2
        _safe_author=_re2.sub(r"[^A-Za-z0-9_\- ]","",data.get("author","Talaba")).strip().replace(" ","_") or "Talaba"
        _safe_topic=_re2.sub(r"[^A-Za-z0-9_\- ]","",data.get("topic","Slayd")).strip().replace(" ","_") or "Slayd"
        _filename=f"{_safe_author}_{_safe_topic}.pptx"
        try:
            from bot.services.claude_docs import generate_slides_pptx
            print("SKILLS YO'LI: Claude .pptx yasayapti (1-3 daqiqa)...")
            _bytes, _name = await generate_slides_pptx(_order)
            from aiogram.types import BufferedInputFile as _BIF2
            _doc = _BIF2(_bytes, filename=_name or _filename)
            await add_order(cb.from_user.id, "slides", data.get("topic",""), count, price)
            pay_txt = "🎁 BEPUL" if is_free else f"{price:,} so'm yechildi"
            await cb.message.answer_document(_doc, caption=f"🎉 Voy, zo'r chiqdi, jigar! 👏🔥\n\n📝 {data.get('topic')}\n🔢 {count} ta slayd\n🎨 {data.get('design')} / {data.get('style')}\n{pay_txt}\n\n💡 Kursdoshlaringga ham ulashib qo'y! 😊\n\nYana yasamoqchimisiz? /start ni bosing ✨", reply_markup=after_done_kb())
            await state.clear()
            return
        except Exception as _skills_err:
            print(f"SKILLS XATOSI, eski JSON usulga o'tamiz: {_skills_err}")
            # Eski usulga tushamiz — quyidagi kod ishlaydi
        slides_data=await make_slides_content(ai_data)
        import re as _re
        import re as _re2
        _safe_author=_re2.sub(r"[^A-Za-z0-9_\- ]","",data.get("author","Talaba")).strip().replace(" ","_") or "Talaba"
        _safe_topic=_re2.sub(r"[^A-Za-z0-9_\- ]","",data.get("topic","Slayd")).strip().replace(" ","_") or "Slayd"
        path=f"output/{_safe_author}_{_safe_topic}.pptx"
        meta={"university":data.get("university",""),"faculty":data.get("faculty",""),"group":data.get("group",""),"teacher":data.get("teacher",""),"design_level":data.get("design","professional"),"color_style":data.get("style","toq_kok"),"education_level":"Universitet talabasi","additional_requirements":"Rasmiy format, batafsil va tartibli, namuna videodagidek"}
        build_pptx(data.get("topic","Slayd"), data.get("author",""), data.get("fan",""), slides_data, data.get("style","toq_kok"), data.get("design","professional"), path, meta=meta)
        # FIX: Fayl borligini tekshir — FSInputFile yo'l xatosida [Errno 2] berardi, shuning uchun bayt sifatida yuboramiz
        import os as _os
        _abs = _os.path.abspath(path)
        print(f"PPTX TEKSHIRUV: path={_abs} exists={_os.path.exists(_abs)} size={_os.path.getsize(_abs) if _os.path.exists(_abs) else 0}")
        if not _os.path.exists(_abs) or _os.path.getsize(_abs) == 0:
            raise RuntimeError(f"PPTX fayl yaratilmadi: {_abs}")
        _data = open(_abs, "rb").read()
        from aiogram.types import BufferedInputFile as _BIF
        _doc = _BIF(_data, filename=f"{_safe_author}_{_safe_topic}.pptx")
        await add_order(cb.from_user.id, "slides", data.get("topic",""), count, price)
        pay_txt = "🎁 BEPUL" if is_free else f"{price:,} so'm yechildi"
        txt = pay_txt
        await cb.message.answer_document(_doc, caption=f"🎉 Voy, zo'r chiqdi, jigar! 👏🔥\n\n📝 {data.get('topic')}\n🔢 {count} ta slayd\n🎨 {data.get('design')} / {data.get('style')}\n{txt}\n\n💡 Kursdoshlaringga ham ulashib qo'y — ular ham xursand bo'lishadi! 😊\n\nYana yasamoqchimisiz? /start ni bosing ✨", reply_markup=after_done_kb())
        await state.clear()
        try: os.remove(path)
        except: pass
    except Exception as e:
        if not is_free: await update_user(cb.from_user.id, balance=user["balance"])
        import traceback as _tb; print(f"Slayd xatosi: {e}"); _tb.print_exc()
        await cb.message.answer(f"😔 Uzr jigar, faylni yuborishda kichik xatolik bo'ldi, lekin xavotir olma! 💛\n\nXato: {str(e)[:200]}\n\nPul qaytarildi, qayta urinib ko'r — bu safar albatta chiqadi! ✨", reply_markup=retry_kb()); await state.clear()

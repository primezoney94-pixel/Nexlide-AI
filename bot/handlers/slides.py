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
class SlidesState(StatesGroup):
    author=State(); fan=State(); topic=State(); count=State(); design=State(); style=State(); lang=State(); summary=State()
# Tarix stack - Orqaga bosganda oldingi qadamga qaytish uchun
HISTORY = {"author":"start","fan":"author","topic":"fan","count":"topic","design":"count","style":"design","lang":"style","summary":"lang"}
STEP_TEXT = {"author":"1/7️⃣ Muallif","fan":"2/7️⃣ Fan","topic":"3/7️⃣ Mavzu","count":"4/7️⃣ Slayd soni","design":"5/7️⃣ Dizayn","style":"6/7️⃣ Uslub","lang":"7/7️⃣ Til"}

async def go_step(msg, state, step):
    await state.update_data(step=step)
    data=await state.get_data()
    if step=="author":
        await state.set_state(SlidesState.author)
        await msg.answer("👤 <b>1/7 — Muallif</b>\n\nIsm-familiyangizni yozing:\n<i>Misol: Ibrohim Norbutayev</i>", parse_mode="HTML", reply_markup=back_kb("slides:home"))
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
    txt=(f"📋 <b>Buyurtma tayyor!</b>\n\n"
         f"👤 Muallif: {data.get('author','-')}\n"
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
    await state.clear(); await cb.message.answer("Bosh menyu:", reply_markup=main_kb()); await cb.answer()

@router.callback_query(F.data=="slides:back")
async def back_handler(cb: CallbackQuery, state: FSMContext):
    data=await state.get_data(); cur=data.get("step","author")
    prev=HISTORY.get(cur,"author")
    if cur=="author":
        await home(cb, state); return
    await go_step(cb.message, state, prev); await cb.answer()

@router.message(SlidesState.author)
async def got_author(msg: Message, state: FSMContext):
    await state.update_data(author=msg.text.strip()); await go_step(msg, state, "fan")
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
    await cb.message.answer("⏳ Slayd tayyorlanmoqda...\nDizayn chizilmoqda, 30-60 soniya kuting ⏳"); await cb.answer()
    try:
        # AI ga to'liq ma'lumot bilan so'rov
        ai_data={"topic":data.get("topic",""),"pages":count,"grade":data.get("fan",""),"lang":data.get("lang","uz")}
        slides_data=await make_slides_content(ai_data)
        path=f"output/slayd_{cb.from_user.id}.pptx"
        build_pptx(data.get("topic","Slayd"), data.get("author",""), data.get("fan",""), slides_data, data.get("style","toq_kok"), data.get("design","professional"), path)
        await add_order(cb.from_user.id, "slides", data.get("topic",""), count, price)
        pay_txt = "🎁 BEPUL" if is_free else f"{price:,} so'm yechildi"
        txt = pay_txt
        await cb.message.answer_document(FSInputFile(path), caption=f"✅ Slayd tayyor!\n\n📝 {data.get('topic')}\n🔢 {count} ta slayd\n🎨 {data.get('design')} / {data.get('style')}\n{txt}\n\nYoqmadimi? /start bilan qayta yarating.", reply_markup=after_done_kb())
        await state.clear()
        try: os.remove(path)
        except: pass
    except Exception as e:
        if not is_free: await update_user(cb.from_user.id, balance=user["balance"])
        print(f"Slayd xatosi: {e}")
        await cb.message.answer(f"❌ Xato bo'ldi: {str(e)[:300]}\n\nPul qaytarildi. Qayta urinib ko'ring.", reply_markup=main_kb()); await state.clear()

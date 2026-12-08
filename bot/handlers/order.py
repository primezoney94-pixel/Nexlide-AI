from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from bot.services_config import SERVICES
from bot.config import price_for, price_text
from bot.database.db import get_user, update_user, add_order
from bot.services.ai_service import make_slides_content, make_text
from bot.services.pptx_service import build_pptx
from bot.services.docx_service import build_docx
from bot.keyboards.main import main_kb, pages_kb, confirm_kb, insufficient_kb, back_kb
import os
router=Router()
class OrderState(StatesGroup):
    waiting_answer=State(); waiting_pages=State(); waiting_confirm=State()

@router.callback_query(F.data=="back_to_menu")
async def back_menu(cb: CallbackQuery, state: FSMContext):
    await state.clear(); await cb.message.answer("Bosh menyu:", reply_markup=main_kb()); await cb.answer()

@router.callback_query(F.data.startswith("svc:"))
async def choose(cb: CallbackQuery, state: FSMContext):
    svc=cb.data.split(":")[1]; cfg=SERVICES[svc]
    await state.update_data(service=svc, step=0)
    # Narxlar - umumiy bitta jadval bo'lib chiqadi
    await cb.message.answer(f"{cfg['title']}\n\n{cfg['desc']}\n\n💰 Narxlar:\n{price_text(svc)}\n\n👇 Endi savollarga javob bering:")
    await ask_step(cb.message, state); await cb.answer()

async def ask_step(msg, state):
    data=await state.get_data(); svc=data["service"]; step=data.get("step",0); cfg=SERVICES[svc]
    if step>=len(cfg["steps"]):
        await msg.answer("Necha bet kerak? Tanlang:", reply_markup=pages_kb(svc)); await state.set_state(OrderState.waiting_pages); return
    q,field,ph=cfg["steps"][step]
    await msg.answer(f"{step+1}/{len(cfg['steps'])}️⃣ {q}\n<i>Misol: {ph}</i>", parse_mode="HTML")
    await state.set_state(OrderState.waiting_answer)

@router.message(OrderState.waiting_answer)
async def got_answer(msg: Message, state: FSMContext):
    data=await state.get_data(); svc=data["service"]; step=data.get("step",0); cfg=SERVICES[svc]
    _,field,_=cfg["steps"][step]
    await state.update_data(**{field:msg.text, "step":step+1})
    await ask_step(msg, state)

@router.callback_query(F.data.startswith("pages:"))
async def got_pages(cb: CallbackQuery, state: FSMContext):
    _,svc,pages=cb.data.split(":"); pages=int(pages); data=await state.get_data()
    price=price_for(svc,pages)
    # Bepul tekshirish
    user=await get_user(cb.from_user.id)
    is_free = (svc=="slides" and not user["is_free_used"] and pages<=5)
    if is_free: price=0
    await state.update_data(pages=pages, price=price, is_free=is_free)
    # Buyurtma xulosasi
    cfg=SERVICES[svc]; lines=[f"📋 <b>Buyurtma tasdiqi</b>",f"Xizmat: {cfg['title']}"]
    for q,field,_ in cfg["steps"]:
        lines.append(f"{q.replace(':','')}: {data.get(field,'-')}")
    lines.append(f"Hajm: {pages} bet")
    price_txt = "🎁 BEPUL" if is_free else f"{price:,} so'm"
    lines.append(f"Narx: {price_txt}")
    lines.append(f"Balansingiz: {user['balance']:,} so'm")
    await cb.message.answer("\n".join(lines), parse_mode="HTML", reply_markup=confirm_kb())
    await state.set_state(OrderState.waiting_confirm); await cb.answer()

@router.callback_query(F.data=="cancel_order")
async def cancel_order(cb: CallbackQuery, state: FSMContext):
    await state.clear(); await cb.message.answer("Bekor qilindi.", reply_markup=main_kb()); await cb.answer()

@router.callback_query(F.data=="confirm_order")
async def confirm_order(cb: CallbackQuery, state: FSMContext):
    data=await state.get_data()
    if "service" not in data: await cb.answer("Buyurtma topilmadi, qayta boshlang"); return
    svc=data["service"]; pages=int(data.get("pages",5)); price=int(data.get("price",0)); is_free=data.get("is_free",False)
    user=await get_user(cb.from_user.id)
    if user["is_blocked"]: await cb.message.answer("Bloklangansiz."); return
    # Balans tekshiruvi - yetmasa tugmalar bilan
    if not is_free and user["balance"] < price:
        await cb.message.answer(f"❌ Balans yetarli emas!\n\nKerak: {price:,} so'm\nBalansingiz: {user['balance']:,} so'm\nYetishmayapti: {price-user['balance']:,} so'm\n\nBalansni to'ldirib qayta urinib ko'ring.", reply_markup=insufficient_kb())
        await cb.answer(); return
    if is_free: await update_user(cb.from_user.id, is_free_used=1)
    else: await update_user(cb.from_user.id, balance=user["balance"]-price)
    await cb.message.answer("⏳ Tayyorlanmoqda, biroz kuting... (Claude ishlayapti, 30-60 soniya)")
    await cb.answer()
    try:
        if svc=="slides":
            slides_data=await make_slides_content(data); path=f"output/slayd_{cb.from_user.id}.pptx"; build_pptx(data.get("topic","Slayd"),slides_data,path)
            await add_order(cb.from_user.id,svc,data.get("topic",""),pages,price)
            txt="🎁 BEPUL xizmat ishlatildi!" if is_free else f"💰 {price:,} so'm yechildi."
            await cb.message.answer_document(FSInputFile(path), caption=f"✅ Slayd tayyor!\nMavzu: {data.get('topic')}\nBet: {pages}\n{txt}", reply_markup=main_kb())
        else:
            text=await make_text(svc,data); title=data.get("topic") or data.get("full_name") or SERVICES[svc]["title"]
            path=f"output/{svc}_{cb.from_user.id}.docx"; build_docx(f"{title} - {SERVICES[svc]['title']}", text, path)
            await add_order(cb.from_user.id,svc,str(title),pages,price)
            pay_txt = "BEPUL" if is_free else f"{price:,} so'm yechildi."
            await cb.message.answer_document(FSInputFile(path), caption=f"✅ {SERVICES[svc]['title']} tayyor!\n💰 {pay_txt}", reply_markup=main_kb())
        await state.clear()
        try: os.remove(path)
        except: pass
    except Exception as e:
        # Pulni qaytarish - xizmat tayyorlanmasa pul yechilmaydi
        if not is_free: await update_user(cb.from_user.id, balance=user["balance"])
        print(f"Generatsiya xatosi: {e}")
        await cb.message.answer(f"❌ Xizmatni tayyorlashda xato bo'ldi: {str(e)[:300]}\n\nPul yechilmadi / qaytarildi. .env da CLAUDE_API_KEY to'g'ri yozilganini tekshiring va qayta urinib ko'ring.", reply_markup=main_kb())
        await state.clear()
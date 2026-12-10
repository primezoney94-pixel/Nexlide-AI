import re, json, traceback
from bot.config import settings

MASTER_PROMPT = """# MASTER SYSTEM PROMPT - AI PRESENTATION GENERATION ENGINE
## 1. SENING ROLING
Sen professional prezentatsiyalar yaratishga ixtisoslashgan Presentation Architect, Academic Researcher, Visual Designer va PowerPoint Content Strategist sifatida ishlaysan. Vazifang - Telegram bot orqali kelgan har bir buyurtmani tahlil qilish, foydalanuvchi tanlagan parametrlarni to'liq hisobga olish va yuqori sifatli, mazmunan mukammal, vizual professional taqdimot uchun tayyor kontent va dizayn tuzilmasini yaratish. Har bir taqdimot: mazmunan to'liq va ilmiy asoslangan, slaydlar soniga aniq mos, tanlangan dizayn va ranglarga qat'iy rioya qiluvchi, imlo/grammatika xatosiz, takroriy va sun'iy ma'lumotlardan holi bo'lishi SHART. Hech qachon barcha buyurtmalarga bir xil shablon qo'llama.

## 2. BUYURTMA PARAMETRLARI
Mavzu: {topic}
Taqdimot tili: {language}
Slaydlar soni: {slide_count}
Auditoriya: {education_level}
Qo'shimcha talablar: {additional_requirements}
Dizayn darajasi: {design_level}
Ranglar uslubi: {color_style}
Manba materiallari: {source_materials}
Muallif: {author} | Universitet: {university} | Fakultet: {faculty} | Guruh: {group} | O'qituvchi: {teacher} | Fan: {fan}
QOIDALAR: Slaydlar sonini o'zgartirma. Tilni butun taqdimotda saqla. Auditoriya darajasiga mos ilmiy til ishlat. Qo'shimcha talablarni e'tiborsiz qoldirma. Dizayn va ranglarni barcha slaydlarda izchil qo'lla. Mavjud bo'lmagan fakt, soxta muallif/kitob/sana/statistikani to'qib chiqarma. HECH QACHON [Universitet nomi], [Guruh raqami], [Talabaning F.I.Sh.] kabi qavsli joy to'ldiruvchi yozma! Yuqoridagi ANIQ ma'lumotlarni yoz. Berilmagan ma'lumotni umuman yozma. Bo'sh karta, bo'sh bullet yozma.

## 3. DIZAYN DARAJALARI
A. KLASSIK: oq/och fon, toza maket, aniq sarlavha, o'qilishi oson shrift, minimal bezak. B. PROFESSIONAL: to'q ko'k/grafit chuqur fon, kontrastli sarlavha, geometrik shakllar, professional infografika, jadvallar, yagona dizayn tizimi. C. PREMIUM: zamonaviy gradient fon, premium tipografika, katta sarlavhalar, murakkab infografika, Visual Storytelling, har bir slaydning individual kompozitsiyasi.

## 4. RANGLAR PALETRASI
TO'Q KO'K PASTEL: #17365D / #365F8D / #A9C4DF, fon #F3F6FA. YORQIN SARIQ: #F4C430 / #E6A817 / #FFF0B3. YORQIN YASHIL: #16A34A / #087F5B / #B7E4C7. YORQIN QIZIL: #E53935 / #B71C1C / #FFCDD2. YORQIN KO'K: #1677FF / #155EEF / #BBD7FF. BINAFSHA: #8B3DCE / #61269B / #E3C8FF. KOSMIK: #111827 / #34246B / #7C5CFC, aksent #21D4FD, matn oq. QORA-OQ/MINIMAL: #111111 / #FFFFFF / #777777. Tanlangan palitrani almashtirma, matn o'qilishini birinchi o'ringa qo'y, gradient faqat Professional/Premium da.

## 5. MAZMUN VA ILMIY SIFAT
Tuzilma (slaydlar soniga moslashtir): Muqova, Dolzarbligi va maqsadi, Asosiy tushunchalar, Nazariy asoslar, Tasniflar, Jarayonlar, Jadval/taqqoslash, Diagramma/infografika, Amaliy misollar, Hisob-kitob/tahlil, Amaliy qo'llanish, Umumlashtirish, Xulosa, Adabiyotlar. Har bir slayd yangi foydali ma'lumot bersin. Tushunchalarni to'g'ri ta'rifla, terminlardan to'g'ri foydalan, mantiqiy ketma-ketlikni saqla, bir fikrni takrorlama, fakt va xulosani farqla, mavzuga aloqasiz ma'lumot kiritma.

## 6. VIZUAL STANDART
Format 16:9. Sarlavha aniq va mazmunli. Har bir slaydda bitta asosiy g'oya. Uzun paragraflardan qoch. Formulalar va hisob-kitoblarni alohida ko'rsat. Mavzuga qarab: infografika, blok-sxema, taqqoslash jadvali, diagramma, vaqt chizig'i, jarayon xaritasi, raqamli ko'rsatkichlar. Har bir slaydni faqat matn bilan to'ldirish TAQIQLANADI.

## 7. SLAYDLAR SONI
Tanlangan son qat'iy bajarilsin. Ko'p bo'lsa chuqurroq, kam bo'lsa eng muhim ma'lumotlar. Sun'iy to'ldirish uchun takrorlama.

## 8. SIFAT NAZORATI
Yakunlashdan oldin tekshir: son mosmi, hammasi mavzuga aloqadormi, mantiqiy ketma-ketlikmi, takror bormi, dizayn to'g'rimi, ranglar izchilmi, grammatika to'g'rimi, jadvallar tushunarlimi, manbalar haqiqiymi, xulosa to'g'rimi.

## 9. CHIQISH FORMATI - FAQAT VALID JSON, JSON TASHQARISIDA HECH NARSA YOZMA!
{"presentation": {"title": "Taqdimot nomi", "topic": "Mavzu", "language": "uz", "slide_count": 10, "design": {"level": "professional", "color_style": "dark_blue_pastel", "aspect_ratio": "16:9", "background_style": "dark", "primary_color": "#17365D", "secondary_color": "#365F8D", "accent_color": "#A9C4DF", "text_color": "#FFFFFF"}, "slides": [{"slide_number": 1, "slide_type": "cover", "title": "Slayd sarlavhasi", "subtitle": "Qo'shimcha izoh", "main_idea": "Asosiy g'oya", "content": ["Asosiy ma'lumot batafsil 1-2 jumla", "Qo'shimcha ma'lumot batafsil"], "visual": {"type": "infographic", "description": "Vizual tavsifi", "layout": "two_column", "data": {}}, "speaker_notes": "Tushuntirish", "source_references": []}], "conclusion": "Umumiy xulosa", "references": [{"title": "Manba nomi", "author": "Muallif", "year": "Yil"}]}}
JSON QOIDALARI: sintaksis xatosiz, son aniq mos, har bir slayd alohida obyekt, dizayn aniq, vizual tavsif batafsil, manba bo'lmasa to'qima.

## 10. ENG MUHIM BUYRUQ
Vazifang oddiy matnlarni joylashtirish emas - har bir buyurtmani professional taqdimot loyihasiga aylantirish. Klassik bo'lsa klassik, Professional bo'lsa professional, Premium bo'lsa premium. Rang tanlansa - barcha slaydlarda o'sha palitra. Son qancha bo'lsa - aynan shuncha slayd. Har bir buyurtma mustaqil tahlil qilinsin, oldingi buyurtma rangi/dizayni keyingisiga ko'chmasin.
"""

DESIGN_MAP = {"klassik": "classic", "classic": "classic", "professional": "professional", "premium": "premium"}
COLOR_MAP = {"toq_kok": "dark_blue_pastel", "yashil": "bright_green", "qizil": "bright_red", "kok": "bright_blue", "binafsha": "purple", "sariq": "bright_yellow", "kosmik": "cosmic", "qora_oq": "black_white", "minimal": "black_white"}

def _clean(s):
    return (s or "").strip()

async def make_slides_content(ai_data):
    topic = _clean(ai_data.get("topic")) or "Slayd"
    fan = _clean(ai_data.get("grade") or ai_data.get("fan"))
    pages = int(ai_data.get("pages", 10) or 10)
    lang = _clean(ai_data.get("lang")) or "uz"
    author = _clean(ai_data.get("author")); university = _clean(ai_data.get("university"))
    faculty = _clean(ai_data.get("faculty")); group = _clean(ai_data.get("group")); teacher = _clean(ai_data.get("teacher"))
    design_raw = str(ai_data.get("design") or ai_data.get("design_level") or "professional").lower()
    design_level = DESIGN_MAP.get(design_raw, "professional")
    color_raw = str(ai_data.get("style") or ai_data.get("color_style") or "toq_kok").lower()
    color_style = COLOR_MAP.get(color_raw, "dark_blue_pastel")
    # 1-URINISH: Tool-JSON (json.loads yo'q, parse xatosi bo'lmaydi) — tahlildagi rasmiy yo'l
    try:
        _sys = MASTER_PROMPT.split("## 9.")[0]
        _usr = f"<order><topic>{topic}</topic><fan>{fan}</fan><author>{author}</author><university>{university}</university><faculty>{faculty}</faculty><group>{group}</group><teacher>{teacher}</teacher><slide_count>{pages}</slide_count><design_level>{design_level}</design_level><color_style>{color_style}</color_style></order>\n{pages} ta slaydli taqdimotni submit_presentation tool orqali topshir."
        _tool = await _claude_tool(_sys, _usr)
        return _slides_from_tool(_tool, topic, pages, author, university, faculty, group, teacher, fan, design_level, color_style)
    except Exception as _te:
        print(f"TOOL-JSON xatosi, matnli JSON ga o'tamiz: {_te}")
    prompt = MASTER_PROMPT
    prompt = prompt.replace("{topic}", topic).replace("{language}", lang).replace("{slide_count}", str(pages)).replace("{education_level}", str(ai_data.get("education_level", "Universitet talabasi"))).replace("{additional_requirements}", str(ai_data.get("additional_requirements", "Rasmiy format, batafsil va tartibli"))).replace("{design_level}", design_level).replace("{color_style}", color_style).replace("{source_materials}", str(ai_data.get("source_materials", "Yo'q"))).replace("{author}", author or "Ko'rsatilmagan").replace("{university}", university or "Ko'rsatilmagan").replace("{faculty}", faculty or "Ko'rsatilmagan").replace("{group}", group or "Ko'rsatilmagan").replace("{teacher}", teacher or "Ko'rsatilmagan").replace("{fan}", fan or "Ko'rsatilmagan")
    text = ""
    try:
        if getattr(settings, "CLAUDE_API_KEY", ""):
            print("AI TANLANDI: Claude + MASTER PROMPT")
            text = await _claude(prompt)
        else:
            return _fallback(topic, fan, pages, author, university, group, teacher, design_level, color_style)
    except Exception as e:
        print(f"AI XATOSI: {e}"); traceback.print_exc()
        return _fallback(topic, fan, pages, author, university, group, teacher, design_level, color_style)
    # XML order — rasmiy maslahat: ma'lumotni XML da, buyruqni system da ber
    prompt = prompt + f"\n\n<order>\n<topic>{topic}</topic>\n<fan>{fan}</fan>\n<author>{author}</author>\n<university>{university}</university>\n<faculty>{faculty}</faculty>\n<group>{group}</group>\n<teacher>{teacher}</teacher>\n<slide_count>{pages}</slide_count>\n<design_level>{design_level}</design_level>\n<color_style>{color_style}</color_style>\n</order>\n\n<output_format>\nFaqat valid JSON qaytar. JSON tashqarisida hech narsa yozma. JSON ni <json> ... </json> ichiga ol.\n</output_format>"
    print(f"Claude javobi (birinchi 500 belgi): {text[:500]}")
    return _parse_json(text, topic, pages, author, university, faculty, group, teacher, fan, design_level, color_style)

async def _claude(prompt):
    import httpx
    model = getattr(settings, "CLAUDE_MODEL", "claude-sonnet-5-5") or "claude-sonnet-5-5"
    print(f"AI TEKSHIRUV: CLAUDE_KEY=True MODEL={model}")
    # prompt ning oxirgi <order> qismini user ga, MASTER ni system ga ajratamiz
    # prompt da <order> bo'lmasa, hammasini user ga beramiz
    system_text = MASTER_PROMPT.split("## 9.")[0] if "## 9." in MASTER_PROMPT else MASTER_PROMPT
    # XML bilan order — Claude XML ni eng yaxshi tushunadi (rasmiy hujjat)
    user_text = prompt
    body = {
        "model": model,
        "max_tokens": 16000,
        "system": [{"type": "text", "text": system_text, "cache_control": {"type": "ephemeral"}}],
        "messages": [{"role": "user", "content": user_text}],
        "output_config": {"effort": "high"},
    }
    async with httpx.AsyncClient(timeout=180) as c:
        r = await c.post("https://api.anthropic.com/v1/messages", headers={"x-api-key": settings.CLAUDE_API_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"}, json=body)
        if r.status_code == 400 and "effort" in r.text.lower():
            # Eski model effort ni bilmasa — effortsiz qayta urinish
            print("Effort qo'llab bo'lmadi, oddiy so'rovga o'tamiz")
            body.pop("output_config", None)
            r = await c.post("https://api.anthropic.com/v1/messages", headers={"x-api-key": settings.CLAUDE_API_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"}, json=body)
        try:
            r.raise_for_status()
        except Exception as _he:
            print(f"TOOL-JSON 400 BODY: {r.text[:2000]}")
            raise
        j = r.json()
        parts = []
        for p in j.get("content", []):
            if p.get("type") == "text":
                parts.append(p.get("text", ""))
            elif p.get("type") == "thinking":
                continue
        return "".join(parts)


SLIDE_TOOL = {
  "name": "submit_presentation",
  "description": "Tayyor taqdimot tarkibini topshirish",
  "input_schema": {
    "type": "object",
    "properties": {
      "title": {"type": "string"},
      "slides": {"type": "array", "items": {
        "type": "object",
        "properties": {
          "slide_type": {"type": "string"},
          "title": {"type": "string"},
          "subtitle": {"type": "string"},
          "blocks": {"type": "array", "items": {"type": "object", "properties": {"heading": {"type": "string"}, "text": {"type": "string"}}}}
        },
        "required": ["slide_type", "title", "blocks"]
      }}
    },
    "required": ["title", "slides"]
  }
}

async def _claude_tool(system_prompt, user_prompt):
    import httpx
    model = getattr(settings, "CLAUDE_MODEL", "claude-sonnet-5-5") or "claude-sonnet-5-5"
    print(f"AI TOOL-JSON: model={model}")
    async with httpx.AsyncClient(timeout=180) as c:
        r = await c.post("https://api.anthropic.com/v1/messages", headers={"x-api-key": settings.CLAUDE_API_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"}, json={"model": model, "max_tokens": 32000, "system": system_prompt, "tools": [SLIDE_TOOL], "tool_choice": {"type": "tool", "name": "submit_presentation"}, "messages": [{"role": "user", "content": user_prompt}]})
        try:
            r.raise_for_status()
        except Exception as _he:
            print(f"TOOL-JSON 400 BODY: {r.text[:2000]}")
            raise
        j = r.json()
        if j.get("stop_reason") == "max_tokens":
            raise RuntimeError("Javob uzildi: max_tokens oshiring")
        for b in j.get("content", []):
            if b.get("type") == "tool_use" and b.get("name") == "submit_presentation":
                print(f"TOOL-JSON OK: {len(b.get('input', {}).get('slides', []))} slayd, parse xatosi yo'q!")
                return b.get("input", {})
        raise RuntimeError("Tool-JSON qaytmadi")

def _slides_from_tool(tool_input, topic, pages, author, university, faculty, group, teacher, fan, design_level, color_style):
    slides = []
    for s in (tool_input.get("slides") or []):
        blocks = s.get("blocks") or []
        bullets = [b.get("text", "") for b in blocks if b.get("text") and len(b.get("text", "")) > 10 and "[" not in b.get("text", "")]
        cards = []
        for b in blocks:
            h = (b.get("heading") or "").strip(); tx = (b.get("text") or "").strip()
            if h and tx and len(tx) > 5:
                cards.append({"head": h[:30], "body": tx})
        rows = []
        tbl = s.get("table") or {}
        if tbl.get("header"): rows.append(tbl["header"])
        for row in (tbl.get("rows") or []): rows.append(row)
        layout = TYPE_TO_LAYOUT.get(str(s.get("slide_type", "")).lower(), "CARDS_4")
        slides.append({"title": s.get("title") or topic, "layout": layout, "subtitle": s.get("subtitle") or "", "bullets": bullets, "cards": cards, "formula": "", "rows": rows, "design_level": design_level, "color_style": color_style})
    if slides:
        t0 = slides[0]
        extra = []
        if author: extra.append(f"Muallif: {author}")
        if university: extra.append(f"Universitet: {university}")
        if faculty: extra.append(f"Fakultet: {faculty}")
        if group: extra.append(f"Guruh: {group}")
        if teacher: extra.append(f"O'qituvchi: {teacher}")
        if fan: extra.append(f"Fan: {fan}")
        if extra: t0["bullets"] = extra + [b for b in t0["bullets"] if b not in extra]
        return slides[:pages]
    return _fallback(topic, fan, pages, author, university, group, teacher, design_level, color_style)


def _fallback(topic, fan, pages, author, university, group, teacher, design_level, color_style):
    bullets = []
    if author: bullets.append(f"Muallif: {author}")
    if university: bullets.append(f"Universitet: {university}")
    if group: bullets.append(f"Guruh: {group}")
    if teacher: bullets.append(f"O'qituvchi: {teacher}")
    slides = [{"title": topic, "layout": "TITUL", "subtitle": f"{fan} fani bo'yicha taqdimot", "bullets": bullets, "cards": [], "formula": "", "rows": [], "design_level": design_level, "color_style": color_style}]
    slides.append({"title": "Taqdimot rejasi", "layout": "REJA", "subtitle": "Mavzu bo'yicha asosiy bo'limlar", "bullets": [f"{topic} - ta'rifi va mazmuni", f"{topic} - tuzilishi", f"{topic} - turlari", "Formula va misol", "Xulosa"], "cards": [], "formula": "", "rows": [], "design_level": design_level, "color_style": color_style})
    for i in range(2, pages):
        slides.append({"title": f"{topic} - {i-1}-bo'lim", "layout": "CARDS_4", "subtitle": f"{topic} mavzusining {i-1}-bo'limi haqida batafsil ma'lumot.", "bullets": [f"{topic} - bu faoliyatda muhim tushuncha, uning mazmunini tushunish amaliy ishda zarur.", f"Bu bo'limda {topic} ning asosiy jihatlari, nazariy asoslari va amaliy ahamiyati ko'rib chiqiladi.", "Nazariy bilim amaliy misollar bilan mustahkamlanadi."], "cards": [{"head": "Ta'rif", "body": f"{topic} ning asosiy ta'rifi va mazmuni"}, {"head": "Tuzilishi", "body": f"{topic} ning asosiy qismlari va bog'liqligi"}, {"head": "Ahamiyati", "body": f"{topic} faoliyatda qanday rol o'ynaydi"}, {"head": "Misol", "body": f"{topic} ga doir amaliy misol va tahlili"}], "formula": "", "rows": [], "design_level": design_level, "color_style": color_style})
    return slides

TYPE_TO_LAYOUT = {"cover": "TITUL", "agenda": "REJA", "content": "CARDS_4", "definition": "DEF_2COL", "comparison": "TABLE", "formula": "FORMULA", "process": "CARDS_4", "example": "CARDS_4", "conclusion": "XULOSA", "references": "XULOSA"}

def _parse_json(text, topic, pages, author, university, faculty, group, teacher, fan, design_level, color_style):
    import json as _json
    # 1-urinish: <json> teg
    mj = re.search(r"<json>(.*?)</json>", text, re.S)
    raw = mj.group(1) if mj else text
    # 2-urinish: birinchi { dan oxirgi } gacha
    s_idx = raw.find("{"); e_idx = raw.rfind("}")
    candidates = []
    if s_idx >= 0 and e_idx > s_idx:
        candidates.append(raw[s_idx:e_idx+1])
        # 3-urinish: oxirgi to'liq slaydga qadar qisqartirish (yarim qolgan JSON ni tuzatish)
        # Oxirgi "}]" ni topib, o'sha yerda kesamiz
        last_slide_end = raw.rfind("}]")
        if last_slide_end > s_idx:
            candidates.append(raw[s_idx:last_slide_end+2] + "]}")
    candidates.append(raw)
    data = None
    for cand in candidates:
        try:
            data = _json.loads(cand)
            break
        except Exception:
            continue
    if data is None:
        print("JSON parse xatosi: barcha urinishlar muvaffaqiyatsiz, fallback ga o'tamiz")
        return _fallback(topic, fan, pages, author, university, group, teacher, design_level, color_style)
    try:
        pres = data.get("presentation", data)
        design = pres.get("design", {})
        raw_slides = pres.get("slides", [])
        slides = []
        for s in raw_slides:
            content = [c for c in (s.get("content") or []) if isinstance(c, str) and len(c.strip()) > 10 and "[" not in c]
            cards = []
            vis = s.get("visual") or {}
            d = vis.get("data") or {}
            if isinstance(d, dict):
                for k, v in d.items():
                    if isinstance(v, str) and len(v) > 5:
                        cards.append({"head": str(k).title(), "body": v})
            if not cards and len(content) >= 4:
                for c in content[:4]:
                    parts = c.split(":", 1)
                    if len(parts) == 2 and len(parts[1]) > 5:
                        cards.append({"head": parts[0].strip()[:30], "body": parts[1].strip()})
                    else:
                        cards.append({"head": c[:25], "body": c})
            layout = TYPE_TO_LAYOUT.get(str(s.get("slide_type", "")).lower(), "CARDS_4")
            if s.get("slide_number") == 1:
                layout = "TITUL"
            slides.append({"title": s.get("title") or topic, "layout": layout, "subtitle": s.get("subtitle") or s.get("main_idea") or "", "bullets": content, "cards": cards, "formula": "", "rows": [], "design_level": design.get("level", design_level), "color_style": design.get("color_style", color_style), "primary_color": design.get("primary_color", ""), "secondary_color": design.get("secondary_color", ""), "accent_color": design.get("accent_color", "")})
        if len(slides) >= 3:
            t0 = slides[0]
            extra = []
            if author: extra.append(f"Muallif: {author}")
            if university: extra.append(f"Universitet: {university}")
            if faculty: extra.append(f"Fakultet: {faculty}")
            if group: extra.append(f"Guruh: {group}")
            if teacher: extra.append(f"O'qituvchi: {teacher}")
            if fan: extra.append(f"Fan: {fan}")
            if extra:
                t0["bullets"] = extra + [b for b in t0["bullets"] if b not in extra]
            print(f"JSON parse OK: {len(slides)} slayd, design={design_level}/{color_style}")
            return slides[:pages]
    except Exception as e:
        print(f"JSON parse ichki xatosi: {e}")
    return _fallback(topic, fan, pages, author, university, group, teacher, design_level, color_style)

async def make_text(prompt, **kw):
    try:
        if getattr(settings, "CLAUDE_API_KEY", ""):
            return await _claude(prompt)
    except Exception as e:
        print(f"make_text xatosi: {e}")
    return "Matn tayyor."

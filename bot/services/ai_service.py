import aiohttp, json
from bot.config import settings

# OpenAI SDK ishlatilmaydi - httpx/openai versiya ziddiyati (proxies xatosi) tufayli
# Hamma so'rov to'g'ridan-to'g'ri aiohttp bilan ketadi, hech qanday SDK kerak emas

async def ask_claude(system, prompt):
    url="https://api.anthropic.com/v1/messages"
    headers={"x-api-key":settings.CLAUDE_API_KEY,"anthropic-version":"2023-06-01","content-type":"application/json"}
    payload={"model":settings.CLAUDE_MODEL,"max_tokens":4000,"system":system,"messages":[{"role":"user","content":prompt}]}
    async with aiohttp.ClientSession() as s:
        async with s.post(url, headers=headers, json=payload, timeout=120) as r:
            txt=await r.text()
            if r.status!=200:
                raise RuntimeError(f"Claude xatosi {r.status}: {txt[:500]}")
            data=json.loads(txt)
            parts=data.get("content",[])
            return "".join([x.get("text","") for x in parts if x.get("type")=="text"])

async def ask_openai_compatible(system, prompt):
    # Groq / OpenAI - to'g'ridan-to'g'ri HTTP, openai kutubxonasisiz
    base=settings.OPENAI_BASE_URL.rstrip("/")
    url=f"{base}/chat/completions"
    headers={"Authorization":f"Bearer {settings.OPENAI_API_KEY}","Content-Type":"application/json"}
    payload={"model":settings.OPENAI_MODEL,"messages":[{"role":"system","content":system},{"role":"user","content":prompt}],"temperature":0.7,"max_tokens":4000}
    async with aiohttp.ClientSession() as s:
        async with s.post(url, headers=headers, json=payload, timeout=120) as r:
            txt=await r.text()
            if r.status!=200:
                raise RuntimeError(f"OpenAI/Groq xatosi {r.status}: {txt[:500]}")
            data=json.loads(txt)
            return data["choices"][0]["message"]["content"] or ""

async def ask_ai(system, prompt):
    # Ustunlik: Claude -> Groq/OpenAI -> Demo
    if settings.CLAUDE_API_KEY and len(settings.CLAUDE_API_KEY) > 20:
        try:
            return await ask_claude(system, prompt)
        except Exception as e:
            print(f"Claude xato, Groq ga o'tildi: {e}")
            if not settings.OPENAI_API_KEY:
                raise
    if settings.OPENAI_API_KEY and len(settings.OPENAI_API_KEY) > 10:
        return await ask_openai_compatible(system, prompt)
    return f"[DEMO] .env da CLAUDE_API_KEY yoki OPENAI_API_KEY yo'q.\n\nSo'rov:\n{prompt}"

def build_prompt(service, data):
    t=data.get("topic",""); grade=data.get("grade",""); lang=data.get("lang","uz"); field=data.get("field","")
    lang_names={"uz":"O'zbek","ru":"Rus","en":"Ingliz","tr":"Turk","qq":"Qoraqalpoq"}
    lang_txt=lang_names.get(lang, "O'zbek")
    base=f"Til: {lang_txt}. O'zbekiston ta'lim DTS talablariga mos, rasmiy, grammatik to'g'ri, plagiatdan xoli yoz."
    if service=="slides":
        return (f"{base} '{t}' mavzusida {data.get('pages',15)} ta slayd matni tuz ({grade} fani uchun). "
            "QAT'IY FORMATGA AMAL QIL: har bir slayd alohida blokda, bloklar bo'sh qator bilan ajratiladi. "
            "Har bir blok aynan shunday bo'lsin:\n"
            "SARLAVHA: Slayd sarlavhasi\n"
            "- Qisqa aniq nuqta 1\n"
            "- Qisqa aniq nuqta 2\n"
            "- Qisqa aniq nuqta 3\n"
            "- Qisqa aniq nuqta 4\n"
            "Birinchi slayd - titul (mavzu + muallif), ikkinchi - reja, oxirgi - xulosa. "
            "Hech qachon 'Asosiy g'oya', 'Tahlil', 'Xulosa' kabi umumiy so'zlar bilan to'ldirma — har bir slaydga mavzuga oid aniq fakt, misol, raqam yoz. "
            "Belgilar: * # - raqamlar bilan bezama, faqat yuqoridagi format.")
    if service=="referat":
        return f"{base} '{t}' mavzusida {data.get('pages',5)} betlik referat. Tuzilma: Titul, Mundarija, Kirish, 2 bob, Xulosa, Adabiyotlar."
    if service=="article":
        return f"{base} '{t}' mavzusida ilmiy maqola ({field}). Annotatsiya, kalit so'zlar, kirish, asosiy qism, xulosa."
    if service=="coursework":
        return f"{base} '{t}' mavzusida kurs ishi ({field}, {grade}). Reja, kirish, 1-bob va 2-bob, xulosa."
    if service=="diplom":
        return f"{base} '{t}' mavzusida diplom ishi yordami ({field}). Kerakli qism: {data.get('part','Reja + Kirish')}."
    if service=="homework":
        return f"{base} Mustaqil ish. Fan: {field}. Topshiriq: {t}. To'liq javob, misollar, xulosa."
    if service=="essay":
        return f"{base} '{t}' mavzusida insho ({grade}). Kirish, asosiy qism, xulosa."
    if service=="translate":
        return f"{base} Quyidagi matnni {lang_txt} tiliga tarjima qil va o'z so'zing bilan qayta yoz: {t}"
    if service=="test":
        return f"{base} '{t}' mavzusidan {grade} uchun 15 ta test tuz. Har birida 4 variant, oxirida javob kaliti."
    if service=="resume":
        return f"{base} Professional rezyume + motivatsion xat tuz. Ism: {data.get('full_name')}. Maqsadli ish: {data.get('target_job')}. Aloqa: {data.get('contact')}. Ta'lim: {data.get('education')}. Tajriba: {data.get('experience')}."
    return t

async def make_slides_content(data):
    txt=await ask_ai("Sen tajribali o'qituvchisan, O'zbekiston DTS talablarini bilasan.", build_prompt("slides", data))
    print(f"Claude javobi (birinchi 500 belgi): {txt[:500]}")
    slides=[]; chunks=[c.strip() for c in txt.split("\n\n") if c.strip()]
    pages=int(data.get("pages",15))
    topic=data.get('topic','Mavzu')
    for i,c in enumerate(chunks[:pages]):
        lines=[l.strip() for l in c.split("\n") if l.strip()]
        title=""; bullets=[]
        for l in lines:
            clean=l.lstrip("-•*0123456789. ").strip()
            if not clean: continue
            if clean.upper().startswith("SARLAVHA"):
                title=clean.split(":",1)[-1].strip()
            elif title=="" and not clean.startswith("-"):
                title=clean
            else:
                bullets.append(clean)
        if not title: title=f"{topic} - {i+1}"
        # Fillerlarni tashla — ular bo'sh slayd degani
        bullets=[b for b in bullets if b.lower() not in ("asosiy g'oya","tahlil","xulosa","asosiy ma'lumot")]
        if not bullets: bullets=[f"{topic} haqida asosiy ma'lumot"]
        slides.append({"title":title[:80],"bullets":bullets[:4]})
    # Yetmagan slaydlarni bo'sh filler bilan emas, mavzu bo'yicha to'ldiramiz
    while len(slides)<pages:
        n=len(slides)+1
        slides.append({"title":f"{topic} - {n}","bullets":[f"{topic}: asosiy tushuncha",f"{topic}: misol va tahlil",f"{topic}: amaliy ahamiyati"]})
    return slides[:pages]

async def make_text(service, data):
    return await ask_ai("Sen tajribali akademik yordamchisan, O'zbekiston ta'lim talablariga mos yozasan.", build_prompt(service, data))

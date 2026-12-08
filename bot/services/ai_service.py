import aiohttp, json
from openai import AsyncOpenAI
from bot.config import settings
_openai_client=None
def openai_client():
    global _openai_client
    if _openai_client is None: _openai_client=AsyncOpenAI(api_key=settings.OPENAI_API_KEY, base_url=settings.OPENAI_BASE_URL)
    return _openai_client

async def ask_claude(system, prompt):
    # Claude Messages API - to'g'ridan-to'g'ri HTTP, SDK kerak emas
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
            return "".join([p.get("text","") for p in parts if p.get("type")=="text"])

async def ask_openai(system, prompt):
    r=await openai_client().chat.completions.create(model=settings.OPENAI_MODEL, messages=[{"role":"system","content":system},{"role":"user","content":prompt}], temperature=0.7)
    return r.choices[0].message.content or ""

async def ask_ai(system, prompt):
    # Ustunlik: Claude -> OpenAI/Groq -> Demo
    if settings.CLAUDE_API_KEY and not settings.CLAUDE_API_KEY.startswith("sk-ant-..."):
        try: return await ask_claude(system, prompt)
        except Exception as e:
            # Claude ishlamasa, OpenAI ga tushadi, bot to'xtamaydi
            print(f"Claude xato, OpenAI ga o'tildi: {e}")
            if not settings.OPENAI_API_KEY: raise
    if settings.OPENAI_API_KEY and "...." not in settings.OPENAI_API_KEY:
        return await ask_openai(system, prompt)
    return f"[DEMO REJIM] .env da CLAUDE_API_KEY yoki OPENAI_API_KEY yo'q.\n\nSo'rov:\n{prompt}"

def build_prompt(service, data):
    t=data.get("topic",""); grade=data.get("grade",""); lang=data.get("lang","O'zbek"); field=data.get("field","")
    base=f"Til: {lang}. O'zbekiston Xalq ta'limi / Oliy ta'lim DTS talablariga mos, rasmiy, grammatik to'g'ri, plagiatdan xoli yoz."
    if service=="slides":
        return f"{base} '{t}' mavzusida {data.get('pages',5)} ta slayd matni tuz ({grade} uchun). Har bir slayd: Sarlavha | 3-4 ta qisqa nuqta. Birinchi slayd - titul, oxirgi - xulosa."
    if service=="referat":
        return f"{base} '{t}' mavzusida {data.get('pages',5)} betlik referat. Tuzilma: Titul, Mundarija, Kirish, 2 bob (har birida 2 paragraf), Xulosa, Foydalanilgan adabiyotlar (kamida 5 ta). {grade} uchun."
    if service=="article":
        return f"{base} '{t}' mavzusida ilmiy maqola ({field} yo'nalishi). Annotatsiya, kalit so'zlar, kirish, asosiy qism, xulosa, adabiyotlar."
    if service=="coursework":
        return f"{base} '{t}' mavzusida kurs ishi ({field}, {grade}). Reja, kirish, 1-bob va 2-bob reja + matn, xulosa, adabiyotlar."
    if service=="diplom":
        return f"{base} '{t}' mavzusida diplom ishi yordami ({field}). Kerakli qism: {data.get('part','Reja + Kirish')}. Dolzarblik, maqsad-vazifa, reja, kirish matni."
    if service=="homework":
        return f"{base} Mustaqil ish. Fan: {field}. Topshiriq: {t}. To'liq javob, misollar, hisob-kitob, xulosa."
    if service=="essay":
        return f"{base} '{t}' mavzusida insho ({grade}). Kirish, asosiy qism, xulosa. Ravon tilda."
    if service=="translate":
        return f"{base} Quyidagi matnni {lang} tarjima qil va plagiatdan qochirib o'z so'zing bilan qayta yoz, ma'nosini buzma: {t}"
    if service=="test":
        return f"{base} '{t}' mavzusidan {grade} uchun 15 ta test tuz. Har birida 4 variant, oxirida javob kaliti."
    if service=="resume":
        return f"{base} Professional rezyume + motivatsion xat tuz. Ism: {data.get('full_name')}. Maqsadli ish: {data.get('target_job')}. Aloqa: {data.get('contact')}. Ta'lim: {data.get('education')}. Tajriba/ko'nikma: {data.get('experience')}. Rasmiy uslubda, ish beruvchiga yoqadigan qilib. Mavzu so'ralmaydi - shaxsiy ma'lumot asosida tuz."
    return t

async def make_slides_content(data):
    txt=await ask_ai("Sen tajribali o'qituvchisan, O'zbekiston DTS talablarini bilasan.", build_prompt("slides", data))
    slides=[]; chunks=[c.strip() for c in txt.split("\n\n") if c.strip()]
    pages=int(data.get("pages",5))
    for i,c in enumerate(chunks[:pages]):
        lines=[l.strip("-• ") for l in c.split("\n") if l.strip()]
        slides.append({"title":lines[0][:80] if lines else f"Slayd {i+1}","bullets":lines[1:5] or ["Asosiy ma'lumot"]})
    while len(slides)<pages: slides.append({"title":f"{data.get('topic','Mavzu')} - {len(slides)+1}","bullets":["Asosiy g'oya","Tahlil","Xulosa"]})
    return slides[:pages]

async def make_text(service, data):
    return await ask_ai("Sen tajribali akademik yordamchisan, O'zbekiston ta'lim talablariga mos yozasan.", build_prompt(service, data))

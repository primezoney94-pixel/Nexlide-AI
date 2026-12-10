
"""Nexlide-AI — Claude .pptx generatsiya (V7 FINAL, 2 bosqichli).

Muammo tahlili (tasdiqlangan loglar):
  1) Skills da stop_reason=model_context_window_exceeded — uzun MASTER PROMPT +
     vizual QA + thinking + kodni qayta yozish kontekstni to'ldirgan.
  2) tool_choice {"type":"tool"} claude-sonnet-5-5 da qo'llab-quvvatlanmaydi -> 400.
Yechim (100% shu ikki sababga qaratilgan):
  Bosqich 1: Kontent — Structured Outputs (output_config.format json_schema).
             tool_choice YO'Q. thinking YO'Q.
  Bosqich 2: Skills — tayyor ixcham JSON beriladi, Claude kontent O'YLAMAYDI,
             faqat dizayn+render qiladi. Vizual QA TAQIQLANGAN.
  Bosqich 3: python-pptx renderer — har doim ishlaydigan zaxira.
"""
import asyncio, json, logging, time
import anthropic
from bot.config import settings

log = logging.getLogger(__name__)
MODEL = getattr(settings, "CLAUDE_MODEL", "claude-sonnet-5-5") or "claude-sonnet-5-5"
BETAS = ["code-execution-2025-08-25", "skills-2025-10-02", "files-api-2025-04-14"]

# --- Qisqa promptlar (MASTER PROMPT 60% qisqartirilgan) ---
CONTENT_SYSTEM = """Sen o'zbek tilida rasmiy o'quv taqdimotlari uchun kontent yozasan.
Qoidalar: har slayd 3-4 blok, har blok 2-3 gap, aniq faktlar, suvdonsiz.
Bo'sh joy, [ ] qavs, emodzi, AI haqida gap — qat'iyan yo'q.
Manbalar faqat oxirgi slaydda: darslik nomi + muallif + yil."""

SKILLS_SYSTEM = """Berilgan <spec> JSON asosida .pptx yarat. Kontentni o'zgartirma, qo'shma.
pptx skill ko'rsatmalariga amal qil. Vizual QA qilma: slaydlarni rasmga aylantirma, rasm ko'rma; faqat validate.py bilan tekshir.
Kodni bir marta yoz va ishga tushir. Natijada faqat bitta .pptx qoldir."""

# --- Structured Outputs schema (output_config uchun) ---
SLIDES_SCHEMA = {
  "type": "object",
  "additionalProperties": False,
  "properties": {
    "title": {"type": "string"},
    "slides": {"type": "array", "items": {
      "type": "object", "additionalProperties": False,
      "properties": {
        "slide_type": {"type": "string"},
        "title": {"type": "string"},
        "subtitle": {"type": "string"},
        "blocks": {"type": "array", "items": {
          "type": "object", "additionalProperties": False,
          "properties": {"heading": {"type": "string"}, "text": {"type": "string"}},
          "required": ["heading", "text"]
        }},
        "table": {"type": "object", "additionalProperties": False,
          "properties": {"header": {"type": "array", "items": {"type": "string"}},
          "rows": {"type": "array", "items": {"type": "array", "items": {"type": "string"}}}},
          "required": ["header", "rows"]},
        "source": {"type": "string"}
      },
      "required": ["slide_type", "title", "subtitle", "blocks", "table", "source"]
    }}
  },
  "required": ["title", "slides"]
}

def _key():
    return getattr(settings, "CLAUDE_API_KEY", "") or getattr(settings, "ANTHROPIC_API_KEY", "")

_client = None
def client():
    global _client
    if _client is None:
        _client = anthropic.AsyncAnthropic(api_key=_key(), timeout=300)
    return _client

def _find_file_ids(obj):
    """BARCHA file_id larni rekursiv qidiradi, takrorlarsiz."""
    found = []
    def walk(x):
        if isinstance(x, dict):
            if x.get("file_id"): found.append(x["file_id"])
            for v in x.values(): walk(v)
        elif isinstance(x, (list, tuple)):
            for v in x: walk(v)
        else:
            fid = getattr(x, "file_id", None)
            if fid: found.append(fid)
            for attr in ("content", "text", "blocks"):
                v = getattr(x, attr, None)
                if v is not None and v is not x: walk(v)
    walk(obj)
    return list(dict.fromkeys(found))

def _find_file_id(obj):
    ids = _find_file_ids(obj)
    return ids[0] if ids else None

def _clean(spec):
    """Bo'sh maydonlarni olib tashlash — Skills ga ortiqcha token ketmasin."""
    out = {"title": spec.get("title", ""), "slides": []}
    for s in spec.get("slides", []):
        d = {k: v for k, v in s.items() if v not in ("", [], {}, None)}
        t = d.get("table")
        if t and not (t.get("header") and t.get("rows")): d.pop("table", None)
        out["slides"].append(d)
    return out

def _usage(r):
    try:
        u = getattr(r, "usage", None)
        if u: return getattr(u, "input_tokens", "?"), getattr(u, "output_tokens", "?")
        if isinstance(r, dict):
            u = r.get("usage", {})
            return u.get("input_tokens", "?"), u.get("output_tokens", "?")
    except Exception: pass
    return "?", "?"

# --- BOSQICH 1: Kontent (Structured Outputs, tool_choice YO'Q) ---
async def make_content_json(order: dict) -> dict:
    t0 = time.time()
    n = int(order.get("count", 10) or 10)
    user = (f"Mavzu: {order.get('topic','')}. Fan: {order.get('fan','')}. "
            f"Muallif: {order.get('author','')}. Universitet: {order.get('university','')}. "
            f"Fakultet: {order.get('faculty','')}. Guruh: {order.get('group','')}. "
            f"O'qituvchi: {order.get('teacher','')}. Aynan {n} ta slayd. "
            f"1-slayd titul, oxirgi slayd manbalar. Har slayd 3-4 blok.")
    client = client()
    try:
        r = await client.messages.create(
            model=MODEL, max_tokens=16000, system=CONTENT_SYSTEM,
            messages=[{"role": "user", "content": user}],
            output_config={"format": {"type": "json_schema", "schema": SLIDES_SCHEMA}},
        )
    except TypeError:
        # Eski SDK output_config ni bilmasa — extra_body orqali
        print("SDK output_config ni bilmaydi, extra_body orqali yuborilmoqda...")
        r = await client.messages.create(
            model=MODEL, max_tokens=16000, system=CONTENT_SYSTEM,
            messages=[{"role": "user", "content": user}],
            extra_body={"output_config": {"format": {"type": "json_schema", "schema": SLIDES_SCHEMA}}},
        )
    print(f"CONTENT stop_reason={r.stop_reason} usage={_usage(r)} {time.time()-t0:.1f}s")
    log.info("CONTENT stop_reason=%s usage=%s", r.stop_reason, _usage(r))
    if r.stop_reason == "max_tokens":
        raise RuntimeError("Kontent javobi uzildi (max_tokens)")
    txt = ""
    for b in (r.content or []):
        if getattr(b, "type", "") == "text": txt += getattr(b, "text", "")
    if not txt.strip():
        raise RuntimeError("Kontent bo'sh qaytdi")
    spec = json.loads(txt)  # Structured Outputs kafolatlaydi: sxemaga mos JSON
    # Slayd sonini aniq qilamiz
    _all = spec.get("slides", [])
    if len(_all) > n:
        slides = _all[:n-1] + [_all[-1]]  # oxirgi (manbalar) slayd saqlanadi!
    else:
        slides = _all
    if len(slides) < 3:
        raise RuntimeError(f"Kontentda juda kam slayd: {len(slides)}")
    spec["slides"] = slides
    spec["title"] = spec.get("title") or order.get("topic", "")
    print(f"CONTENT OK: {len(slides)} slayd")
    return spec

# --- BOSQICH 2: Skills (faqat render, kontent o'ylamaydi) ---
async def render_with_skills(spec: dict, order: dict) -> tuple[bytes, str]:
    t0 = time.time()
    compact = json.dumps(_clean(spec), ensure_ascii=False, separators=(",", ":"))  # KESILMAYDI + bo'sh maydonlarsiz — oxirgi slaydlar kesilmasin
    user = (f"Quyidagi tayyor JSON asosida .pptx yarat. Kontentni o'zgartirma, qo'shma, o'ylab topma.\n"
            f"<spec>{compact}</spec>\nDizayn: 16:9, to'q ko'k #17365D, aksent #A9C4DF; kartalar, jadvallar, sxema; har slaydda manba va sahifa raqami. "
            f"Muallif: {order.get('author','')}. Universitet: {order.get('university','')}.")
    client = client()
    SK = [{"type": "anthropic", "skill_id": "pptx", "version": "latest"}]
    container = {"skills": SK}
    messages = [{"role": "user", "content": user}]
    r = None
    for _ in range(4):
        try:
            r = await client.beta.messages.create(
                model=MODEL, max_tokens=16000, betas=BETAS, system=SKILLS_SYSTEM,
                container=container, messages=messages,
                tools=[{"type": "code_execution_20250825", "name": "code_execution"}],
                thinking={"type": "disabled"})
        except Exception as _th:
            # thinking parametri qo'llab-quvvatlanmasa (400) — usiz qayta urinamiz
            print(f"thinking=disabled qo'llanmadi ({str(_th)[:120]}), usiz davom etamiz...")
            r = await client.beta.messages.create(
                model=MODEL, max_tokens=16000, betas=BETAS, system=SKILLS_SYSTEM,
                container=container, messages=messages,
                tools=[{"type": "code_execution_20250825", "name": "code_execution"}])
        if getattr(r, "container", None):  # MUHIM: container id yangilanadi, aks holda ish yo'qoladi
            container = {"id": r.container.id, "skills": SK}
        print(f"SKILLS stop_reason={r.stop_reason} usage={_usage(r)} {time.time()-t0:.1f}s blocks={[getattr(b,'type','?') for b in (r.content or [])]}")
        log.info("SKILLS stop_reason=%s usage=%s", r.stop_reason, _usage(r))
        if r.stop_reason != "pause_turn":
            break
        messages = [messages[0], {"role": "assistant", "content": r.content}]
    # Faqat .pptx — vizual QA dagi PDF/JPG emas!
    for fid in _find_file_ids(r.content if r else []):
        meta = await client.beta.files.retrieve_metadata(fid, betas=BETAS)
        if (meta.filename or "").lower().endswith(".pptx"):
            f = await client.beta.files.download(fid, betas=BETAS)
            data = await f.read()
            print(f"SKILLS FAYL: {meta.filename} size={len(data)}")
            return data, meta.filename
    names = []
    for fid in _find_file_ids(r.content if r else []):
        try:
            _m = await client.beta.files.retrieve_metadata(fid, betas=BETAS)
            names.append(_m.filename)
        except Exception: names.append(fid)
    raise RuntimeError(f"pptx topilmadi. fayllar={names} stop_reason={getattr(r,'stop_reason',None)}")

# --- BOSQICH 3: python-pptx renderer (har doim ishlaydigan zaxira) ---
def render_with_python_pptx(spec: dict, order: dict) -> bytes:
    from pptx import Presentation
    from pptx.util import Inches, Pt, Emu
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
    prs = Presentation(); prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    DARK = RGBColor(0x17, 0x36, 0x5D); ACCENT = RGBColor(0xA9, 0xC4, 0xDF)
    WHITE = RGBColor(0xFF, 0xFF, 0xFF); LIGHT = RGBColor(0xF3, 0xF6, 0xFA); GRAY = RGBColor(0x5A, 0x6C, 0x7D)
    def bg(slide, color):
        slide.background.fill.solid(); slide.background.fill.fore_color.rgb = color
    def _run(p, text, size, bold=False, color=None):
        r = p.add_run(); r.text = text
        r.font.size = Pt(size); r.font.bold = bold
        if color is not None: r.font.color.rgb = color
    def textbox(slide, l, t, w, h, text, size=18, bold=False, color=DARK, align=PP_ALIGN.LEFT):
        tx = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h)); tf = tx.text_frame; tf.word_wrap = True
        n = max(1, len(text)); sz = size if n < 120 else max(11, size - 4) if n < 300 else max(10, size - 6)
        p = tf.paragraphs[0]; p.alignment = align
        _run(p, text, sz, bold, color)
        return tx
    def footer(slide, i, total):
        textbox(slide, 0.5, 7.05, 8, 0.3, f"{order.get('university','')}", size=9, color=GRAY)
        textbox(slide, 12.3, 7.05, 0.6, 0.3, f"{i}/{total}", size=9, color=GRAY, align=PP_ALIGN.RIGHT)
    slides = spec.get("slides", [])
    for idx, s in enumerate(slides):
        slide = prs.slides.add_slide(blank); i = idx + 1
        title = (s.get("title") or order.get("topic", ""))[:90]
        if i == 1:
            bg(slide, DARK)
            bar = slide.shapes.add_shape(1, Inches(0.6), Inches(2.55), Inches(1.2), Pt(4)); bar.fill.solid(); bar.fill.fore_color.rgb = ACCENT; bar.line.fill.background(); bar.shadow.inherit = False
            textbox(slide, 0.6, 1.1, 12, 0.4, (s.get("subtitle") or order.get("fan", "") or "").upper(), size=13, bold=True, color=ACCENT)
            textbox(slide, 0.6, 2.7, 12, 1.4, title, size=36, bold=True, color=WHITE)
            meta = []
            if order.get("author"): meta.append(f"Muallif: {order.get('author')}")
            if order.get("university"): meta.append(f"Universitet: {order.get('university')}")
            if order.get("faculty"): meta.append(f"Fakultet: {order.get('faculty')}")
            if order.get("group"): meta.append(f"Guruh: {order.get('group')}")
            if order.get("teacher"): meta.append(f"O'qituvchi: {order.get('teacher')}")
            if order.get("fan"): meta.append(f"Fan: {order.get('fan')}")
            textbox(slide, 0.6, 4.5, 12, 2, "  •  ".join(meta), size=13, color=ACCENT)
            footer(slide, i, len(slides)); continue
        bg(slide, WHITE)
        bar = slide.shapes.add_shape(1, Inches(0.5), Inches(0.35), Inches(0.08), Inches(0.6)); bar.fill.solid(); bar.fill.fore_color.rgb = DARK; bar.line.fill.background(); bar.shadow.inherit = False
        textbox(slide, 0.7, 0.3, 12, 0.7, title, size=26 if len(title) < 50 else 22, bold=True, color=DARK)
        if s.get("subtitle"): textbox(slide, 0.7, 0.95, 12, 0.4, s.get("subtitle") or "", size=13, color=GRAY)
        blocks = (s.get("blocks") or [])[:4]
        tbl = s.get("table") or {}
        if tbl.get("header") and tbl.get("rows"):
            nc = len(tbl["header"])
            rows = [tbl["header"]] + [(list(r) + [""] * nc)[:nc] for r in (tbl["rows"] or [])[:5]]
            gt = slide.shapes.add_table(len(rows), nc, Inches(0.6), Inches(1.5), Inches(12.1), Inches(3.4)).table
            for ri, row in enumerate(rows):
                for ci, val in enumerate(row):
                    cell = gt.cell(ri, ci); cell.text_frame.clear()
                    _run(cell.text_frame.paragraphs[0], str(val)[:120], 12 if ri == 0 else 11, ri == 0, WHITE if ri == 0 else DARK)
                    cell.fill.solid(); cell.fill.fore_color.rgb = DARK if ri == 0 else (LIGHT if ri % 2 == 0 else WHITE)
        else:
            # 3 blokli kartalar (2x2 gacha)
            for bi, b in enumerate(blocks):
                col, row = bi % 2, bi // 2
                x, y = 0.6 + col * 6.2, 1.6 + row * 2.5
                card = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(5.9), Inches(2.3))
                card.fill.solid(); card.fill.fore_color.rgb = LIGHT; card.line.fill.background(); card.shadow.inherit = False
                textbox(slide, x + 0.25, y + 0.15, 5.4, 0.4, (b.get("heading") or "")[:60], size=14, bold=True, color=DARK)
                textbox(slide, x + 0.25, y + 0.55, 5.4, 1.6, (b.get("text") or "")[:600], size=12, color=DARK)
        if tbl.get("header") and tbl.get("rows") and blocks:
            textbox(slide, 0.6, 5.1, 12.1, 1.4, "  •  ".join(f"{b.get('heading','')}: {b.get('text','')}" for b in blocks[:2]), size=12, color=DARK)
        if s.get("source"): textbox(slide, 0.6, 6.6, 12, 0.3, f"Manba: {s.get('source')}", size=9, color=GRAY)
        footer(slide, i, len(slides))
    import io
    buf = io.BytesIO(); prs.save(buf); return buf.getvalue()

# --- ORKESTRATOR ---
import re as _re
def _safe(s): return _re.sub(r"[^\w\-]+", "_", s or "", flags=_re.U).strip("_")[:60]

async def generate_presentation(order: dict, on_stage=None) -> tuple[bytes, str]:
    """make_content_json (40s) -> Skills (190s) -> python-pptx zaxira.
    Skills ga alohida byudjet — handler timeout zaxirani o'ldirmaydi."""
    fname = f"{_safe(order.get('author')) or 'Taqdimot'}_{_safe(order.get('topic'))}.pptx"
    spec = await make_content_json(order)
    if on_stage:
        try: await on_stage("2/2")
        except Exception: pass
    try:
        data, _ = await asyncio.wait_for(render_with_skills(spec, order), timeout=190)
        return data, fname  # Har doim bir xil nom — Skills meta.filename emas!
    except Exception as e:  # TimeoutError ham shu yerga tushadi
        log.exception("Skills -> zaxira: %s", e)
        print(f"SKILLS -> zaxira renderer: {e}")
        return await asyncio.to_thread(render_with_python_pptx, spec, order), fname

# Eski nomlar bilan moslik (handler eski nomlarni chaqirsa)
async def generate_slides_pptx(order: dict) -> tuple[bytes, str]:
    return await generate_presentation(order)
async def generate_file(skill: str, system: str, user: str) -> tuple[bytes, str]:
    raise RuntimeError("V7 da generate_file ishlatilmaydi — generate_presentation ishlatiladi")

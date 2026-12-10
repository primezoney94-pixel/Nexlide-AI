# -*- coding: utf-8 -*-
"""
bot/services/claude_docs.py

Claude API bilan ishlovchi yagona servis (bot strukturasi / handlerlarsiz).

Ommaviy funksiyalar:
    make_content_json(system, user, schema)          -> dict   (Structured Outputs)
    render_with_skills(system, user, skill_id, ext)  -> (bytes, filename)
    render_fallback(spec, file_ext)                  -> bytes  (python-pptx / python-docx / reportlab)
    generate(order, ..., file_ext)                   -> (bytes, filename)

file_ext: "pptx" | "docx" | "pdf" — foydalanuvchi tanlagan fayl turi.
Hech qayerda "slayd doim pptx" deb qotirilmagan.

Zaxira renderer (render_fallback) quyidagi spec shaklini tushunadi
(kalit nomlari bir oz moslashuvchan, sxemangizga mos kelganini oladi):
    title, subtitle, author, university, faculty, teacher, group, city, year, work_type, lang
    slides:   [{title, bullets|points, notes}]                      (slayd xizmatlari)
    chapters | sections: [{title, paragraphs|text, bullets,
                           subsections: [{title, paragraphs}]}]     (matnli hujjatlar)
    sources | references: [str]
Slayd bo'lmasa bo'limlardan slayd, bo'lim bo'lmasa slaydlardan bo'lim yasaladi.
"""
from __future__ import annotations

import asyncio
import inspect
import io
import json
import logging
import os
import re
import time
from typing import Any, NamedTuple, Optional
from xml.sax.saxutils import escape as _xml_escape

import anthropic
from anthropic import AsyncAnthropic

from bot.config import settings

logger = logging.getLogger(__name__)

__all__ = [
    "make_content_json",
    "render_with_skills",
    "render_fallback",
    "generate",
    "ClaudeDocsError",
    "ContextWindowExceeded",
    "FileNotProduced",
]

# ------------------------------------------------------------------ sozlamalar
VALID_EXTS = ("pptx", "docx", "pdf")

# Skills + code execution + Files API uchun beta sarlavhalar
BETAS = ["code-execution-2025-08-25", "skills-2025-10-02", "files-api-2025-04-14"]
FILES_BETAS = ["files-api-2025-04-14"]
CODE_TOOL = {"type": "code_execution_20250825", "name": "code_execution"}

CONTENT_MAX_TOKENS = int(getattr(settings, "CLAUDE_CONTENT_MAX_TOKENS", 16000))
SKILLS_MAX_TOKENS = int(getattr(settings, "CLAUDE_SKILLS_MAX_TOKENS", 16000))
SKILLS_TIMEOUT = 190          # sekund: generate() ichida skills uchun umumiy limit
MAX_SKILL_TURNS = 8           # pause_turn dan keyin eng ko'pi bilan nechta davom ettirish

# Skills ga qo'shiladigan qisqa qoida (kontekst to'lmasligi uchun)
SKILLS_GUARD = (
    "Vizual QA qilma: slaydlarni rasmga aylantirma, rasm ko'rma; faqat validate.py bilan "
    "tekshir. Kodni bir marta yoz va ishga tushir. Natijada faqat bitta fayl qoldir."
)

# Sessiya davomida bir marta aniqlanadigan holatlar (keraksiz 400 larni takrorlamaslik uchun)
_THINKING_PARAM_OK: Optional[bool] = None
_OUTPUT_CONFIG_KW_OK: Optional[bool] = None


class ClaudeDocsError(RuntimeError):
    """Servisning umumiy xatosi."""


class ContextWindowExceeded(ClaudeDocsError):
    """stop_reason == model_context_window_exceeded."""


class FileNotProduced(ClaudeDocsError):
    """Skills kerakli kengaytmali fayl yaratmadi."""


# ------------------------------------------------------------------ klient
_client: Optional[AsyncAnthropic] = None


def _model() -> str:
    return str(getattr(settings, "CLAUDE_MODEL", None) or "claude-sonnet-5-5")


def _api_key() -> str:
    key = getattr(settings, "CLAUDE_API_KEY", None)
    if hasattr(key, "get_secret_value"):  # pydantic SecretStr
        key = key.get_secret_value()
    if not key:
        raise ClaudeDocsError("CLAUDE_API_KEY bot.config.settings da topilmadi")
    return str(key)


def get_client() -> AsyncAnthropic:
    """Bitta umumiy AsyncAnthropic klienti (har safar yangi ochilmaydi)."""
    global _client
    if _client is None:
        # FIX: httpx.Timeout ishlatmaymiz — yangi SDK httpx2 kutadi, eski httpx bilan ziddiyat chiqadi.
        # Oddiy son (600.0) bersak, SDK o'zi to'g'ri Timeout turiga o'giradi.
        _client = AsyncAnthropic(
            api_key=_api_key(),
            timeout=600.0,
            max_retries=2,
        )
    return _client


# ------------------------------------------------------------------ yordamchilar
def _norm_ext(ext: str) -> str:
    e = (ext or "").strip().lower().lstrip(".")
    if e not in VALID_EXTS:
        raise ValueError(f"file_ext noto'g'ri: {ext!r} (pptx / docx / pdf bo'lishi kerak)")
    return e


def _usage_dict(usage: Any) -> dict[str, int]:
    keys = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
    return {k: int(getattr(usage, k, 0) or 0) for k in keys}


def _add_usage(total: dict[str, int], part: dict[str, int]) -> None:
    for k, v in part.items():
        total[k] = total.get(k, 0) + v


_UNSUPPORTED_KEYWORDS = {
    "minLength", "maxLength", "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum",
    "multipleOf", "maxItems", "uniqueItems", "minProperties", "maxProperties",
}


def _strictify_schema(node: Any) -> Any:
    """
    Sxemani Structured Outputs uchun tayyorlaydi:
      - har object ga "additionalProperties": false qo'yadi;
      - qo'llab-quvvatlanmaydigan cheklovlarni (maxLength, maximum, ...) olib tashlaydi.
    Asl sxema o'zgarmaydi (nusxa qaytariladi).
    """
    if isinstance(node, list):
        return [_strictify_schema(x) for x in node]
    if not isinstance(node, dict):
        return node
    out: dict[str, Any] = {}
    for key, val in node.items():
        if key in _UNSUPPORTED_KEYWORDS:
            continue
        if key == "minItems" and isinstance(val, int) and val > 1:
            continue
        if key in ("properties", "$defs", "definitions") and isinstance(val, dict):
            # bu yerdagi kalitlar maydon nomlari, kalit so'z emas
            out[key] = {name: _strictify_schema(sub) for name, sub in val.items()}
        else:
            out[key] = _strictify_schema(val)
    if out.get("type") == "object" or "properties" in out:
        out["additionalProperties"] = False
    return out


# ------------------------------------------------------------------ 1) make_content_json
async def make_content_json(system: str, user: str, schema: dict) -> dict:
    """
    Kontentni Structured Outputs bilan oladi (tool_choice YO'Q, matnli JSON parslash YO'Q).
    Qaytaradi: sxemaga mos dict.
    """
    global _OUTPUT_CONFIG_KW_OK
    client = get_client()
    output_config = {"format": {"type": "json_schema", "schema": _strictify_schema(schema)}}
    base = dict(
        model=_model(),
        max_tokens=CONTENT_MAX_TOKENS,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    t0 = time.perf_counter()
    try:
        if _OUTPUT_CONFIG_KW_OK is False:
            msg = await client.messages.create(**base, extra_body={"output_config": output_config})
        else:
            try:
                msg = await client.messages.create(**base, output_config=output_config)
                _OUTPUT_CONFIG_KW_OK = True
            except TypeError as exc:
                # Eski SDK: output_config argumenti yo'q -> extra_body orqali yuboramiz
                if "output_config" not in str(exc):
                    raise
                _OUTPUT_CONFIG_KW_OK = False
                logger.warning("SDK output_config ni tanimadi, extra_body ishlatiladi")
                msg = await client.messages.create(**base, extra_body={"output_config": output_config})
    except anthropic.APIError as exc:
        logger.error("content: API xatosi (%.1fs): %s", time.perf_counter() - t0, exc)
        raise

    dt = time.perf_counter() - t0
    stop = getattr(msg, "stop_reason", None)
    logger.info("content: stop_reason=%s usage=%s dt=%.1fs", stop, _usage_dict(msg.usage), dt)

    if stop == "max_tokens":
        raise ClaudeDocsError(f"content: javob max_tokens ({CONTENT_MAX_TOKENS}) da kesildi")
    if stop == "model_context_window_exceeded":
        raise ContextWindowExceeded("content: kontekst oynasi to'ldi")
    if stop == "refusal":
        raise ClaudeDocsError("content: model so'rovni rad etdi (refusal)")

    text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        logger.error("content: JSON parse xatosi pos=%s len=%d: %.200s", exc.pos, len(text), text)
        raise ClaudeDocsError(f"content: JSON yaroqsiz ({exc})") from exc
    if not isinstance(data, dict):
        raise ClaudeDocsError("content: JSON object kutilgan edi")
    return data


# ------------------------------------------------------------------ 2) render_with_skills
async def _beta_create(client: AsyncAnthropic, **kwargs: Any) -> Any:
    """beta.messages.create; thinking=disabled ni sinaydi, 400 bersa usiz qayta uradi."""
    global _THINKING_PARAM_OK
    if _THINKING_PARAM_OK is not False:
        try:
            resp = await client.beta.messages.create(**kwargs, thinking={"type": "disabled"})
            _THINKING_PARAM_OK = True
            return resp
        except anthropic.BadRequestError as exc:
            if "thinking" not in str(exc).lower():
                raise
            _THINKING_PARAM_OK = False
            logger.warning("thinking=disabled 400 berdi, usiz qayta uriniladi: %s", exc)
    return await client.beta.messages.create(**kwargs)


def _to_plain(obj: Any) -> Any:
    return obj.model_dump() if hasattr(obj, "model_dump") else obj


def _find_file_ids(node: Any, out: list[str]) -> None:
    """Ichma-ich dict/list lardan barcha "file_id" larni yig'adi (rekursiv)."""
    if isinstance(node, dict):
        fid = node.get("file_id")
        if isinstance(fid, str) and fid:
            out.append(fid)
        for v in node.values():
            _find_file_ids(v, out)
    elif isinstance(node, (list, tuple)):
        for v in node:
            _find_file_ids(v, out)


def _file_ids_from_content(content: Any) -> list[str]:
    """BARCHA *_tool_result bloklaridan (bash_/text_editor_/code_execution_) file_id yig'adi."""
    ids: list[str] = []
    for block in content or []:
        plain = _to_plain(block)
        if isinstance(plain, dict) and str(plain.get("type", "")).endswith("_tool_result"):
            _find_file_ids(plain, ids)
    return ids


async def _file_name(client: AsyncAnthropic, file_id: str) -> Optional[str]:
    try:
        meta = await client.beta.files.retrieve_metadata(file_id, betas=FILES_BETAS)
    except anthropic.APIError as exc:
        logger.warning("file metadata olinmadi (%s): %s", file_id, exc)
        return None
    if getattr(meta, "downloadable", True) is False:
        return None
    return getattr(meta, "filename", None)


async def _pick_file(client: AsyncAnthropic, file_ids: list[str], ext: str) -> tuple[str, str]:
    """Yangisidan boshlab qidiradi, faqat kerakli kengaytmalisini oladi."""
    uniq = list(dict.fromkeys(file_ids))
    seen: list[tuple[str, Optional[str]]] = []
    for fid in reversed(uniq):
        name = await _file_name(client, fid)
        seen.append((fid, name))
        if name and name.lower().endswith("." + ext):
            return fid, name
    logger.error("kerakli .%s fayl topilmadi. Mavjud fayllar: %s", ext, seen or "yo'q")
    raise FileNotProduced(f"Skills .{ext} fayl yaratmadi (mavjud: {seen})")


async def _download(client: AsyncAnthropic, file_id: str) -> bytes:
    resp = await client.beta.files.download(file_id, betas=FILES_BETAS)
    data = resp.read()
    if inspect.isawaitable(data):  # SDK versiyasiga qarab sync/async
        data = await data
    return bytes(data)


_MAGIC = {"pdf": b"%PDF", "docx": b"PK", "pptx": b"PK"}


def _skill_plans(ext: str, skill_id: str) -> list[tuple[str, bool]]:
    """
    [(skill, pdf_ga_o'girish_kerakmi)] ro'yxati.
    pptx -> "pptx", docx -> "docx", pdf -> "pdf".
    pdf skill bo'lmasa: skill_id (pptx/docx) bilan yaratib, konteynerning o'zida PDF ga o'giramiz.
    """
    plans: list[tuple[str, bool]] = [(ext, False)]
    if ext == "pdf":
        alt = skill_id if skill_id in ("pptx", "docx") else "docx"
        plans.append((alt, True))
    return plans


def _skills_system(system: str, ext: str, skill: str, convert: bool) -> str:
    parts = [(system or "").strip(), SKILLS_GUARD]
    if convert:
        parts.append(
            f"Avval .{skill} fayl yarat, so'ng 'python scripts/office/soffice.py --headless "
            f"--convert-to pdf <fayl>' bilan PDF ga o'gir. Oxirida faqat .pdf qolsin."
        )
    else:
        parts.append(f"Yakuniy natija: bitta .{ext} fayl.")
    return "\n\n".join(p for p in parts if p)


def _is_skill_error(exc: Exception) -> bool:
    return (
        isinstance(exc, anthropic.APIStatusError)
        and exc.status_code in (400, 404)
        and "skill" in str(exc).lower()
    )


async def _run_skill_plan(
    client: AsyncAnthropic, system: str, user: str, skill: str, convert: bool, ext: str
) -> tuple[bytes, str]:
    sys_prompt = _skills_system(system, ext, skill, convert)
    messages: list[dict[str, Any]] = [{"role": "user", "content": user}]
    container_id: Optional[str] = None
    file_ids: list[str] = []
    totals: dict[str, int] = {}
    t_all = time.perf_counter()
    last_stop: Optional[str] = None

    for turn in range(1, MAX_SKILL_TURNS + 1):
        t0 = time.perf_counter()
        container: dict[str, Any] = {"skills": [{"type": "anthropic", "skill_id": skill, "version": "latest"}]}
        if container_id:
            container["id"] = container_id  # oldingi ish yo'qolmasligi uchun shu konteynerda davom etamiz

        resp = await _beta_create(
            client,
            model=_model(),
            max_tokens=SKILLS_MAX_TOKENS,
            system=sys_prompt,
            messages=messages,
            tools=[CODE_TOOL],
            betas=BETAS,
            container=container,
        )

        # container id ni HAR SAFAR yangilaymiz
        new_id = getattr(getattr(resp, "container", None), "id", None)
        if new_id:
            container_id = new_id

        file_ids.extend(_file_ids_from_content(resp.content))
        usage = _usage_dict(resp.usage)
        _add_usage(totals, usage)
        last_stop = getattr(resp, "stop_reason", None)
        logger.info(
            "skills[%s%s] tur=%d stop_reason=%s usage=%s container=%s dt=%.1fs",
            skill, "->pdf" if convert else "", turn, last_stop, usage, container_id, time.perf_counter() - t0,
        )

        if last_stop == "pause_turn":
            messages.append({"role": "assistant", "content": resp.content})
            continue
        break

    if last_stop == "model_context_window_exceeded" and not file_ids:
        raise ContextWindowExceeded("skills: kontekst oynasi to'ldi, fayl yaratilmadi")

    fid, name = await _pick_file(client, file_ids, ext)
    data = await _download(client, fid)
    if not data.startswith(_MAGIC[ext]):
        raise ClaudeDocsError(f"skills: yuklangan fayl .{ext} formatida emas ({name}, {len(data)} bayt)")
    logger.info(
        "skills[%s] tayyor: %s (%d bayt) stop_reason=%s jami_usage=%s dt=%.1fs",
        skill, name, len(data), last_stop, totals, time.perf_counter() - t_all,
    )
    return data, name


async def render_with_skills(system: str, user: str, skill_id: str, file_ext: str) -> tuple[bytes, str]:
    """
    Skills orqali fayl yaratadi. Skill file_ext ga qarab tanlanadi.
    Qaytaradi: (fayl baytlari, konteynerdagi fayl nomi).
    """
    ext = _norm_ext(file_ext)
    client = get_client()
    plans = _skill_plans(ext, (skill_id or "").strip().lower())
    for idx, (skill, convert) in enumerate(plans):
        try:
            return await _run_skill_plan(client, system, user, skill, convert, ext)
        except anthropic.APIStatusError as exc:
            if idx + 1 < len(plans) and _is_skill_error(exc):
                logger.warning("skill %r ishlamadi (%s), keyingisi sinanadi", skill, exc)
                continue
            raise
    raise ClaudeDocsError("skills: hech bir reja ishlamadi")  # amalda bu yerga kelmaydi


# ------------------------------------------------------------------ 3) render_fallback
NAVY = "17365D"      # to'q ko'k
ACCENT = "A9C4DF"    # aksent (och ko'k)
TEXT_DARK = "1F2937"

_LABELS = {
    "uz": {"contents": "MUNDARIJA", "sources": "FOYDALANILGAN ADABIYOTLAR", "author": "Bajardi",
           "teacher": "Tekshirdi", "group": "Guruh", "subject": "Fan", "topic": "Mavzu", "cont": "davomi"},
    "ru": {"contents": "СОДЕРЖАНИЕ", "sources": "СПИСОК ЛИТЕРАТУРЫ", "author": "Выполнил",
           "teacher": "Проверил", "group": "Группа", "subject": "Предмет", "topic": "Тема", "cont": "продолжение"},
    "en": {"contents": "CONTENTS", "sources": "REFERENCES", "author": "Author",
           "teacher": "Supervisor", "group": "Group", "subject": "Subject", "topic": "Topic", "cont": "cont."},
}

_TEXT_KEYS = ("paragraphs", "text", "content", "body")
_BULLET_KEYS = ("bullets", "points", "items", "key_points")
_SECTION_KEYS = ("chapters", "sections", "parts")
_SUB_KEYS = ("subsections", "subchapters")
_SOURCE_KEYS = ("sources", "references", "bibliography", "literature")


def _txt(v: Any) -> str:
    return "" if v is None else str(v).strip()


def _first(d: dict, keys: tuple[str, ...]) -> Any:
    for k in keys:
        v = d.get(k)
        if v:
            return v
    return None


def _str_list(v: Any) -> list[str]:
    """str / list[str] / list[dict] -> toza list[str]."""
    if v is None:
        return []
    if isinstance(v, str):
        return [p.strip() for p in re.split(r"\n\s*\n", v) if p.strip()]
    if isinstance(v, (list, tuple)):
        out: list[str] = []
        for it in v:
            if isinstance(it, dict):
                s = _txt(it.get("text") or it.get("content") or it.get("title")
                         or " ".join(_txt(x) for x in it.values() if isinstance(x, str)))
            else:
                s = _txt(it)
            if s:
                out.append(s)
        return out
    return [_txt(v)]


def _first_sentence(text: str, limit: int = 150) -> str:
    text = " ".join(text.split())
    m = re.search(r"(?<=[.!?])\s", text)
    s = text[: m.start()] if m else text
    if len(s) > limit:
        s = s[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return s


def _labels(spec: dict) -> dict[str, str]:
    return _LABELS.get(_txt(spec.get("lang") or "uz")[:2].lower(), _LABELS["uz"])


def _meta(spec: dict) -> dict[str, str]:
    g = lambda *keys: _txt(next((spec.get(k) for k in keys if spec.get(k)), ""))  # noqa: E731
    return {
        "title": g("title", "topic") or "Hujjat",
        "subtitle": g("subtitle"),
        "author": g("author", "full_name", "student"),
        "university": g("university"),
        "faculty": g("faculty", "department"),
        "teacher": g("teacher", "supervisor"),
        "group": g("group"),
        "subject": g("subject"),
        "city": g("city"),
        "year": g("year"),
        "kind": g("work_type", "doc_type"),
    }


def _body(d: dict) -> list[str]:
    return _str_list(_first(d, _TEXT_KEYS))


def _slides_raw(spec: dict) -> list[dict]:
    """spec["slides"] ni normallashtiradi (bo'lmasa bo'sh ro'yxat)."""
    raw = spec.get("slides")
    out: list[dict] = []
    if not isinstance(raw, list):
        return out
    for s in raw:
        if isinstance(s, str):
            out.append({"title": s, "bullets": [], "notes": ""})
        elif isinstance(s, dict):
            bullets = _str_list(_first(s, _BULLET_KEYS)) or _body(s)
            out.append({
                "title": _txt(s.get("title") or s.get("heading")),
                "bullets": bullets,
                "notes": _txt(s.get("notes") or s.get("speaker_notes")),
            })
    return out


def _sections_raw(spec: dict) -> list[dict]:
    """spec dagi bob/bo'limlarni normallashtiradi (bo'lmasa bo'sh ro'yxat)."""
    raw = _first(spec, _SECTION_KEYS)
    out: list[dict] = []
    if not isinstance(raw, list):
        return out
    for s in raw:
        if isinstance(s, str):
            out.append({"title": s, "paragraphs": [], "bullets": [], "subsections": []})
            continue
        if not isinstance(s, dict):
            continue
        subs = []
        for sub in _first(s, _SUB_KEYS) or []:
            if isinstance(sub, dict):
                subs.append({"title": _txt(sub.get("title") or sub.get("heading")),
                             "paragraphs": _body(sub), "bullets": _str_list(_first(sub, _BULLET_KEYS))})
            elif isinstance(sub, str):
                subs.append({"title": "", "paragraphs": [sub], "bullets": []})
        out.append({
            "title": _txt(s.get("title") or s.get("heading") or s.get("name")),
            "paragraphs": _body(s),
            "bullets": _str_list(_first(s, _BULLET_KEYS)),
            "subsections": subs,
        })
    return out


def _norm_slides(spec: dict) -> list[dict]:
    slides = _slides_raw(spec)
    if slides:
        # Birinchi slayd bo'sh (faqat sarlavha) bo'lsa — bu titul; biz o'zimiz titul yasaymiz
        if not slides[0]["bullets"]:
            slides = slides[1:]
        return slides
    for sec in _sections_raw(spec):
        bl = list(sec["bullets"]) or [_first_sentence(p) for p in sec["paragraphs"]][:6]
        for sub in sec["subsections"]:
            if len(bl) >= 7:
                break
            bl.append(sub["title"] or _first_sentence((sub["paragraphs"] or [""])[0]))
        slides.append({"title": sec["title"], "bullets": [b for b in bl if b], "notes": ""})
    return slides


def _norm_sections(spec: dict) -> list[dict]:
    secs = _sections_raw(spec)
    if secs:
        return secs
    return [
        {"title": s["title"], "paragraphs": [], "bullets": s["bullets"], "subsections": []}
        for s in _slides_raw(spec)
    ]


def _norm_sources(spec: dict) -> list[str]:
    return _str_list(_first(spec, _SOURCE_KEYS))


def _chunk_bullets(bullets: list[str], max_items: int = 6, max_chars: int = 650) -> list[list[str]]:
    """Slayddan toshib ketmasligi uchun bandlarni bo'laklaydi."""
    chunks: list[list[str]] = []
    cur: list[str] = []
    size = 0
    for b in bullets:
        if cur and (len(cur) >= max_items or size + len(b) > max_chars):
            chunks.append(cur)
            cur, size = [], 0
        cur.append(b)
        size += len(b)
    if cur or not chunks:
        chunks.append(cur)
    return chunks


def _title_lines(m: dict[str, str], L: dict[str, str]) -> list[str]:
    """Titul slayd / sahifadagi qo'shimcha qatorlar."""
    lines = [m["subtitle"]]
    if m["author"]:
        lines.append(f"{L['author']}: {m['author']}")
    if m["teacher"]:
        lines.append(f"{L['teacher']}: {m['teacher']}")
    if m["group"]:
        lines.append(f"{L['group']}: {m['group']}")
    if m["university"]:
        lines.append(m["university"])
    cy = ", ".join(x for x in (m["city"], m["year"]) if x)
    if cy:
        lines.append(cy)
    return [x for x in lines if x]


# ---------------------------------------------------------------- PPTX (python-pptx)
def _render_pptx(spec: dict) -> bytes:
    from lxml import etree
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.oxml.ns import qn
    from pptx.util import Inches, Pt

    m, L = _meta(spec), _labels(spec)
    rgb = RGBColor.from_string
    FONT = "Calibri"

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)   # 16:9
    prs.core_properties.title = m["title"]
    prs.core_properties.author = m["author"]

    def fill_text(tf, lines, size, color, bold=False, align=PP_ALIGN.LEFT, space_after=0, bullet=False):
        tf.word_wrap = True
        for i, line in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align
            if space_after:
                p.space_after = Pt(space_after)
            r = p.add_run()
            r.text = line
            r.font.size, r.font.bold, r.font.name = Pt(size), bold, FONT
            r.font.color.rgb = rgb(color)
            if bullet:  # haqiqiy bullet (matndagi "•" emas)
                pPr = p._p.get_or_add_pPr()
                pPr.set("marL", "342900")
                pPr.set("indent", "-342900")
                etree.SubElement(pPr, qn("a:buChar")).set("char", "•")

    def to_back(slide, shape):
        tree = slide.shapes._spTree
        tree.remove(shape._element)
        tree.insert(2, shape._element)

    def rect(slide, x, y, w, h, color):
        shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
        shp.fill.solid()
        shp.fill.fore_color.rgb = rgb(color)
        shp.line.fill.background()
        return shp

    # --- titul slayd
    s = prs.slides.add_slide(prs.slide_layouts[0])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = rgb(NAVY)
    t = s.shapes.title
    t.left, t.top, t.width, t.height = Inches(0.9), Inches(1.6), Inches(11.5), Inches(2.3)
    t.text_frame.vertical_anchor = MSO_ANCHOR.BOTTOM
    tsize = 44 if len(m["title"]) < 60 else 34 if len(m["title"]) < 110 else 28
    fill_text(t.text_frame, [m["title"]], tsize, "FFFFFF", bold=True)
    rect(s, Inches(0.9), Inches(4.05), Inches(2.2), Inches(0.07), ACCENT)
    sub = s.placeholders[1]
    sub.left, sub.top, sub.width, sub.height = Inches(0.9), Inches(4.3), Inches(11.5), Inches(2.6)
    sub.text_frame.vertical_anchor = MSO_ANCHOR.TOP
    fill_text(sub.text_frame, _title_lines(m, L) or [" "], 20, ACCENT, space_after=6)

    # --- kontent slaydlar
    def content_slide(title: str, bullets: list[str], notes: str, number: int):
        sl = prs.slides.add_slide(prs.slide_layouts[5])
        band = rect(sl, 0, 0, prs.slide_width, Inches(1.25), NAVY)
        rect(sl, 0, Inches(1.25), prs.slide_width, Inches(0.07), ACCENT)
        to_back(sl, band)
        tt = sl.shapes.title
        tt.left, tt.top, tt.width, tt.height = Inches(0.6), Inches(0.1), Inches(12.1), Inches(1.05)
        tt.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        ts = 30 if len(title) <= 55 else 26 if len(title) <= 85 else 22
        fill_text(tt.text_frame, [title], ts, "FFFFFF", bold=True)

        box = sl.shapes.add_textbox(Inches(0.7), Inches(1.65), Inches(11.9), Inches(5.1))
        total = sum(len(b) for b in bullets)
        size = 24 if total < 350 else 22 if total < 480 else 20 if total < 620 else 18
        fill_text(box.text_frame, bullets or [" "], size, TEXT_DARK, space_after=12, bullet=bool(bullets))

        num = sl.shapes.add_textbox(Inches(12.0), Inches(6.95), Inches(1.0), Inches(0.4))
        fill_text(num.text_frame, [str(number)], 12, "6B7280", align=PP_ALIGN.RIGHT)
        if notes:
            sl.notes_slide.notes_text_frame.text = notes

    n = 1
    for sl_data in _norm_slides(spec):
        chunks = _chunk_bullets(sl_data["bullets"])
        for i, chunk in enumerate(chunks):
            n += 1
            title = sl_data["title"] or m["title"]
            if i:
                title = f"{title} ({L['cont']})"
            content_slide(title, chunk, sl_data["notes"] if i == 0 else "", n)

    sources = _norm_sources(spec)
    for i, chunk in enumerate(_chunk_bullets(sources, max_items=8, max_chars=900) if sources else []):
        n += 1
        content_slide(L["sources"].capitalize() + (f" ({L['cont']})" if i else ""), chunk, "", n)

    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()


# ---------------------------------------------------------------- DOCX (python-docx)
def _render_docx(spec: dict) -> bytes:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    m, L = _meta(spec), _labels(spec)
    FONT = "Times New Roman"
    doc = Document()
    doc.core_properties.title = m["title"]
    doc.core_properties.author = m["author"]

    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)  # A4
    sec.left_margin, sec.right_margin = Cm(3.0), Cm(1.5)
    sec.top_margin = sec.bottom_margin = Cm(2.0)
    sec.different_first_page_header_footer = True         # titulda raqam yo'q

    def style_font(style, size, bold=None, color=None):
        style.font.name, style.font.size = FONT, Pt(size)
        if bold is not None:
            style.font.bold = bold
        if color is not None:
            style.font.color.rgb = color
        rpr = style.element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.append(rfonts)
        for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if rfonts.get(qn(attr)) is not None:
                del rfonts.attrib[qn(attr)]
        for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rfonts.set(qn(attr), FONT)

    black = RGBColor(0, 0, 0)
    normal = doc.styles["Normal"]
    style_font(normal, 14)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(0)
    for name, align in (("Heading 1", WD_ALIGN_PARAGRAPH.CENTER), ("Heading 2", WD_ALIGN_PARAGRAPH.LEFT)):
        st = doc.styles[name]
        style_font(st, 14, bold=True, color=black)
        st.paragraph_format.alignment = align
        st.paragraph_format.line_spacing = 1.5
        st.paragraph_format.space_before = Pt(12 if name == "Heading 1" else 6)
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.keep_with_next = True
    style_font(doc.styles["List Bullet"], 14)

    def para(text="", align=WD_ALIGN_PARAGRAPH.JUSTIFY, bold=False, size=None, first_indent=True,
             before=0, after=0, style=None):
        p = doc.add_paragraph(style=style)
        p.alignment = align
        pf = p.paragraph_format
        pf.space_before, pf.space_after = Pt(before), Pt(after)
        if first_indent:
            pf.first_line_indent = Cm(1.25)
        if text:
            r = p.add_run(text)
            r.bold = bold
            if size:
                r.font.size = Pt(size)
        return p

    def page_break():
        doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    center = WD_ALIGN_PARAGRAPH.CENTER

    # --- titul sahifa
    if m["university"]:
        para(m["university"].upper(), center, bold=True, first_indent=False)
    if m["faculty"]:
        para(m["faculty"], center, first_indent=False)
    if m["kind"]:
        para(m["kind"].upper(), center, bold=True, size=20, first_indent=False, before=110)
    para(m["title"], center, bold=True, size=18, first_indent=False, before=18 if m["kind"] else 120)
    if m["subtitle"]:
        para(m["subtitle"], center, first_indent=False)
    block = [(L["author"], m["author"]), (L["group"], m["group"]),
             (L["subject"], m["subject"]), (L["teacher"], m["teacher"])]
    first = True
    for label, val in block:
        if val:
            p = para(f"{label}: {val}", WD_ALIGN_PARAGRAPH.RIGHT, first_indent=False, before=90 if first else 0)
            first = False
    cy = ", ".join(x for x in (m["city"], m["year"]) if x)
    if cy:
        para(cy, center, first_indent=False, before=90 if first else 60)
    page_break()

    sections = _norm_sections(spec)

    # --- mundarija (sahifa raqamisiz, oddiy ro'yxat)
    doc.add_paragraph(L["contents"], style="Heading 1")
    for s in sections:
        para(s["title"], WD_ALIGN_PARAGRAPH.LEFT, first_indent=False)
        for sub in s["subsections"]:
            if sub["title"]:
                p = para(sub["title"], WD_ALIGN_PARAGRAPH.LEFT, first_indent=False)
                p.paragraph_format.left_indent = Cm(1.0)
    if _norm_sources(spec):
        para(L["sources"].capitalize(), WD_ALIGN_PARAGRAPH.LEFT, first_indent=False)
    page_break()

    # --- asosiy matn
    def write_block(item: dict) -> None:
        for t in item.get("paragraphs", []):
            para(t)
        for b in item.get("bullets", []):
            p = doc.add_paragraph(b, style="List Bullet")
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for s in sections:
        if s["title"]:
            doc.add_paragraph(s["title"], style="Heading 1")
        write_block(s)
        for sub in s["subsections"]:
            if sub["title"]:
                doc.add_paragraph(sub["title"], style="Heading 2")
            write_block(sub)

    # --- manbalar
    sources = _norm_sources(spec)
    if sources:
        doc.add_paragraph(L["sources"], style="Heading 1")
        for i, src in enumerate(sources, 1):
            para(f"{i}. {src}", WD_ALIGN_PARAGRAPH.LEFT, first_indent=False)

    # --- pastki kolontitul: sahifa raqami (PAGE maydoni)
    fp = sec.footer.paragraphs[0]
    fp.alignment = center
    run = fp.add_run()
    for kind, instr in (("begin", None), (None, " PAGE "), ("end", None)):
        if instr:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = instr
        else:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        run._r.append(el)
    run.font.name, run.font.size = FONT, Pt(12)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


# ---------------------------------------------------------------- PDF (reportlab)
class _Fonts(NamedTuple):
    regular: str
    bold: str
    italic: str
    bolditalic: str
    unicode_ok: bool


# (regular, bold, italic, bolditalic) fayl yo'llari. Birinchi mos (lotin ʻʼ + kirill bor) shrift olinadi.
_FONT_DIR_LOCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
_SERIF_CANDIDATES = [
    tuple(f"/usr/share/fonts/truetype/liberation/LiberationSerif-{s}.ttf" for s in ("Regular", "Bold", "Italic", "BoldItalic")),
    ("C:/Windows/Fonts/times.ttf", "C:/Windows/Fonts/timesbd.ttf", "C:/Windows/Fonts/timesi.ttf", "C:/Windows/Fonts/timesbi.ttf"),
    tuple(f"/Library/Fonts/Times New Roman{s}.ttf" for s in ("", " Bold", " Italic", " Bold Italic")),
    tuple(f"/usr/share/fonts/truetype/dejavu/DejaVuSerif{s}.ttf" for s in ("", "-Bold", "-Italic", "-BoldItalic")),
    tuple(os.path.join(_FONT_DIR_LOCAL, f"DejaVuSerif{s}.ttf") for s in ("", "-Bold", "-Italic", "-BoldItalic")),
]
_SANS_CANDIDATES = [
    tuple(f"/usr/share/fonts/truetype/liberation/LiberationSans-{s}.ttf" for s in ("Regular", "Bold", "Italic", "BoldItalic")),
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/ariali.ttf", "C:/Windows/Fonts/arialbi.ttf"),
    tuple(f"/Library/Fonts/Arial{s}.ttf" for s in ("", " Bold", " Italic", " Bold Italic")),
    tuple(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{s}.ttf" for s in ("", "-Bold", "-Oblique", "-BoldOblique")),
    tuple(os.path.join(_FONT_DIR_LOCAL, f"DejaVuSans{s}.ttf") for s in ("", "-Bold", "-Oblique", "-BoldOblique")),
]
_FONT_PROBE = "oʻgʻʼ‘’“”–—№ўқғҳабвгдеёжз"   # o'zbek lotin/kirill uchun kerakli belgilar
_FONT_CACHE: dict[str, _Fonts] = {}


def _pdf_fonts(kind: str) -> _Fonts:
    """Unicode (oʻ, gʻ, kirill) ni qo'llaydigan TTF ni ro'yxatdan o'tkazadi."""
    if kind in _FONT_CACHE:
        return _FONT_CACHE[kind]
    from reportlab.lib.fonts import addMapping  # noqa: F401  (registerFontFamily ichida ishlatiladi)
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    base = f"Doc{kind.title()}"
    for files in (_SERIF_CANDIDATES if kind == "serif" else _SANS_CANDIDATES):
        if not os.path.isfile(files[0]):
            continue
        try:
            reg = TTFont(base, files[0])
            if any(ord(ch) not in reg.face.charToGlyph for ch in _FONT_PROBE):
                continue
            pdfmetrics.registerFont(reg)
            names = [base]
            for suffix, path in zip(("Bold", "Italic", "BoldItalic"), files[1:]):
                name = f"{base}-{suffix}"
                pdfmetrics.registerFont(TTFont(name, path if os.path.isfile(path) else files[0]))
                names.append(name)
            pdfmetrics.registerFontFamily(base, normal=names[0], bold=names[1], italic=names[2], boldItalic=names[3])
            _FONT_CACHE[kind] = _Fonts(*names, True)
            return _FONT_CACHE[kind]
        except Exception as exc:  # noqa: BLE001
            logger.warning("shrift %s yuklanmadi: %s", files[0], exc)
    logger.error("Unicode TTF shrift topilmadi — Helvetica ishlatiladi (o'zbek/kirill belgilar yo'qoladi). "
                 "bot/services/fonts/ ichiga DejaVuSerif*.ttf / DejaVuSans*.ttf qo'ying.")
    _FONT_CACHE[kind] = _Fonts("Helvetica", "Helvetica-Bold", "Helvetica-Oblique", "Helvetica-BoldOblique", False)
    return _FONT_CACHE[kind]


_LATIN_MAP = str.maketrans({"ʻ": "'", "ʼ": "'", "‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-", "№": "No"})


def _pdf_text(text: str, fonts: _Fonts) -> str:
    """Paragraph uchun XML-escape (+ Unicode shrift bo'lmasa lotin-1 ga moslash)."""
    if not fonts.unicode_ok:
        text = text.translate(_LATIN_MAP).encode("latin-1", "replace").decode("latin-1")
    return _xml_escape(text)


def _render_pdf_document(spec: dict) -> bytes:
    """Referat / kurs ishi / hujjat / esse: docx tuzilishining PDF varianti."""
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

    m, L = _meta(spec), _labels(spec)
    F = _pdf_fonts("serif")
    P = lambda t: _pdf_text(t, F)  # noqa: E731

    base = ParagraphStyle("base", fontName=F.regular, fontSize=14, leading=21)
    body = ParagraphStyle("body", parent=base, alignment=TA_JUSTIFY, firstLineIndent=1.25 * cm)
    bullet = ParagraphStyle("bullet", parent=base, alignment=TA_JUSTIFY, leftIndent=1.25 * cm, bulletIndent=0.5 * cm, bulletFontSize=14)
    plain = ParagraphStyle("plain", parent=base, alignment=TA_LEFT)
    h1 = ParagraphStyle("h1", parent=base, fontName=F.bold, alignment=TA_CENTER,
                        spaceBefore=12, spaceAfter=10, keepWithNext=1)
    h2 = ParagraphStyle("h2", parent=base, fontName=F.bold, alignment=TA_LEFT,
                        spaceBefore=8, spaceAfter=6, keepWithNext=1)
    ctr = ParagraphStyle("ctr", parent=base, alignment=TA_CENTER)
    right = ParagraphStyle("right", parent=base, alignment=TA_RIGHT)

    story: list[Any] = []

    # --- titul sahifa
    if m["university"]:
        story.append(Paragraph(f"<b>{P(m['university'].upper())}</b>", ctr))
    if m["faculty"]:
        story.append(Paragraph(P(m["faculty"]), ctr))
    story.append(Spacer(1, 3.5 * cm if m["kind"] else 4.5 * cm))
    if m["kind"]:
        story.append(Paragraph(f"<b>{P(m['kind'].upper())}</b>",
                               ParagraphStyle("kind", parent=ctr, fontSize=20, leading=28)))
        story.append(Spacer(1, 0.6 * cm))
    story.append(Paragraph(f"<b>{P(m['title'])}</b>", ParagraphStyle("ttl", parent=ctr, fontSize=18, leading=26)))
    if m["subtitle"]:
        story.append(Paragraph(P(m["subtitle"]), ctr))
    story.append(Spacer(1, 3.5 * cm))
    for label, val in ((L["author"], m["author"]), (L["group"], m["group"]),
                       (L["subject"], m["subject"]), (L["teacher"], m["teacher"])):
        if val:
            story.append(Paragraph(P(f"{label}: {val}"), right))
    cy = ", ".join(x for x in (m["city"], m["year"]) if x)
    if cy:
        story.append(Spacer(1, 3.0 * cm))
        story.append(Paragraph(P(cy), ctr))
    story.append(PageBreak())

    # --- mundarija (oddiy ro'yxat)
    sections = _norm_sections(spec)
    sources = _norm_sources(spec)
    story.append(Paragraph(P(L["contents"]), h1))
    for s in sections:
        story.append(Paragraph(P(s["title"]), plain))
        for sub in s["subsections"]:
            if sub["title"]:
                story.append(Paragraph(P(sub["title"]),
                                       ParagraphStyle("toc2", parent=plain, leftIndent=1.0 * cm)))
    if sources:
        story.append(Paragraph(P(L["sources"].capitalize()), plain))
    story.append(PageBreak())

    # --- asosiy matn
    def block(item: dict) -> None:
        for t in item.get("paragraphs", []):
            story.append(Paragraph(P(t), body))
        for b in item.get("bullets", []):
            story.append(Paragraph(P(b), bullet, bulletText="•"))

    for s in sections:
        if s["title"]:
            story.append(Paragraph(P(s["title"]), h1))
        block(s)
        for sub in s["subsections"]:
            if sub["title"]:
                story.append(Paragraph(P(sub["title"]), h2))
            block(sub)

    if sources:
        story.append(Paragraph(P(L["sources"]), h1))
        for i, src in enumerate(sources, 1):
            story.append(Paragraph(P(f"{i}. {src}"), plain))

    def page_no(canvas, doc):  # titul sahifada raqam yo'q (faqat onLaterPages)
        canvas.saveState()
        canvas.setFont(F.regular, 12)
        canvas.drawCentredString(A4[0] / 2, 1.0 * cm, str(doc.page))
        canvas.restoreState()

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=3 * cm, rightMargin=1.5 * cm,
                            topMargin=2 * cm, bottomMargin=2 * cm, title=m["title"], author=m["author"])
    doc.build(story, onFirstPage=lambda c, d: None, onLaterPages=page_no)
    return buf.getvalue()


def _render_pdf_slides(spec: dict) -> bytes:
    """Slaydlar PDF sahifa sifatida (16:9, har slayd = bitta sahifa)."""
    from reportlab.lib.colors import HexColor, white
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfgen import canvas
    from reportlab.platypus import Paragraph

    m, L = _meta(spec), _labels(spec)
    F = _pdf_fonts("sans")
    P = lambda t: _pdf_text(t, F)  # noqa: E731
    W, H = 960.0, 540.0
    navy, accent, dark = HexColor("#" + NAVY), HexColor("#" + ACCENT), HexColor("#" + TEXT_DARK)

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(W, H))
    c.setTitle(m["title"])
    c.setAuthor(m["author"])

    def fit(text: str, font: str, color, width: float, max_h: float, sizes: tuple[int, ...], **kw):
        """Matn sig'adigan eng katta shriftni tanlaydi."""
        for sz in sizes:
            st = ParagraphStyle("f", fontName=font, fontSize=sz, leading=sz * 1.22, textColor=color, **kw)
            p = Paragraph(P(text), st)
            _, h = p.wrap(width, 10_000)
            if h <= max_h:
                return p, h
        return p, h  # eng kichigi ham sig'masa ham chizamiz

    # --- titul sahifa
    c.setFillColor(navy)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    tp, th = fit(m["title"], F.bold, white, W - 120, 190, (44, 38, 32, 28, 24))
    ty = H - 130 - th
    tp.drawOn(c, 60, ty)
    c.setFillColor(accent)
    c.rect(60, ty - 22, 130, 5, stroke=0, fill=1)
    y = ty - 48
    for line in _title_lines(m, L):
        lp, lh = fit(line, F.regular, accent, W - 120, 60, (20, 18, 16))
        lp.drawOn(c, 60, y - lh)
        y -= lh + 6
    c.showPage()

    # --- kontent sahifalar
    def content_page(title: str, bullets: list[str], number: int) -> None:
        c.setFillColor(navy)
        c.rect(0, H - 90, W, 90, stroke=0, fill=1)
        c.setFillColor(accent)
        c.rect(0, H - 95, W, 5, stroke=0, fill=1)
        tpar, th_ = fit(title, F.bold, white, W - 100, 76, (30, 26, 22, 18))
        tpar.drawOn(c, 50, H - 90 + (90 - th_) / 2)

        top, bottom, width = H - 125, 50.0, W - 110
        chosen: list[tuple[Paragraph, float]] = []
        for sz in (24, 22, 20, 18, 16, 14):
            st = ParagraphStyle("b", fontName=F.regular, fontSize=sz, leading=sz * 1.25, textColor=dark,
                                leftIndent=22, bulletIndent=4, bulletFontName=F.regular, bulletFontSize=sz)
            items = []
            for b in bullets:
                p = Paragraph(P(b), st, bulletText="•")
                _, h = p.wrap(width, 10_000)
                items.append((p, h))
            chosen = items
            if sum(h for _, h in items) + 12 * max(len(items) - 1, 0) <= top - bottom:
                break
        y_ = top
        for p, h in chosen:
            p.drawOn(c, 55, y_ - h)
            y_ -= h + 12
        c.setFillColor(HexColor("#6B7280"))
        c.setFont(F.regular, 12)
        c.drawRightString(W - 30, 22, str(number))
        c.showPage()

    n = 1
    for sl in _norm_slides(spec):
        for i, chunk in enumerate(_chunk_bullets(sl["bullets"])):
            n += 1
            title = sl["title"] or m["title"]
            content_page(f"{title} ({L['cont']})" if i else title, chunk, n)

    sources = _norm_sources(spec)
    if sources:
        for i, chunk in enumerate(_chunk_bullets(sources, max_items=8, max_chars=900)):
            n += 1
            content_page(L["sources"].capitalize() + (f" ({L['cont']})" if i else ""), chunk, n)

    c.save()
    return buf.getvalue()


def render_fallback(spec: dict, file_ext: str) -> bytes:
    """
    Skills ishlamasa: spec dan to'g'ridan-to'g'ri fayl yasaydi.
      pptx -> python-pptx (16:9, #17365D + #A9C4DF)
      docx -> python-docx (Times New Roman 14, 1.5 qator, titul + boblar + manbalar)
      pdf  -> reportlab: spec da "slides" bo'lsa slaydlar PDF sahifa sifatida,
              aks holda docx tuzilishidagi rasmiy hujjat.
    """
    ext = _norm_ext(file_ext)
    t0 = time.perf_counter()
    if ext == "pptx":
        data = _render_pptx(spec)
    elif ext == "docx":
        data = _render_docx(spec)
    else:
        data = _render_pdf_slides(spec) if _slides_raw(spec) else _render_pdf_document(spec)
    logger.info("fallback[%s]: %d bayt, dt=%.1fs", ext, len(data), time.perf_counter() - t0)
    return data


# ------------------------------------------------------------------ 4) generate
def _safe_part(value: Any, default: str, limit: int = 60) -> str:
    s = re.sub(r"[ʻʼ'‘’`]", "", _txt(value))   # o'zbekcha tutuq belgilari
    s = re.sub(r"\s+", "_", s)
    s = re.sub(r"[^\w\-.]", "", s, flags=re.UNICODE).strip("._-")   # ʻ, ', / va h.k. olib tashlanadi
    s = re.sub(r"_+", "_", s)[:limit].strip("._-")
    return s or default


def _build_filename(order: dict, ext: str) -> str:
    """Ikkala yo'lda ham bir xil: {author}_{topic}.{ext}"""
    author = order.get("author") or order.get("full_name") or order.get("name")
    topic = order.get("topic") or order.get("title") or order.get("mavzu")
    return f"{_safe_part(author, 'Foydalanuvchi')}_{_safe_part(topic, 'Hujjat')}.{ext}"


def _spec_with_order(order: dict, content: dict) -> dict:
    """Zaxira renderer uchun order dagi titul ma'lumotlarini kontentga qo'shadi (kontent ustun)."""
    spec = dict(content)
    for k, v in (order or {}).items():
        if isinstance(v, (str, int)) and not isinstance(v, bool) and k not in spec:
            spec[k] = v
    return spec


async def generate(
    order: dict,
    content_system: str,
    content_user: str,
    schema: dict,
    skills_system: str,
    skills_user: str,
    skill_id: str,
    file_ext: str,
) -> tuple[bytes, str]:
    """
    Orkestrator: make_content_json -> render_with_skills (190s) -> xato bo'lsa render_fallback.
    file_ext ("pptx"/"docx"/"pdf") foydalanuvchi tanlovi bo'yicha — aynan shu fayl chiqadi.
    Fayl nomi ikkala yo'lda ham: {author}_{topic}.{file_ext}
    """
    ext = _norm_ext(file_ext)
    filename = _build_filename(order or {}, ext)
    t_all = time.perf_counter()

    # 1-bosqich: kontent (Structured Outputs)
    t0 = time.perf_counter()
    try:
        content = await make_content_json(content_system, content_user, schema)
    except Exception:
        logger.exception("generate: kontent bosqichi xato berdi")
        raise
    logger.info("generate: 1/2 kontent tayyor dt=%.1fs", time.perf_counter() - t0)

    # 2-bosqich: Skills (timeout bilan)
    t0 = time.perf_counter()
    try:
        data, skills_name = await asyncio.wait_for(
            render_with_skills(skills_system, skills_user, skill_id, ext),
            timeout=SKILLS_TIMEOUT,
        )
        logger.info("generate: 2/2 skills OK (%s) dt=%.1fs, jami=%.1fs",
                    skills_name, time.perf_counter() - t0, time.perf_counter() - t_all)
        return data, filename          # skills dagi meta.filename ishlatilmaydi
    except Exception as exc:  # noqa: BLE001  (TimeoutError ham shu yerda)
        logger.warning("generate: skills muvaffaqiyatsiz (%s: %s) dt=%.1fs -> zaxira renderer",
                       type(exc).__name__, exc, time.perf_counter() - t0)

    # 3-bosqich: zaxira renderer (bloklovchi kod — alohida oqimda)
    t0 = time.perf_counter()
    try:
        data = await asyncio.to_thread(render_fallback, _spec_with_order(order or {}, content), ext)
    except Exception as exc:
        logger.exception("generate: zaxira renderer ham xato berdi")
        raise ClaudeDocsError(f"Fayl yaratib bo'lmadi: {exc}") from exc
    logger.info("generate: zaxira OK dt=%.1fs, jami=%.1fs", time.perf_counter() - t0, time.perf_counter() - t_all)
    return data, filename

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
import os, re, traceback

def _hex(v):
    if isinstance(v, tuple): return RGBColor(*v)
    v=str(v).lstrip("#")
    return RGBColor(int(v[0:2],16), int(v[2:4],16), int(v[4:6],16))

STYLES_COLORS={
 "toq_kok":{"bg":"0F2A44","accent":"F59E0B"},
 "yashil":{"bg":"14532D","accent":"F59E0B"},
 "qizil":{"bg":"7F1D1D","accent":"F59E0B"},
 "binafsha":{"bg":"4C1D95","accent":"F59E0B"},
}

def _tb(s, x, y, w, h, text, sz=14, bold=False, color=(30,41,59), align=PP_ALIGN.LEFT):
    txBox=s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf=txBox.text_frame; tf.word_wrap=True
    p=tf.paragraphs[0]; p.text=str(text or ""); p.font.size=Pt(sz); p.font.bold=bold; p.font.color.rgb=_hex(color) if isinstance(color,str) else RGBColor(*color); p.alignment=align
    return tf

def _rect(s, x, y, w, h, fill, line=None):
    shp=s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid(); shp.fill.fore_color.rgb=_hex(fill) if isinstance(fill,str) else RGBColor(*fill)
    shp.line.fill.background()
    shp.shadow.inherit=False
    return shp

def _add_animation(prs):
    from pptx.oxml.ns import qn
    from lxml import etree
    for slide in prs.slides:
        timing=slide._element.find(qn('p:timing'))
        if timing is not None: continue
        timing=etree.SubElement(slide._element, qn('p:timing'))
        tnLst=etree.SubElement(timing, qn('p:tnLst'))
        par=etree.SubElement(tnLst, qn('p:par'))
        cTn=etree.SubElement(par, qn('p:cTn'), {'id':'1','dur':'indefinite','restart':'never','fill':'hold'})
        etree.SubElement(cTn, qn('p:stCondLst')).append(etree.Element(qn('p:cond'), {'delay':'indefinite'}))
        child=etree.SubElement(cTn, qn('p:childTnLst'))
        seq=etree.SubElement(child, qn('p:seq'), {'concurrent':'1','nextAc':'seek'})
        cTn2=etree.SubElement(seq, qn('p:cTn'), {'id':'2','dur':'indefinite','restart':'never','fill':'hold','nodeType':'clickEffect'})
        etree.SubElement(cTn2, qn('p:stCondLst')).append(etree.Element(qn('p:cond'), {'delay':'0'}))
        etree.SubElement(cTn2, qn('p:childTnLst'))

def _build_minimal(topic, author, fan, slides_data, out_path):
    prs=Presentation(); prs.slide_width=Inches(13.33); prs.slide_height=Inches(7.5)
    s=prs.slides.add_slide(prs.slide_layouts[6])
    _rect(s,0,0,13.33,7.5,"0F2A44")
    _tb(s,0.7,1.0,11.9,1.5,topic,sz=40,bold=True,color=(255,255,255))
    _tb(s,0.7,3.0,11.9,0.8,fan or "",sz=18,color=(203,213,225))
    _tb(s,0.7,4.0,11.9,0.6,f"Muallif: {author}",sz=16,color=(255,255,255))
    for item in (slides_data or [])[:15]:
        s2=prs.slides.add_slide(prs.slide_layouts[6])
        _rect(s2,0,0,13.33,7.5,"F8FAFC")
        _tb(s2,0.6,0.4,12.1,0.8,str(item.get("title","Slayd")),sz=26,bold=True)
        y=1.4
        for b in (item.get("bullets") or [])[:5]:
            _tb(s2,0.6,y,12.1,0.6,f"\u2022  {b}",sz=14); y+=0.7
        for c in (item.get("cards") or [])[:4]:
            _tb(s2,0.6,y,12.1,0.6,f"\u2022  {c.get('head','')}: {c.get('body','')}",sz=14); y+=0.7
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True); prs.save(out_path)
    print(f"PPTX SAQLANDI (minimal): {out_path}")
    return out_path

def _build_main(topic, author, fan, slides_data, style_key, design_key, out_path, meta=None):
    meta=meta or {}
    raw=STYLES_COLORS.get(style_key, STYLES_COLORS["toq_kok"])
    NAVY=raw["bg"]; ACCENT=raw["accent"]
    prs=Presentation(); prs.slide_width=Inches(13.33); prs.slide_height=Inches(7.5)
    # 1. TITUL
    s=prs.slides.add_slide(prs.slide_layouts[6])
    _rect(s,0,0,13.33,7.5,NAVY)
    _rect(s,0,0,0.18,7.5,ACCENT)
    _tb(s,0.8,0.5,11.9,0.5,str(meta.get("university","") or ""),sz=13,color=(203,213,225))
    _tb(s,0.8,1.4,11.9,1.8,str(topic),sz=40,bold=True,color=(255,255,255))
    _tb(s,0.8,3.3,11.9,0.6,str(fan or ""),sz=18,color=(203,213,225))
    _tb(s,0.8,4.4,11.9,0.5,f"Muallif: {author}",sz=16,color=(255,255,255))
    _tb(s,0.8,5.0,11.9,0.5,f"Guruh: {meta.get('group','')}   O\u2019qituvchi: {meta.get('teacher','')}",sz=14,color=(203,213,225))
    _tb(s,0.8,5.6,11.9,0.5,f"Fakultet: {meta.get('faculty','')}",sz=13,color=(203,213,225))
    # 2. REJA
    s=prs.slides.add_slide(prs.slide_layouts[6])
    _rect(s,0,0,13.33,7.5,"F8FAFC")
    _rect(s,0,0,13.33,1.1,NAVY)
    _tb(s,0.6,0.25,12.1,0.7,"Taqdimot rejasi",sz=26,bold=True,color=(255,255,255))
    y=1.5
    for i, item in enumerate((slides_data or [])[:10]):
        _tb(s,0.8,y,12.0,0.5,f"{i+1}. {item.get('title','')}",sz=15); y+=0.55
    # 3.. QOLGAN SLAYDLAR
    for item in (slides_data or []):
        s=prs.slides.add_slide(prs.slide_layouts[6])
        _rect(s,0,0,13.33,7.5,"FFFFFF")
        _rect(s,0,0,13.33,1.1,NAVY)
        _tb(s,0.6,0.25,12.1,0.7,str(item.get("title","Slayd")),sz=24,bold=True,color=(255,255,255))
        if item.get("subtitle"):
            _tb(s,0.6,1.35,12.1,0.7,str(item.get("subtitle")),sz=15,color=(100,116,139))
        y=2.2
        for b in (item.get("bullets") or [])[:6]:
            _tb(s,0.8,y,12.0,0.6,f"\u2022  {b}",sz=15); y+=0.6
        for c in (item.get("cards") or [])[:4]:
            _rect(s,0.8,y,11.7,0.7,"F1F5F9")
            _tb(s,1.0,y+0.12,11.3,0.5,f"{c.get('head','')}: {c.get('body','')}",sz=14,bold=False); y+=0.85
        if item.get("formula"):
            _rect(s,0.8,y,11.7,0.8,"FEF3C7")
            _tb(s,1.0,y+0.15,11.3,0.5,str(item.get("formula")),sz=15,bold=True); y+=0.95
        if item.get("rows"):
            for r in item.get("rows")[:4]:
                _tb(s,0.8,y,12.0,0.5," | ".join(str(x) for x in r),sz=13); y+=0.45
    # Animatsiya — xato bo'lsa ham fayl chiqishi kerak
    try:
        _add_animation(prs)
    except Exception as e:
        print(f"Animatsiya qo'shilmadi, davom etamiz: {e}")
    # SAQLASH — bu qator _build_main ichida, to'g'ri joyda!
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    prs.save(out_path)
    print(f"PPTX SAQLANDI: {out_path}")
    return out_path

def build_pptx(topic, author, fan, slides_data, style_key, design_key, out_path, meta=None):
    try:
        return _build_main(topic, author, fan, slides_data, style_key, design_key, out_path, meta=meta)
    except Exception as e:
        print(f"PPTX ASOSIY DIZAYN XATOSI: {e}"); traceback.print_exc()
        print("PPTX FALLBACK: minimal dizaynda qayta yasayapman...")
        return _build_minimal(topic, author, fan, slides_data, out_path)

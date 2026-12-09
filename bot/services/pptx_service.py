from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
import os
from bot.services.slides_design import STYLES_COLORS

def build_pptx(topic, author, fan, slides_data, style_key, design_key, out_path):
    """Rasmiy universitet slaydi: hech qayerda AI / Nexlide yozuvi yo'q.
    Titul: Fan / Mavzu / Muallif. Har bir slaydda 5-6 ta to'liq gap."""
    colors = STYLES_COLORS.get(style_key, STYLES_COLORS["toq_kok"])
    bg, accent, text_c = colors["bg"], colors["accent"], colors["text"]
    body_bg, body_text = colors["body_bg"], colors["body_text"]
    prs = Presentation(); prs.slide_width=Inches(13.33); prs.slide_height=Inches(7.5)
    def set_bg(slide, rgb):
        slide.background.fill.solid(); slide.background.fill.fore_color.rgb=RGBColor(*rgb)
    def textbox(slide, l,t,w,h, txt, size=28, bold=False, color=(0,0,0), align=PP_ALIGN.LEFT):
        tx=slide.shapes.add_textbox(Inches(l),Inches(t),Inches(w),Inches(h)).text_frame; tx.word_wrap=True
        p=tx.paragraphs[0]; p.text=txt; p.font.size=Pt(size); p.font.bold=bold; p.font.color.rgb=RGBColor(*color); p.alignment=align
        return tx
    def footer(slide, page, total):
        # Faqat mavzu + sahifa raqami — hech qanday brend yo'q
        textbox(slide, 0.8, 7.05, 11.7, 0.3, f"{topic}  •  {page} / {total}", size=11, color=(130,130,130))
    total = len(slides_data) + 2  # titul + reja + asosiy + xulosa
    # 1. TITUL — rasmiy
    s=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(s, bg)
    shape=s.shapes.add_shape(1, Inches(0.8), Inches(1.2), Inches(1.2), Pt(6)); shape.fill.solid(); shape.fill.fore_color.rgb=RGBColor(*accent); shape.line.fill.background()
    textbox(s, 0.8, 0.6, 11.7, 0.6, fan, size=22, color=text_c)
    textbox(s, 0.8, 1.6, 11.7, 2.0, topic, size=44, bold=True, color=text_c)
    textbox(s, 0.8, 4.2, 11.7, 0.8, f"Muallif: {author}", size=22, color=text_c)
    # 2. REJA — emoji yo'q
    s=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(s, body_bg)
    textbox(s, 0.8, 0.4, 11.7, 0.9, "Reja", size=34, bold=True, color=bg)
    shape=s.shapes.add_shape(1, Inches(0.8), Inches(1.3), Inches(1.2), Pt(4)); shape.fill.solid(); shape.fill.fore_color.rgb=RGBColor(*accent); shape.line.fill.background()
    body=s.shapes.add_textbox(Inches(0.8),Inches(1.7),Inches(11.7),Inches(5)).text_frame; body.word_wrap=True
    for i,item in enumerate(slides_data[2:9],1):
        p=body.paragraphs[0] if i==1 else body.add_paragraph(); p.text=f"{i}. {item['title']}"; p.font.size=Pt(22); p.font.color.rgb=RGBColor(*body_text); p.space_after=Pt(12)
    footer(s, 2, total)
    # 3..n ASOSIY — har bir slaydda 5-6 ta to'liq gap, shrift kichikroq, ma'lumot ko'p
    for idx, item in enumerate(slides_data):
        if idx<2: continue
        s=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(s, body_bg)
        shape=s.shapes.add_shape(1, Inches(0.8), Inches(0.45), Inches(11.7), Pt(4)); shape.fill.solid(); shape.fill.fore_color.rgb=RGBColor(*accent); shape.line.fill.background()
        textbox(s, 0.8, 0.7, 11.0, 1.0, item["title"], size=30, bold=True, color=bg)
        textbox(s, 12.0, 0.7, 0.6, 0.6, f"{idx+1}", size=18, bold=True, color=accent, align=PP_ALIGN.RIGHT)
        body=s.shapes.add_textbox(Inches(0.8),Inches(1.9),Inches(11.7),Inches(4.9)).text_frame; body.word_wrap=True
        for j,b in enumerate(item["bullets"][:6]):
            p=body.paragraphs[0] if j==0 else body.add_paragraph(); p.text=f"•  {b}"; p.font.size=Pt(20); p.font.color.rgb=RGBColor(*body_text); p.space_after=Pt(10); p.line_spacing=1.05
        footer(s, idx+1, total)
    # OXIRGI — Xulosa, emoji yo'q
    s=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(s, bg)
    textbox(s, 0.8, 1.2, 11.7, 1.0, "Xulosa", size=40, bold=True, color=text_c, align=PP_ALIGN.CENTER)
    textbox(s, 1.5, 2.6, 10.3, 2.2, slides_data[-1]["bullets"][0] if slides_data and slides_data[-1].get("bullets") else topic, size=22, color=text_c, align=PP_ALIGN.CENTER)
    textbox(s, 0.8, 5.2, 11.7, 0.6, "E'tiboringiz uchun rahmat!", size=24, color=text_c, align=PP_ALIGN.CENTER)
    textbox(s, 0.8, 6.0, 11.7, 0.6, f"{topic}  •  {author}", size=16, color=text_c, align=PP_ALIGN.CENTER)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True); prs.save(out_path); return out_path

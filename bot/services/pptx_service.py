from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
import os
from bot.services.slides_design import STYLES_COLORS

def build_pptx(topic, author, fan, slides_data, style_key, design_key, out_path):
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
    # 1. Titul - Premium: katta sarlavha + muallif + fan
    s=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(s, bg)
    # accent chiziq
    shape=s.shapes.add_shape(1, Inches(0.8), Inches(1.4), Inches(1.2), Pt(6)); shape.fill.solid(); shape.fill.fore_color.rgb=RGBColor(*accent); shape.line.fill.background()
    textbox(s, 0.8, 1.8, 11.7, 1.8, topic, size=42, bold=True, color=text_c)
    textbox(s, 0.8, 3.8, 11.7, 0.8, f"Fan: {fan}", size=24, color=text_c)
    textbox(s, 0.8, 4.6, 11.7, 0.8, f"Muallif: {author}", size=20, color=text_c)
    textbox(s, 0.8, 6.3, 11.7, 0.6, "Nexlide-AI  •  Professional slayd", size=14, color=text_c, align=PP_ALIGN.LEFT)
    # 2. Reja
    s=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(s, body_bg)
    textbox(s, 0.8, 0.4, 11.7, 0.9, "📋 Reja", size=34, bold=True, color=bg)
    body=s.shapes.add_textbox(Inches(0.8),Inches(1.6),Inches(11.7),Inches(5)).text_frame; body.word_wrap=True
    for i,item in enumerate(slides_data[2:8],1):
        p=body.paragraphs[0] if i==1 else body.add_paragraph(); p.text=f"{i}. {item['title']}"; p.font.size=Pt(22); p.font.color.rgb=RGBColor(*body_text); p.space_after=Pt(12)
    # 3..n Asosiy slaydlar
    for idx, item in enumerate(slides_data):
        if idx<2: continue
        s=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(s, body_bg)
        # yuqori accent chiziq
        shape=s.shapes.add_shape(1, Inches(0.8), Inches(0.45), Inches(11.7), Pt(4)); shape.fill.solid(); shape.fill.fore_color.rgb=RGBColor(*accent); shape.line.fill.background()
        textbox(s, 0.8, 0.7, 11.0, 1.0, item["title"], size=30, bold=True, color=bg)
        # raqam
        textbox(s, 12.0, 0.7, 0.6, 0.6, f"{idx+1}", size=18, bold=True, color=accent, align=PP_ALIGN.RIGHT)
        body=s.shapes.add_textbox(Inches(0.8),Inches(1.9),Inches(11.7),Inches(4.8)).text_frame; body.word_wrap=True
        for j,b in enumerate(item["bullets"]):
            p=body.paragraphs[0] if j==0 else body.add_paragraph(); p.text=f"•  {b}"; p.font.size=Pt(22); p.font.color.rgb=RGBColor(*body_text); p.space_after=Pt(14)
        textbox(s, 0.8, 6.9, 11.7, 0.4, f"{idx+1} / {len(slides_data)}  •  Nexlide-AI", size=12, color=(120,120,120))
    # Oxirgi - Xulosa + Rahmat
    s=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(s, bg)
    textbox(s, 0.8, 2.4, 11.7, 1.2, "✅ Xulosa", size=40, bold=True, color=text_c, align=PP_ALIGN.CENTER)
    textbox(s, 0.8, 3.8, 11.7, 1.0, "E'tiboringiz uchun rahmat!", size=26, color=text_c, align=PP_ALIGN.CENTER)
    textbox(s, 0.8, 4.8, 11.7, 0.6, f"{topic}  •  {author}", size=16, color=text_c, align=PP_ALIGN.CENTER)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True); prs.save(out_path); return out_path

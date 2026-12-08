from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
import os
def build_pptx(topic, slides_data, out_path):
    prs=Presentation(); prs.slide_width=Inches(13.33); prs.slide_height=Inches(7.5)
    s=prs.slides.add_slide(prs.slide_layouts[6]); s.background.fill.solid(); s.background.fill.fore_color.rgb=RGBColor(0x1E,0x3A,0x8A)
    tx=s.shapes.add_textbox(Inches(1),Inches(2.5),Inches(11),Inches(2)).text_frame; tx.word_wrap=True; p=tx.paragraphs[0]; p.text=topic; p.font.size=Pt(40); p.font.bold=True; p.font.color.rgb=RGBColor(255,255,255)
    tx2=s.shapes.add_textbox(Inches(1),Inches(4.5),Inches(11),Inches(1)).text_frame; p=tx2.paragraphs[0]; p.text="Student Bot tomonidan tayyorlandi"; p.font.size=Pt(20); p.font.color.rgb=RGBColor(200,200,255)
    for item in slides_data:
        slide=prs.slides.add_slide(prs.slide_layouts[6]); slide.background.fill.solid(); slide.background.fill.fore_color.rgb=RGBColor(255,255,255)
        t=slide.shapes.add_textbox(Inches(0.6),Inches(0.4),Inches(12),Inches(1)).text_frame; t.word_wrap=True; p=t.paragraphs[0]; p.text=item["title"]; p.font.size=Pt(32); p.font.bold=True; p.font.color.rgb=RGBColor(0x1E,0x3A,0x8A)
        body=slide.shapes.add_textbox(Inches(0.6),Inches(1.6),Inches(12),Inches(5)).text_frame; body.word_wrap=True
        for i,b in enumerate(item["bullets"]):
            p=body.paragraphs[0] if i==0 else body.add_paragraph(); p.text=f"• {b}"; p.font.size=Pt(22); p.space_after=Pt(14)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True); prs.save(out_path); return out_path

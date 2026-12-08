from docx import Document
import os
def build_docx(title,text,out_path):
    doc=Document(); doc.add_heading(title,level=0)
    for para in text.split("\n"):
        if para.strip():
            if para.strip().endswith(":") and len(para.strip())<80: doc.add_heading(para.strip(),level=2)
            else: doc.add_paragraph(para.strip())
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True); doc.save(out_path); return out_path

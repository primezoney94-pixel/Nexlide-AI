import os
from dataclasses import dataclass, field
from dotenv import load_dotenv
load_dotenv()
@dataclass
class Settings:
    BOT_TOKEN: str = os.getenv("BOT_TOKEN","")
    ADMIN_IDS: list = field(default_factory=list)
    CARD_NUMBER: str = os.getenv("CARD_NUMBER","9860 0000 0000 0000")
    CARD_OWNER: str = os.getenv("CARD_OWNER","Ibrohim N.")
    CLAUDE_API_KEY: str = os.getenv("CLAUDE_API_KEY","")
    CLAUDE_MODEL: str = os.getenv("CLAUDE_MODEL","claude-3-5-sonnet-20241022")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY","")
    OPENAI_BASE_URL: str = os.getenv("OPENAI_BASE_URL","https://api.groq.com/openai/v1")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL","llama-3.3-70b-versatile")
    DB_PATH: str = os.getenv("DB_PATH","bot.db")
    def __post_init__(self):
        raw=os.getenv("ADMIN_IDS","")
        self.ADMIN_IDS=[int(x.strip()) for x in raw.split(",") if x.strip().isdigit()]
settings=Settings()
# Narxlar: (bet, narx) ro'yxati - har bir xizmat uchun alohida ko'rsatiladi
PRICES={
 "slides": [(5,0,"BEPUL - 1 marta"),(10,5000,""),(15,8000,""),(20,12000,"")],
 "referat": [(5,3000,""),(10,5000,""),(15,8000,""),(20,12000,"")],
 "article": [(5,4000,""),(10,6000,""),(15,9000,""),(20,12000,"")],
 "coursework": [(15,8000,""),(20,10000,""),(25,12000,"")],
 "diplom": [(20,12000,"")],
 "homework": [(5,3000,"")],
 "essay": [(3,3000,""),(5,5000,"")],
 "translate": [(1,3000,"matn hajmiga qarab")],
 "test": [(15,3000,"15 ta test")],
 "resume": [(1,5000,"Rezyume + Motivatsion xat")],
}
def price_for(service,pages):
    for p,price,_ in PRICES.get(service,[(5,5000,"")]):
        if pages<=p: return price
    return PRICES[service][-1][1]
def price_text(service):
    lines=[]
    for p,price,note in PRICES.get(service,[]):
        if service=="slides" and p==5:
            lines.append(f"• {p} bet — 🎁 BEPUL (1 marta)")
        elif service in ("resume","test","translate","homework"):
            lines.append(f"• {note or ''} — {price:,} so'm")
        else:
            lines.append(f"• {p} betgacha — {price:,} so'm")
    return "\n".join(lines)

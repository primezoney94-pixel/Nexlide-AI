# Student Bot v3 - Professional versiya
O'zgarishlar:
- Har bir xizmatga o'z savollari (rezyume endi mavzu so'ramaydi)
- Narxlar xizmat tanlanganda jadval bo'lib chiqadi
- /confirm o'rniga ✅ Tasdiqlash tugmasi
- Claude API qo'llab-quvvatlanadi (CLAUDE_API_KEY)
- Balans yetmasa: Balans to'ldirish + Orqaga tugmalari chiqadi
- Rasmiy O'zbekiston Xalq ta'limi talablari: referat/slayd strukturasi DTS ga mos

Ishga tushirish:
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
# .env ni to'ldir
python main.py

.env namuna:
BOT_TOKEN=...
ADMIN_IDS=...
CARD_NUMBER=9860...
CARD_OWNER=...
CLAUDE_API_KEY=sk-ant-...
CLAUDE_MODEL=claude-3-5-sonnet-20241022
# Yoki Groq/OpenAI ham bo'ladi:
OPENAI_API_KEY=gsk-...
OPENAI_BASE_URL=https://api.groq.com/openai/v1
OPENAI_MODEL=llama-3.3-70b-versatile

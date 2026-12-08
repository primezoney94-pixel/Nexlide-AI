import aiosqlite
from bot.config import settings
async def init_db():
    async with aiosqlite.connect(settings.DB_PATH) as db:
        await db.execute("CREATE TABLE IF NOT EXISTS users (telegram_id INTEGER PRIMARY KEY, username TEXT DEFAULT '', full_name TEXT DEFAULT '', balance INTEGER DEFAULT 0, is_free_used INTEGER DEFAULT 0, is_blocked INTEGER DEFAULT 0)")
        await db.execute("CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, telegram_id INTEGER, service TEXT, topic TEXT, pages INTEGER DEFAULT 5, price INTEGER DEFAULT 0, status TEXT DEFAULT 'done')")
        await db.execute("CREATE TABLE IF NOT EXISTS payments (id INTEGER PRIMARY KEY AUTOINCREMENT, telegram_id INTEGER, amount INTEGER, receipt_file_id TEXT DEFAULT '', status TEXT DEFAULT 'pending')")
        await db.commit()
async def get_user(tg_id):
    async with aiosqlite.connect(settings.DB_PATH) as db:
        db.row_factory=aiosqlite.Row
        async with db.execute("SELECT * FROM users WHERE telegram_id=?", (tg_id,)) as cur:
            row=await cur.fetchone()
            if row: return dict(row)
            await db.execute("INSERT INTO users (telegram_id) VALUES (?)", (tg_id,)); await db.commit()
            return {"telegram_id":tg_id,"username":"","full_name":"","balance":0,"is_free_used":0,"is_blocked":0}
async def update_user(tg_id, **kw):
    if not kw: return
    sets=",".join([f"{k}=?" for k in kw])
    async with aiosqlite.connect(settings.DB_PATH) as db:
        await db.execute(f"UPDATE users SET {sets} WHERE telegram_id=?", (*kw.values(), tg_id)); await db.commit()
async def add_order(tg_id, service, topic, pages, price):
    async with aiosqlite.connect(settings.DB_PATH) as db:
        await db.execute("INSERT INTO orders (telegram_id,service,topic,pages,price) VALUES (?,?,?,?,?)", (tg_id,service,topic,pages,price)); await db.commit()
async def add_payment(tg_id, amount, file_id):
    async with aiosqlite.connect(settings.DB_PATH) as db:
        cur=await db.execute("INSERT INTO payments (telegram_id,amount,receipt_file_id) VALUES (?,?,?)", (tg_id,amount,file_id)); await db.commit(); return cur.lastrowid
async def get_payment(pid):
    async with aiosqlite.connect(settings.DB_PATH) as db:
        db.row_factory=aiosqlite.Row
        async with db.execute("SELECT * FROM payments WHERE id=?", (pid,)) as cur:
            r=await cur.fetchone(); return dict(r) if r else None
async def set_payment_status(pid, status):
    async with aiosqlite.connect(settings.DB_PATH) as db:
        await db.execute("UPDATE payments SET status=? WHERE id=?", (status,pid)); await db.commit()
async def stats():
    async with aiosqlite.connect(settings.DB_PATH) as db:
        u=await (await db.execute("SELECT COUNT(*) FROM users")).fetchone(); o=await (await db.execute("SELECT COUNT(*) FROM orders")).fetchone(); t=await (await db.execute("SELECT COALESCE(SUM(price),0) FROM orders")).fetchone(); p=await (await db.execute("SELECT COUNT(*) FROM payments WHERE status='pending'")).fetchone(); return u[0],o[0],t[0],p[0]
async def all_user_ids():
    async with aiosqlite.connect(settings.DB_PATH) as db:
        async with db.execute("SELECT telegram_id FROM users WHERE is_blocked=0") as cur:
            rows=await cur.fetchall(); return [r[0] for r in rows]

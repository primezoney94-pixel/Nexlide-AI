import asyncio, logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from bot.config import settings
from bot.database.db import init_db
from bot.handlers import start, order, payment, admin
logging.basicConfig(level=logging.INFO)
async def main():
    if not settings.BOT_TOKEN:
        print("XATO: .env da BOT_TOKEN yo'q!"); return
    await init_db()
    bot=Bot(token=settings.BOT_TOKEN)
    dp=Dispatcher(storage=MemoryStorage())
    dp.include_routers(start.router, order.router, payment.router, admin.router)
    print("Bot ishga tushdi...")
    await dp.start_polling(bot)
if __name__=="__main__": asyncio.run(main())

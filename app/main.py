import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer
from aiogram.types import BotCommand, MenuButtonWebApp, WebAppInfo
from aiohttp import web

from . import config, db, jobs
from .bot import router
from .web import make_app


async def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    config.check()
    db.init()
    session = AiohttpSession(api=TelegramAPIServer.from_base(config.TELEGRAM_API)) if config.TELEGRAM_API else None
    bot = Bot(config.BOT_TOKEN, session=session, default=DefaultBotProperties(parse_mode="HTML"))
    me = await bot.get_me()
    await bot.set_my_commands([BotCommand(command="start", description="Boshlash"),
                               BotCommand(command="balans", description="Balans va to'ldirish"),
                               BotCommand(command="qoidalar", description="Foydalanish qoidalari")])
    await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text="Studiya", web_app=WebAppInfo(url=config.WEBAPP_URL + "/")))
    runner = web.AppRunner(make_app(bot, me.username), access_log=None)
    await runner.setup()
    await web.TCPSite(runner, config.HOST, config.PORT).start()
    await jobs.recover(bot)
    tasks = [asyncio.create_task(jobs.worker(bot)) for _ in range(config.WORKERS)]
    dp = Dispatcher()
    dp.include_router(router)
    logging.info("@%s ishga tushdi%s", me.username, " (DEMO rejimi)" if config.DEMO else "")
    try:
        await dp.start_polling(bot)
    finally:
        for t in tasks:
            t.cancel()
        await runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())

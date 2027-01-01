import asyncio
import gzip
import hashlib
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer
from aiogram.types import BotCommand, MenuButtonWebApp, WebAppInfo
from aiogram.webhook.aiohttp_server import SimpleRequestHandler
from aiohttp import web

from . import config, db, jobs
from .bot import router
from .web import make_app


async def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    config.check()
    try:  # aiohttp siqilgan nusxani o'zi tanlaydi: telefon 4 barobar kam yuklaydi
        for f in ("stage.js", "index.html"):
            f = config.ROOT / "webapp" / f
            f.with_name(f.name + ".gz").write_bytes(gzip.compress(f.read_bytes()))
    except OSError:
        pass
    db.init()
    session = AiohttpSession(api=TelegramAPIServer.from_base(config.TELEGRAM_API)) if config.TELEGRAM_API else None
    bot = Bot(config.BOT_TOKEN, session=session, default=DefaultBotProperties(parse_mode="HTML"))
    me = await bot.get_me()
    await bot.set_my_commands([BotCommand(command="start", description="Boshlash"),
                               BotCommand(command="balans", description="Balans va to'ldirish"),
                               BotCommand(command="qoidalar", description="Foydalanish qoidalari")])
    await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text="Boshlash", web_app=WebAppInfo(url=config.WEBAPP_URL + "/")))
    dp = Dispatcher()
    dp.include_router(router)
    app = make_app(bot, me.username)
    secret = hashlib.sha256(b"webhook" + config.BOT_TOKEN.encode()).hexdigest()
    if config.WEBHOOK:
        SimpleRequestHandler(dp, bot, secret_token=secret).register(app, path="/telegram")
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    await web.TCPSite(runner, config.HOST, config.PORT).start()
    await jobs.recover(bot)
    tasks = [asyncio.create_task(jobs.worker(bot)) for _ in range(config.WORKERS)]
    logging.info("@%s ishga tushdi%s", me.username, " (DEMO rejimi)" if config.DEMO else "")
    try:
        if config.WEBHOOK:
            await bot.set_webhook(config.WEBAPP_URL + "/telegram", secret_token=secret, allowed_updates=dp.resolve_used_update_types())
            await asyncio.Event().wait()
        else:
            await bot.delete_webhook()
            await dp.start_polling(bot)
    finally:
        for t in tasks:
            t.cancel()
        await runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())

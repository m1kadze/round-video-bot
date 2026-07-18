import asyncio
import logging
from contextlib import suppress
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.i18n import I18n

from round_video_bot.config import Settings
from round_video_bot.database import Database
from round_video_bot.i18n import DatabaseI18nMiddleware
from round_video_bot.routers import get_routers
from round_video_bot.services.ffmpeg import FFmpegService
from round_video_bot.services.files import remove_directory, remove_file


async def cleanup_loop(database: Database, interval_seconds: int = 600) -> None:
    while True:
        for path in await database.take_expired_paths():
            remove_file(path)
            remove_directory(Path(path).parent)
        await asyncio.sleep(interval_seconds)


async def run() -> None:
    settings = Settings()
    settings.prepare_directories()
    logging.basicConfig(
        level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )

    database = Database(str(settings.database_path))
    await database.initialize()
    dispatcher = Dispatcher(storage=MemoryStorage())
    dispatcher["database"] = database
    dispatcher["settings"] = settings
    dispatcher["ffmpeg"] = FFmpegService(settings.video_note_size)
    i18n = I18n(
        path=Path(__file__).parent / "locales",
        default_locale="en",
        domain="messages",
    )
    DatabaseI18nMiddleware(i18n).setup(dispatcher)
    dispatcher.include_routers(*get_routers())

    cleanup_task = asyncio.create_task(cleanup_loop(database))
    bot = Bot(
        token=settings.bot_token.get_secret_value(),
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    try:
        await bot.delete_webhook(drop_pending_updates=False)
        await dispatcher.start_polling(bot)
    finally:
        cleanup_task.cancel()
        with suppress(asyncio.CancelledError):
            await cleanup_task
        await bot.session.close()


def main() -> None:
    asyncio.run(run())

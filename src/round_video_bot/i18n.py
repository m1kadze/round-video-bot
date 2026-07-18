from aiogram.types import TelegramObject
from aiogram.utils.i18n import I18n
from aiogram.utils.i18n.middleware import SimpleI18nMiddleware

from round_video_bot.database import Database

SUPPORTED_LOCALES = {"ru", "en"}


def detect_locale(telegram_language_code: str | None) -> str:
    return (
        "ru" if telegram_language_code and telegram_language_code.lower().startswith("ru") else "en"
    )


def t(i18n: I18n, key: str, **values: object) -> str:
    return i18n.gettext(key).format(**values)


class DatabaseI18nMiddleware(SimpleI18nMiddleware):
    async def get_locale(self, event: TelegramObject, data: dict[str, object]) -> str:
        user = data.get("event_from_user")
        database = data.get("database")
        if user is not None and isinstance(database, Database):
            locale = await database.get_language(user.id)
            if locale in SUPPORTED_LOCALES:
                return locale
        return await super().get_locale(event, data)

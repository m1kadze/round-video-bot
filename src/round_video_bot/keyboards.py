from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.i18n import I18n

from round_video_bot.i18n import t


def main_menu(i18n: I18n) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(i18n, "menu_convert"), callback_data="menu:convert")],
            [
                InlineKeyboardButton(text=t(i18n, "menu_language"), callback_data="menu:language"),
                InlineKeyboardButton(text=t(i18n, "menu_help"), callback_data="menu:help"),
            ],
        ]
    )


def language_menu(i18n: I18n) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang:ru"),
                InlineKeyboardButton(text="🇬🇧 English", callback_data="lang:en"),
            ],
            [InlineKeyboardButton(text=t(i18n, "back"), callback_data="menu:back")],
        ]
    )


def cancel_menu(i18n: I18n) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(i18n, "cancel"), callback_data="flow:cancel")]
        ]
    )


def result_menu(i18n: I18n, job_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(i18n, "add_ending"), callback_data=f"ending:{job_id}")],
            [InlineKeyboardButton(text=t(i18n, "new_video"), callback_data="menu:convert")],
        ]
    )

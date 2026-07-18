from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from aiogram.utils.i18n import I18n

from round_video_bot.config import Settings
from round_video_bot.database import Database
from round_video_bot.i18n import SUPPORTED_LOCALES, detect_locale, t
from round_video_bot.keyboards import cancel_menu, language_menu, main_menu
from round_video_bot.states import VideoFlow

router = Router(name="menu")


async def update_callback_message(
    callback: CallbackQuery, text: str, reply_markup: InlineKeyboardMarkup
) -> None:
    if callback.message.text:
        await callback.message.edit_text(text, reply_markup=reply_markup)
    else:
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.message.answer(text, reply_markup=reply_markup)


@router.message(CommandStart())
async def start(message: Message, state: FSMContext, database: Database, i18n: I18n) -> None:
    await state.clear()
    if await database.get_language(message.from_user.id) is None:
        await database.upsert_user(
            message.from_user.id, detect_locale(message.from_user.language_code)
        )
    await message.answer(t(i18n, "welcome"), reply_markup=main_menu(i18n))


@router.message(Command("help"))
async def help_command(message: Message, settings: Settings, i18n: I18n) -> None:
    await message.answer(
        t(i18n, "help", max_mb=settings.input_download_limit_mb), reply_markup=main_menu(i18n)
    )


@router.message(Command("language"))
async def language_command(message: Message, i18n: I18n) -> None:
    await message.answer(t(i18n, "choose_language"), reply_markup=language_menu(i18n))


@router.callback_query(F.data == "menu:convert")
async def convert_action(callback: CallbackQuery, state: FSMContext, i18n: I18n) -> None:
    await state.set_state(VideoFlow.waiting_for_video)
    await update_callback_message(callback, t(i18n, "prompt_video"), cancel_menu(i18n))
    await callback.answer()


@router.callback_query(F.data == "menu:language")
async def language_action(callback: CallbackQuery, i18n: I18n) -> None:
    await update_callback_message(callback, t(i18n, "choose_language"), language_menu(i18n))
    await callback.answer()


@router.callback_query(F.data.startswith("lang:"))
async def set_language(callback: CallbackQuery, database: Database, i18n: I18n) -> None:
    locale = callback.data.split(":", maxsplit=1)[1]
    if locale not in SUPPORTED_LOCALES:
        await callback.answer()
        return
    await database.upsert_user(callback.from_user.id, locale)
    with i18n.use_locale(locale):
        await update_callback_message(callback, t(i18n, "language_saved"), main_menu(i18n))
    await callback.answer()


@router.callback_query(F.data == "menu:help")
async def help_action(callback: CallbackQuery, settings: Settings, i18n: I18n) -> None:
    await update_callback_message(
        callback, t(i18n, "help", max_mb=settings.input_download_limit_mb), main_menu(i18n)
    )
    await callback.answer()


@router.callback_query(F.data == "menu:back")
async def back_to_menu(callback: CallbackQuery, i18n: I18n) -> None:
    await update_callback_message(callback, t(i18n, "welcome"), main_menu(i18n))
    await callback.answer()


@router.callback_query(F.data == "flow:cancel")
async def cancel_flow(callback: CallbackQuery, state: FSMContext, i18n: I18n) -> None:
    if await state.get_state() == VideoFlow.processing.state:
        await callback.answer(t(i18n, "busy"), show_alert=True)
        return
    await state.clear()
    await update_callback_message(callback, t(i18n, "cancelled"), main_menu(i18n))
    await callback.answer()

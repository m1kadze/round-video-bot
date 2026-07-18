import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

from aiogram import F, Router
from aiogram.enums import ChatAction
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, InlineKeyboardMarkup, Message
from aiogram.utils.i18n import I18n

from round_video_bot.config import Settings
from round_video_bot.database import Database
from round_video_bot.i18n import t
from round_video_bot.keyboards import cancel_menu, main_menu, result_menu
from round_video_bot.services.ffmpeg import (
    FFmpegService,
    InputVideoTooLargeError,
    VideoProcessingError,
)
from round_video_bot.services.files import remove_directory, remove_file
from round_video_bot.states import VideoFlow

router = Router(name="video")
logger = logging.getLogger(__name__)
VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v", ".webm", ".avi", ".mkv"}


def video_payload(message: Message) -> tuple[str, int | None] | None:
    if message.video:
        return message.video.file_id, message.video.file_size
    if message.video_note:
        return message.video_note.file_id, message.video_note.file_size
    if message.document:
        is_video = (message.document.mime_type or "").startswith("video/")
        has_video_extension = (
            Path(message.document.file_name or "").suffix.lower() in VIDEO_EXTENSIONS
        )
        if is_video or has_video_extension:
            return message.document.file_id, message.document.file_size
    return None


async def download_video(message: Message, file_id: str, destination: Path) -> None:
    try:
        file = await message.bot.get_file(file_id)
    except TelegramBadRequest as error:
        if "file is too big" in error.message.lower():
            raise InputVideoTooLargeError from error
        raise
    await message.bot.download_file(file.file_path, destination=destination)


async def send_video_notes(
    message: Message,
    source: Path,
    parts_directory: Path,
    settings: Settings,
    ffmpeg: FFmpegService,
) -> tuple[int, Message]:
    parts = await ffmpeg.split_video_note_parts(source, parts_directory)
    last_note: Message | None = None
    try:
        for part in parts:
            await message.bot.send_chat_action(message.chat.id, ChatAction.UPLOAD_VIDEO_NOTE)
            last_note = await message.answer_video_note(
                FSInputFile(part),
                length=settings.video_note_size,
            )
    finally:
        for part in parts:
            if part != source:
                remove_file(part)
        if parts != [source]:
            remove_directory(parts_directory)
    if last_note is None:
        raise RuntimeError("Video note parts were not created")
    return len(parts), last_note


async def update_callback_message(
    callback: CallbackQuery, text: str, reply_markup: InlineKeyboardMarkup
) -> None:
    if callback.message.text:
        await callback.message.edit_text(text, reply_markup=reply_markup)
    else:
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.message.answer(text, reply_markup=reply_markup)


@router.callback_query(F.data.startswith("ending:"))
async def request_ending(
    callback: CallbackQuery, state: FSMContext, database: Database, i18n: I18n
) -> None:
    job_id = callback.data.split(":", maxsplit=1)[1]
    job = await database.get_active_job(job_id, callback.from_user.id)
    if not job:
        await update_callback_message(callback, t(i18n, "job_expired"), main_menu(i18n))
        await callback.answer()
        return
    if job[1] == "processing":
        await callback.answer(t(i18n, "busy"), show_alert=True)
        return
    if job[1] != "ready" or not Path(job[0]).is_file():
        await database.delete_job(job_id)
        await update_callback_message(callback, t(i18n, "job_expired"), main_menu(i18n))
        await callback.answer()
        return
    await state.set_state(VideoFlow.waiting_for_ending)
    await state.update_data(job_id=job_id)
    await update_callback_message(callback, t(i18n, "ending_prompt"), cancel_menu(i18n))
    await callback.answer()


@router.message(F.video | F.video_note | F.document)
async def receive_video(
    message: Message,
    state: FSMContext,
    database: Database,
    settings: Settings,
    ffmpeg: FFmpegService,
    i18n: I18n,
) -> None:
    current_state = await state.get_state()
    if current_state == VideoFlow.processing.state:
        await message.answer(t(i18n, "busy"))
        return
    payload = video_payload(message)
    if payload is None:
        markup = cancel_menu(i18n) if current_state else main_menu(i18n)
        await message.answer(t(i18n, "not_video"), reply_markup=markup)
        return

    file_id, file_size = payload
    input_limit_mb = settings.input_download_limit_mb
    if file_size and file_size > input_limit_mb * 1024 * 1024:
        markup = cancel_menu(i18n) if current_state else main_menu(i18n)
        await message.answer(t(i18n, "too_large", max_mb=input_limit_mb), reply_markup=markup)
        return

    data = await state.get_data()
    if current_state == VideoFlow.waiting_for_ending.state and data.get("job_id"):
        await _append_ending(
            message, file_id, data["job_id"], state, database, settings, ffmpeg, i18n
        )
    else:
        await state.set_state(VideoFlow.processing)
        await _create_round_video(message, file_id, state, database, settings, ffmpeg, i18n)


@router.message(VideoFlow.waiting_for_video)
@router.message(VideoFlow.waiting_for_ending)
async def non_video_in_flow(message: Message, state: FSMContext, i18n: I18n) -> None:
    await message.answer(t(i18n, "not_video"), reply_markup=cancel_menu(i18n))


@router.message(VideoFlow.processing)
async def message_while_processing(message: Message, i18n: I18n) -> None:
    await message.answer(t(i18n, "busy"))


@router.message()
async def unsupported_message(message: Message, state: FSMContext, i18n: I18n) -> None:
    markup = cancel_menu(i18n) if await state.get_state() else main_menu(i18n)
    await message.answer(t(i18n, "not_video"), reply_markup=markup)


async def _create_round_video(
    message: Message,
    file_id: str,
    state: FSMContext,
    database: Database,
    settings: Settings,
    ffmpeg: FFmpegService,
    i18n: I18n,
) -> None:
    job_id = str(uuid4())
    job_directory = settings.workdir / job_id
    source = job_directory / "source"
    normalized = job_directory / "round.mp4"
    job_directory.mkdir(parents=True, exist_ok=True)
    status = await message.answer(t(i18n, "downloading"))
    try:
        await download_video(message, file_id, source)
        await status.edit_text(t(i18n, "processing"))
        await ffmpeg.normalize(source, normalized)
        remove_file(source)
        expires_at = (datetime.now(UTC) + timedelta(minutes=settings.job_ttl_minutes)).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        parts_count, last_note = await send_video_notes(
            message, normalized, job_directory / "parts", settings, ffmpeg
        )
        await database.create_job(job_id, message.from_user.id, str(normalized), expires_at)
        await last_note.edit_reply_markup(reply_markup=result_menu(i18n, job_id))
        result_key = "ready_multiple" if parts_count > 1 else "ready"
        await status.edit_text(t(i18n, result_key, count=parts_count))
        await state.clear()
    except InputVideoTooLargeError:
        remove_directory(job_directory)
        await state.clear()
        await status.edit_text(
            t(i18n, "too_large", max_mb=settings.input_download_limit_mb),
            reply_markup=main_menu(i18n),
        )
    except (VideoProcessingError, OSError) as error:
        logger.warning("Video conversion failed: %s", error)
        remove_directory(job_directory)
        await status.edit_text(t(i18n, "processing_error"), reply_markup=main_menu(i18n))
    except Exception:
        logger.exception("Unexpected error while creating a video note")
        remove_directory(job_directory)
        await status.edit_text(t(i18n, "unexpected"), reply_markup=main_menu(i18n))


async def _append_ending(
    message: Message,
    file_id: str,
    job_id: str,
    state: FSMContext,
    database: Database,
    settings: Settings,
    ffmpeg: FFmpegService,
    i18n: I18n,
) -> None:
    primary_path = await database.claim_ready_job(job_id, message.from_user.id)
    if primary_path is None:
        job = await database.get_active_job(job_id, message.from_user.id)
        if job and job[1] == "processing":
            await message.answer(t(i18n, "busy"))
            return
        await state.clear()
        await message.answer(t(i18n, "job_expired"), reply_markup=main_menu(i18n))
        return
    primary = Path(primary_path)
    if not primary.is_file():
        await database.delete_job(job_id)
        await state.clear()
        await message.answer(t(i18n, "job_expired"), reply_markup=main_menu(i18n))
        return
    await state.set_state(VideoFlow.processing)
    job_directory = primary.parent
    ending_source = job_directory / "ending-source"
    ending_normalized = job_directory / "ending.mp4"
    joined = job_directory / "joined.mp4"
    status = await message.answer(t(i18n, "downloading"))
    try:
        await download_video(message, file_id, ending_source)
        await status.edit_text(t(i18n, "joining"))
        await ffmpeg.normalize(ending_source, ending_normalized)
        await ffmpeg.join(primary, ending_normalized, joined)
        parts_count, last_note = await send_video_notes(
            message, joined, job_directory / "parts", settings, ffmpeg
        )
        await database.mark_job_completed(job_id)
        await state.clear()
        await last_note.edit_reply_markup(reply_markup=main_menu(i18n))
        result_key = "joined_multiple" if parts_count > 1 else "joined"
        await status.edit_text(t(i18n, result_key, count=parts_count))
        remove_file(ending_source)
        remove_file(ending_normalized)
        remove_file(joined)
        remove_file(primary)
        remove_directory(job_directory)
    except InputVideoTooLargeError:
        await database.release_job(job_id)
        await state.set_state(VideoFlow.waiting_for_ending)
        await state.update_data(job_id=job_id)
        await status.edit_text(
            t(i18n, "too_large", max_mb=settings.input_download_limit_mb),
            reply_markup=cancel_menu(i18n),
        )
    except (VideoProcessingError, OSError) as error:
        logger.warning("Appending ending failed: %s", error)
        await database.release_job(job_id)
        await state.set_state(VideoFlow.waiting_for_ending)
        await state.update_data(job_id=job_id)
        remove_file(ending_source)
        remove_file(ending_normalized)
        remove_file(joined)
        await status.edit_text(t(i18n, "processing_error"), reply_markup=cancel_menu(i18n))
    except Exception:
        logger.exception("Unexpected error while appending an ending")
        await database.release_job(job_id)
        await state.set_state(VideoFlow.waiting_for_ending)
        await state.update_data(job_id=job_id)
        await status.edit_text(t(i18n, "unexpected"), reply_markup=cancel_menu(i18n))

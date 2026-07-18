from aiogram import Router

from round_video_bot.routers.menu import router as menu_router
from round_video_bot.routers.video import router as video_router


def get_routers() -> tuple[Router, ...]:
    return menu_router, video_router

from aiogram.fsm.state import State, StatesGroup


class VideoFlow(StatesGroup):
    waiting_for_video = State()
    waiting_for_ending = State()
    processing = State()

from aiogram.fsm.state import State, StatesGroup


class BroadcastStates(StatesGroup):
    waiting_text = State()
    waiting_image = State()
    waiting_btn_text = State()
    waiting_btn_url = State()
    preview_confirm = State()
    broadcasting = State()

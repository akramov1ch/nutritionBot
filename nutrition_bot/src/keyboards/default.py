# path: src/keyboards/default.py
from aiogram.utils.keyboard import ReplyKeyboardBuilder
from aiogram.types import KeyboardButton

def get_admin_main_kb(role: str):
    builder = ReplyKeyboardBuilder()
    
    if role == "supplier":
        # Ta'minotchi uchun tugmalar
        builder.row(KeyboardButton(text="🥕 Mahsulotlar"))
        builder.row(KeyboardButton(text="📊 Haftalik hisobot"))
    else:
        # Nutrisiolog uchun barcha tugmalar
        builder.row(
            KeyboardButton(text="🥕 Mahsulotlar"),
            KeyboardButton(text="🍲 Taomlar")
        )
        builder.row(
            KeyboardButton(text="📖 Retseptlar"),
            KeyboardButton(text="📅 Taomnoma")
        )
        builder.row(
            KeyboardButton(text="🏫 Filiallar")
        )
    
    return builder.as_markup(resize_keyboard=True)
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton

def get_pagination_kb(items: list, page: int, total_count: int, callback_prefix: str, page_size: int = 5):
    builder = InlineKeyboardBuilder()
    
    for item in items:
        builder.row(InlineKeyboardButton(text=item.name, callback_data=f"{callback_prefix}_{item.id}"))

    buttons_row = []
    total_pages = (total_count + page_size - 1) // page_size
    if total_pages < 1: total_pages = 1
    
    if page > 1:
        buttons_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"{callback_prefix}_page_{page-1}"))
    
    buttons_row.append(InlineKeyboardButton(text=f"{page}/{total_pages}", callback_data="noop"))
    
    if page < total_pages:
        buttons_row.append(InlineKeyboardButton(text="➡️", callback_data=f"{callback_prefix}_page_{page+1}"))
    
    builder.row(*buttons_row)
    builder.row(InlineKeyboardButton(text="⬅️ Ortga", callback_data="admin_home"))
    return builder.as_markup()

def get_confirm_kb(prefix: str):
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✅ Saqlash", callback_data=f"{prefix}_save"))
    builder.row(InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_action"))
    return builder.as_markup()

def get_back_kb(target="admin_home"):
    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ Ortga", callback_data=target)
    return builder.as_markup()

def get_skip_kb(prefix: str):
    builder = InlineKeyboardBuilder()
    builder.button(text="⏭ O'tkazib yuborish", callback_data=f"{prefix}_skip")
    builder.button(text="⬅️ Ortga", callback_data="menu_branches")
    builder.adjust(1)
    return builder.as_markup()
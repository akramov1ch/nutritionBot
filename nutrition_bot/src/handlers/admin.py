# path: src/handlers/admin.py
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from src.keyboards.default import get_admin_main_kb

router = Router()

# 1. /start buyrug'i
@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, role: str):
    await state.clear()
    
    if role == "supplier":
        text = "👋 <b>Xush kelibsiz, Ta'minotchi!</b>\nMahsulotlar narxini boshqarish uchun quyidagi bo'limga kiring 👇"
    else:
        text = "🍽 <b>Taomnoma boshqaruv tizimiga xush kelibsiz!</b>\nQuyidagi bo'limlardan birini tanlang 👇"
    
    await message.answer(text, reply_markup=get_admin_main_kb(role))

# 2. "Ortga" (admin_home) tugmasi bosilganda
@router.callback_query(F.data == "admin_home")
async def admin_home_handler(call: CallbackQuery, state: FSMContext, role: str):
    await state.clear()
    await call.message.delete()
    
    text = "🏠 <b>Bosh sahifa</b>\nBo'limni tanlang:"
    await call.message.answer(text, reply_markup=get_admin_main_kb(role))

# 3. Jarayonni bekor qilish (cancel_action)
@router.callback_query(F.data == "cancel_action")
async def cancel_handler(call: CallbackQuery, state: FSMContext, role: str):
    await state.clear()
    await call.message.delete()
    await call.message.answer("❌ Jarayon bekor qilindi.", reply_markup=get_admin_main_kb(role))
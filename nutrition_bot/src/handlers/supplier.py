# path: src/handlers/supplier.py
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy.ext.asyncio import AsyncSession

from src.utils.weekly_report import send_weekly_report

router = Router()


def get_report_confirm_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Ha, yuborish", callback_data="supplier_weekly_report")
    kb.button(text="❌ Bekor qilish", callback_data="supplier_cancel")
    kb.adjust(2)
    return kb.as_markup()


@router.message(F.text == "📊 Haftalik hisobot")
async def supplier_report_menu(message: Message):
    await message.answer(
        "📊 <b>Haftalik masalliq hisoboti</b>\n\n"
        "Barcha filiallar uchun guruh topiclariga xabar yuboriladi.\n"
        "Davom etasizmi?",
        reply_markup=get_report_confirm_kb(),
    )


@router.callback_query(F.data == "supplier_weekly_report")
async def supplier_send_report(call: CallbackQuery, session: AsyncSession):
    await call.answer()
    await call.message.edit_text("⏳ Hisobot tayyorlanmoqda...")

    bot = call.bot
    sent = await send_weekly_report(bot, session)

    if sent == 0:
        await call.message.edit_text(
            "⚠️ Hisobot yuborilmadi.\n"
            "Sabab: filiallar uchun <b>topic_id</b> yoki <b>GROUP_CHAT_ID</b> sozlanmagan.",
        )
    else:
        await call.message.edit_text(
            f"✅ <b>{sent} ta</b> filial topiciga hisobot yuborildi!",
        )


@router.callback_query(F.data == "supplier_cancel")
async def supplier_cancel(call: CallbackQuery):
    await call.answer("Bekor qilindi")
    await call.message.delete()


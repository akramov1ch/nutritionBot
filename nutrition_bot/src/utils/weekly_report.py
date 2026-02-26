# path: src/utils/weekly_report.py
import logging
from datetime import date, timedelta
from decimal import Decimal
from aiogram import Bot
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.models.branch import Branch
from src.models.menu import Menu, MenuItem
from src.models.dish import Dish
from src.models.recipe import RecipeIngredient
from src.models.product import Product
from src.config import settings

logger = logging.getLogger(__name__)


def get_week_range() -> tuple[date, date]:
    """Hozirgi haftaning payshanbasidan keyingi payshabagacha"""
    today = date.today()
    # 3 = payshanba (0=dushanba)
    days_since_thursday = (today.weekday() - 3) % 7
    this_thursday = today - timedelta(days=days_since_thursday)
    next_thursday = this_thursday + timedelta(days=7)
    return this_thursday, next_thursday


async def calculate_weekly_ingredients(
    session: AsyncSession, start: date, end: date, student_count: int
) -> dict[str, Decimal]:
    """
    start..end oralig'idagi menular bo'yicha
    student_count kishiga kerak bo'lgan jami masalliqlarni hisoblaydi.
    """
    # Shu davrdagi menularni olish
    stmt = (
        select(Menu)
        .options(
            selectinload(Menu.items)
            .selectinload(MenuItem.dish)
            .selectinload(Dish.ingredients)
            .selectinload(RecipeIngredient.product)
        )
        .where(Menu.date >= start, Menu.date < end)
    )
    result = await session.execute(stmt)
    menus = result.scalars().all()

    totals: dict[str, Decimal] = {}
    for menu in menus:
        for item in menu.items:
            for ing in item.dish.ingredients:
                product_name = ing.product.name
                amount = ing.amount * Decimal(student_count)
                totals[product_name] = totals.get(product_name, Decimal(0)) + amount

    return totals


async def send_weekly_report(bot: Bot, session: AsyncSession) -> int:
    """
    Barcha filiallar uchun haftalik hisobotni Telegram guruh topiclariga yuboradi.
    Qaytaradi: yuborilgan topiclar soni.
    """
    if not settings.GROUP_CHAT_ID:
        logger.warning("GROUP_CHAT_ID sozlanmagan, hisobot yuborilmadi.")
        return 0

    start, end = get_week_range()

    stmt = select(Branch).where(Branch.is_active == True)
    result = await session.execute(stmt)
    branches = result.scalars().all()

    sent = 0
    for branch in branches:
        if not branch.topic_id:
            logger.info(f"{branch.name}: topic_id yo'q, o'tkazildi.")
            continue

        totals = await calculate_weekly_ingredients(
            session, start, end, branch.student_count
        )

        if not totals:
            text = (
                f"📦 <b>{branch.name}</b> — Haftalik masalliq hisoboti\n"
                f"📅 {start.strftime('%d-%b')} → {end.strftime('%d-%b')}\n"
                f"👥 O'quvchilar: {branch.student_count} ta\n\n"
                f"⚠️ Bu hafta uchun menular kiritilmagan."
            )
        else:
            lines = [
                f"📦 <b>{branch.name}</b> — Haftalik masalliq hisoboti",
                f"📅 {start.strftime('%d-%b')} → {end.strftime('%d-%b')}",
                f"👥 O'quvchilar: {branch.student_count} ta",
                "━━━━━━━━━━━━━━━━━━━━━",
            ]
            for product, amount in sorted(totals.items()):
                lines.append(f"• {product}: <b>{amount:.2f}</b>")
            text = "\n".join(lines)

        try:
            await bot.send_message(
                chat_id=settings.GROUP_CHAT_ID,
                message_thread_id=branch.topic_id,
                text=text,
                parse_mode="HTML",
            )
            sent += 1
            logger.info(f"✅ {branch.name} topiciga hisobot yuborildi.")
        except Exception as e:
            logger.error(f"❌ {branch.name} topiciga yuborib bo'lmadi: {e}")

    return sent

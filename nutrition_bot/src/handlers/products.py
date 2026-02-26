# path: src/handlers/products.py
from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from decimal import Decimal
from html import escape

from src.models.product import Product, UnitType
from src.states.states import ProductState, ProductEditState
from src.keyboards.builders import get_back_kb, get_confirm_kb, get_pagination_kb
from aiogram.utils.keyboard import InlineKeyboardBuilder
from src.config import settings

router = Router()

# --- ASOSIY MENYU ---
@router.message(F.text == "🥕 Mahsulotlar")
async def products_menu_text(message: Message, role: str):
    kb = InlineKeyboardBuilder()
    
    # Faqat nutrisiolog mahsulot qo'sha oladi
    if role == "nutri":
        kb.button(text="➕ Mahsulot qo‘shish", callback_data="prod_add")
    
    kb.button(text="📋 Ro‘yxat", callback_data="prod_list_page_1")
    kb.adjust(1)
    kb.row(get_back_kb("admin_home").inline_keyboard[0][0])
    
    text = f"🥕 <b>Mahsulotlar bo'limi:</b>\nSizning rolingiz: <i>{role}</i>\n\nKerakli amalni tanlang:"
    await message.answer(text, reply_markup=kb.as_markup())

# --- MAHSULOT QO'SHISH ---
@router.callback_query(F.data == "prod_add")
async def prod_add_start(call: CallbackQuery, state: FSMContext, role: str):
    if role != "nutri":
        await call.answer("⚠️ Faqat Nutrisiolog mahsulot qo'sha oladi!", show_alert=True)
        return
        
    await state.set_state(ProductState.name)
    await call.message.edit_text("🥕 <b>Mahsulot nomini kiriting:</b>", 
                                 reply_markup=get_back_kb("menu_products"))

@router.message(ProductState.name)
async def prod_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(ProductState.unit)
    
    kb = InlineKeyboardBuilder()
    for unit in UnitType:
        kb.button(text=unit.value, callback_data=f"unit_{unit.value}")
    kb.adjust(3)
    
    await message.answer(f"📏 <b>'{message.text}' uchun o‘lchov birligini tanlang:</b>", 
                         reply_markup=kb.as_markup())

@router.callback_query(ProductState.unit, F.data.startswith("unit_"))
async def prod_unit(call: CallbackQuery, state: FSMContext):
    unit = call.data.split("_")[1]
    await state.update_data(unit=unit)
    data = await state.get_data()
    
    text = (
        f"📦 <b>Mahsulotni tasdiqlang:</b>\n\n"
        f"🥕 Nomi: <b>{data['name']}</b>\n"
        f"📏 Birlik: <b>{unit}</b>"
    )
    await state.set_state(ProductState.confirm)
    await call.message.edit_text(text, reply_markup=get_confirm_kb("prod"))

@router.callback_query(ProductState.confirm, F.data == "prod_save")
async def prod_save(call: CallbackQuery, state: FSMContext, session: AsyncSession, bot: Bot):
    data = await state.get_data()
    try:
        # Yangi mahsulot yaratish (narxi boshida 0)
        new_prod = Product(name=data['name'], price=Decimal(0), unit=data['unit'])
        session.add(new_prod)
        await session.commit()
        
        await call.message.edit_text(f"✅ <b>{data['name']}</b> saqlandi.\nTa'minotchilarga narx belgilash uchun xabar yuborildi.")
        
        # Ta'minotchilarga bildirishnoma yuborish
        for s_id in settings.SUPPLIER_IDS:
            try:
                kb = InlineKeyboardBuilder()
                kb.button(text="💰 Narx belgilash", callback_data=f"sup_price_{new_prod.id}")
                await bot.send_message(
                    s_id, 
                    f"🆕 <b>Yangi mahsulot qo'shildi:</b> {new_prod.name}\nIltimos, narxini belgilang.", 
                    reply_markup=kb.as_markup()
                )
            except Exception as e:
                print(f"Xabar yuborishda xato (ID: {s_id}): {e}")

    except Exception as e:
        await session.rollback()
        error_str = str(e)
        # Takroriy nom xatosini tekshirish
        if "unique constraint" in error_str.lower() or "already exists" in error_str.lower():
            msg = f"⚠️ <b>Xato:</b> '{data['name']}' nomli mahsulot allaqachon mavjud!"
        else:
            # HTML parsing xatosini oldini olish uchun escape ishlatamiz
            msg = f"⚠️ <b>Xatolik yuz berdi:</b>\n<code>{escape(error_str)}</code>"
        
        await call.message.answer(msg)
    
    await state.clear()

# --- RO'YXAT VA PAGINATSIYA ---
@router.callback_query(F.data.startswith("prod_list_page_"))
async def prod_list(call: CallbackQuery, session: AsyncSession):
    page = int(call.data.split("_")[-1])
    page_size = 5
    offset = (page - 1) * page_size
    
    total = await session.scalar(select(func.count()).select_from(Product).where(Product.is_active == True))
    result = await session.execute(
        select(Product)
        .where(Product.is_active == True)
        .order_by(Product.name)
        .limit(page_size)
        .offset(offset)
    )
    products = result.scalars().all()
    
    await call.message.edit_text(
        "📋 <b>Mahsulotlar ro'yxati:</b>", 
        reply_markup=get_pagination_kb(products, page, total, "prod_list", page_size)
    )

@router.callback_query(F.data.startswith("prod_list_") & ~F.data.contains("page"))
async def prod_details(call: CallbackQuery, session: AsyncSession, role: str):
    prod_id = int(call.data.split("_")[-1])
    product = await session.get(Product, prod_id)
    
    if not product:
        await call.answer("Mahsulot topilmadi!", show_alert=True)
        return

    text = (
        f"🥕 <b>Mahsulot ma'lumotlari:</b>\n\n"
        f"🏷 Nomi: <b>{product.name}</b>\n"
        f"📏 Birligi: {product.unit.value}\n"
        f"💰 Narxi: {product.price:,.2f} so'm"
    )
    
    kb = InlineKeyboardBuilder()
    # Faqat ta'minotchi narxni o'zgartira oladi
    if role == "supplier":
        kb.button(text="💰 Narxni tahrirlash", callback_data=f"sup_price_{product.id}")
    
    kb.row(get_back_kb("prod_list_page_1").inline_keyboard[0][0])
    await call.message.edit_text(text, reply_markup=kb.as_markup())

# --- TA'MINOTCHI UCHUN NARX BELGILASH ---
@router.callback_query(F.data.startswith("sup_price_"))
async def sup_price_start(call: CallbackQuery, state: FSMContext, role: str):
    if role != "supplier":
        await call.answer("⚠️ Faqat ta'minotchi narx belgilashi mumkin!", show_alert=True)
        return
        
    prod_id = int(call.data.split("_")[-1])
    await state.update_data(prod_id=prod_id)
    await state.set_state(ProductEditState.waiting_for_price)
    await call.message.answer("💰 <b>Ushbu mahsulot uchun narx kiriting (so'mda):</b>\n(Masalan: 15000 yoki 12500.50)")

@router.message(ProductEditState.waiting_for_price)
async def sup_price_save(message: Message, state: FSMContext, session: AsyncSession):
    try:
        # Vergulni nuqtaga almashtiramiz va raqamga o'giramiz
        price_val = Decimal(message.text.replace(',', '.'))
        if price_val < 0: raise ValueError
    except:
        await message.answer("⚠️ Iltimos, to'g'ri raqam kiriting!")
        return
        
    data = await state.get_data()
    product = await session.get(Product, data['prod_id'])
    
    if product:
        product.price = price_val
        await session.commit()
        await message.answer(f"✅ <b>{product.name}</b> narxi <b>{price_val:,.2f} so'm</b> qilib belgilandi.")
    else:
        await message.answer("❌ Mahsulot topilmadi.")
        
    await state.clear()
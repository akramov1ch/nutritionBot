# path: src/handlers/recipes.py
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from decimal import Decimal

from src.models.dish import Dish
from src.models.recipe import RecipeIngredient
from src.models.product import Product
from src.states.states import RecipeState
from src.keyboards.builders import get_pagination_kb, get_back_kb
from aiogram.utils.keyboard import InlineKeyboardBuilder

router = Router()

# 1. ASOSIY KIRISH (Pastdagi tugma)
@router.message(F.text == "📖 Retseptlar")
async def recipe_menu_text(message: Message):
    await show_recipes_menu(message)

# 2. ORTGA QAYTISH (Inline tugma)
@router.callback_query(F.data == "menu_recipes")
async def recipe_menu_callback(call: CallbackQuery):
    await show_recipes_menu(call)

async def show_recipes_menu(event: Message | CallbackQuery):
    kb = InlineKeyboardBuilder()
    kb.button(text="➕ Retsept tuzish", callback_data="rec_create")
    # Agar retseptlar ro'yxati kerak bo'lsa, shu yerga qo'shish mumkin
    # kb.button(text="📋 Ro'yxat", callback_data="rec_list") 
    kb.adjust(1)
    
    text = "📖 <b>Retseptlar bo'limi:</b>\nKerakli amalni tanlang:"
    
    if isinstance(event, Message):
        await event.answer(text, reply_markup=kb.as_markup())
    else:
        await event.message.edit_text(text, reply_markup=kb.as_markup())

# --- CREATE RECIPE FLOW ---
@router.callback_query(F.data == "rec_create")
async def rec_create_entry(call: CallbackQuery, session: AsyncSession):
    await show_dish_selection(call, session, 1)

@router.callback_query(F.data.startswith("rec_dish_page_"))
async def rec_dish_pagination(call: CallbackQuery, session: AsyncSession):
    page = int(call.data.split("_")[-1])
    await show_dish_selection(call, session, page)

async def show_dish_selection(call: CallbackQuery, session: AsyncSession, page: int):
    page_size = 5
    offset = (page - 1) * page_size
    
    total = await session.scalar(select(func.count()).select_from(Dish).where(Dish.is_active == True))
    result = await session.execute(select(Dish).where(Dish.is_active == True).order_by(Dish.name).limit(page_size).offset(offset))
    dishes = result.scalars().all()
    
    # "rec_dish" prefiksi ishlatiladi
    await call.message.edit_text(
        "🍲 <b>Retsept uchun taomni tanlang:</b>", 
        reply_markup=get_pagination_kb(dishes, page, total, "rec_dish", page_size)
    )

@router.callback_query(F.data.startswith("rec_dish_"))
async def rec_dish_chosen(call: CallbackQuery, state: FSMContext, session: AsyncSession):
    if "page" in call.data: return # Pagination handler alohida
    dish_id = int(call.data.split("_")[-1])
    
    # Validate dish exists
    dish = await session.get(Dish, dish_id)
    if not dish:
        await call.answer("⚠️ Taom topilmadi!", show_alert=True)
        return

    await state.update_data(dish_id=dish_id, ingredients=[])
    await state.set_state(RecipeState.select_product)
    await show_product_selection(call, session, 1)

async def show_product_selection(call: CallbackQuery, session: AsyncSession, page: int):
    page_size = 5
    offset = (page - 1) * page_size
    
    total = await session.scalar(select(func.count()).select_from(Product).where(Product.is_active == True))
    result = await session.execute(select(Product).where(Product.is_active == True).order_by(Product.name).limit(page_size).offset(offset))
    products = result.scalars().all()
    
    await call.message.edit_text(
        "🥕 <b>Ingredient tanlang:</b>", 
        reply_markup=get_pagination_kb(products, page, total, "rec_prod", page_size)
    )

@router.callback_query(RecipeState.select_product, F.data.startswith("rec_prod_"))
async def rec_prod_chosen(call: CallbackQuery, state: FSMContext, session: AsyncSession):
    if "page" in call.data:
        page = int(call.data.split("_")[-1])
        await show_product_selection(call, session, page)
        return

    prod_id = int(call.data.split("_")[-1])
    await state.update_data(current_prod_id=prod_id)
    await state.set_state(RecipeState.amount)
    await call.message.edit_text("⚖️ <b>1 porsiya uchun miqdor kiriting:</b>")

@router.message(RecipeState.amount)
async def rec_amount(message: Message, state: FSMContext):
    try:
        amount = Decimal(message.text.replace(',', '.'))
        if amount <= 0: raise ValueError
    except:
        await message.answer("⚠️ Iltimos, to'g'ri raqam kiriting!")
        return
    
    data = await state.get_data()
    ingredients = data.get('ingredients', [])
    
    # Check duplicate
    if any(i['product_id'] == data['current_prod_id'] for i in ingredients):
        await message.answer("⚠️ Bu mahsulot allaqachon qo'shilgan!")
    else:
        ingredients.append({'product_id': data['current_prod_id'], 'amount': str(amount)})
        await state.update_data(ingredients=ingredients)
    
    kb = InlineKeyboardBuilder()
    kb.button(text="➕ Yana qo‘shish", callback_data="rec_add_more")
    kb.button(text="✔️ Yakunlash", callback_data="rec_finish")
    kb.adjust(1)
    
    await message.answer(f"✅ Ingredient qo'shildi. Jami: {len(ingredients)} ta.", reply_markup=kb.as_markup())

@router.callback_query(F.data == "rec_add_more")
async def rec_add_more(call: CallbackQuery, state: FSMContext, session: AsyncSession):
    await state.set_state(RecipeState.select_product)
    await show_product_selection(call, session, 1)

@router.callback_query(F.data == "rec_finish")
async def rec_finish(call: CallbackQuery, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    try:
        for ing in data['ingredients']:
            ri = RecipeIngredient(
                dish_id=data['dish_id'], 
                product_id=ing['product_id'], 
                amount=Decimal(ing['amount'])
            )
            session.add(ri)
        await session.commit()
        await call.message.edit_text("✅ Retsept muvaffaqiyatli saqlandi!", reply_markup=get_back_kb("menu_recipes"))
    except Exception as e:
        await call.message.answer(f"⚠️ Xatolik: {e}")
    await state.clear()
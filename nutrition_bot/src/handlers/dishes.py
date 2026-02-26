# path: src/handlers/dishes.py
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from html import escape

from src.models.dish import Dish, MealType, DishCategory
from src.states.states import DishState, DishEditState
from src.keyboards.builders import get_back_kb, get_confirm_kb, get_pagination_kb
from aiogram.utils.keyboard import InlineKeyboardBuilder

router = Router()

# --- ASOSIY MENYU ---
@router.message(F.text == "🍲 Taomlar")
async def dishes_menu_text(message: Message):
    await show_dishes_menu(message)

@router.callback_query(F.data == "menu_dishes")
async def dishes_menu_callback(call: CallbackQuery):
    await show_dishes_menu(call)

async def show_dishes_menu(event: Message | CallbackQuery):
    kb = InlineKeyboardBuilder()
    kb.button(text="➕ Taom qo‘shish", callback_data="dish_add")
    kb.button(text="📋 Ro‘yxat", callback_data="dish_list_page_1")
    kb.adjust(1)
    kb.row(get_back_kb("admin_home").inline_keyboard[0][0])
    
    text = "🍲 <b>Taomlar bo'limi:</b>\nKerakli amalni tanlang:"
    if isinstance(event, Message): await event.answer(text, reply_markup=kb.as_markup())
    else: await event.message.edit_text(text, reply_markup=kb.as_markup())

# --- TAOM QO'SHISH ---
@router.callback_query(F.data == "dish_add")
async def dish_add_start(call: CallbackQuery, state: FSMContext):
    await state.set_state(DishState.name)
    await call.message.edit_text("🍲 <b>Taom nomini kiriting:</b>", reply_markup=get_back_kb("menu_dishes"))

@router.message(DishState.name)
async def dish_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(DishState.meal_type)
    kb = InlineKeyboardBuilder()
    for mt in MealType: kb.button(text=mt.value, callback_data=f"mt_{mt.value}")
    kb.adjust(2)
    await message.answer("📚 <b>Taom vaqtini tanlang:</b>", reply_markup=kb.as_markup())

@router.callback_query(DishState.meal_type, F.data.startswith("mt_"))
async def dish_type(call: CallbackQuery, state: FSMContext):
    m_type = call.data.split("_", 1)[1]
    await state.update_data(meal_type=m_type)
    await state.set_state(DishState.category)
    
    categories = []
    if m_type == MealType.NONUSHTA.value:
        categories = [DishCategory.ASOSIY, DishCategory.NON, DishCategory.KOMPOT_CHOY, DishCategory.QOSHIMCHA]
    elif m_type == MealType.TUSHLIK.value:
        categories = [DishCategory.BIRINCHI, DishCategory.IKKINCHI, DishCategory.SALAT, DishCategory.KOMPOT_CHOY, DishCategory.NON]
    elif m_type == MealType.KECHKI_OVQAT.value:
        categories = [DishCategory.ASOSIY, DishCategory.SALAT, DishCategory.KOMPOT_CHOY, DishCategory.NON]
    elif m_type == MealType.TOLMA_CHOY.value:
        categories = [DishCategory.YOGURT, DishCategory.PISHIRIQ, DishCategory.SOMSA, DishCategory.KOMPOT_CHOY, DishCategory.QOSHIMCHA]
        
    kb = InlineKeyboardBuilder()
    for cat in categories: kb.button(text=cat.value, callback_data=f"cat_{cat.value}")
    kb.adjust(2)
    await call.message.edit_text("📂 <b>Bo‘limni tanlang:</b>", reply_markup=kb.as_markup())

@router.callback_query(DishState.category, F.data.startswith("cat_"))
async def dish_cat(call: CallbackQuery, state: FSMContext):
    cat = call.data.split("_", 1)[1]
    await state.update_data(category=cat)
    data = await state.get_data()
    text = f"🍲 <b>Tasdiqlang:</b>\n\nNomi: {data['name']}\nVaqti: {data['meal_type']}\nBo'lim: {cat}"
    await state.set_state(DishState.confirm)
    await call.message.edit_text(text, reply_markup=get_confirm_kb("dish"))

@router.callback_query(DishState.confirm, F.data == "dish_save")
async def dish_save(call: CallbackQuery, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    try:
        session.add(Dish(name=data['name'], meal_type=data['meal_type'], category=data['category']))
        await session.commit()
        await call.message.edit_text("✅ Taom saqlandi!", reply_markup=get_back_kb("menu_dishes"))
    except Exception as e:
        await session.rollback()
        if "unique constraint" in str(e).lower():
            await call.message.answer(f"⚠️ <b>Xato:</b> '{data['name']}' nomli taom allaqachon mavjud!")
        else:
            await call.message.answer(f"⚠️ <b>Xato:</b> {escape(str(e))}")
    await state.clear()

# --- RO'YXAT VA BOSHQARISH ---

@router.callback_query(F.data.startswith("dish_list_page_"))
async def dish_list(call: CallbackQuery, session: AsyncSession):
    page = int(call.data.split("_")[-1])
    page_size = 5
    offset = (page - 1) * page_size
    total = await session.scalar(select(func.count()).select_from(Dish).where(Dish.is_active == True))
    result = await session.execute(select(Dish).where(Dish.is_active == True).order_by(Dish.name).limit(page_size).offset(offset))
    dishes = result.scalars().all()
    await call.message.edit_text("📋 <b>Taomlar ro‘yxati:</b>", reply_markup=get_pagination_kb(dishes, page, total, "dish_list", page_size))

# Taom tafsilotlari (Tahrirlash va O'chirish tugmalari bilan)
@router.callback_query(F.data.startswith("dish_list_") & ~F.data.contains("page"))
async def dish_details(call: CallbackQuery, session: AsyncSession):
    dish_id = int(call.data.split("_")[-1])
    dish = await session.get(Dish, dish_id)
    
    if not dish:
        await call.answer("Taom topilmadi!", show_alert=True)
        return

    text = (
        f"🍲 <b>Taom ma'lumotlari:</b>\n\n"
        f"🆔 ID: {dish.id}\n"
        f"🏷 Nomi: <b>{dish.name}</b>\n"
        f"🍽 Vaqti: {dish.meal_type.value}\n"
        f"📂 Bo'lim: {dish.category.value}"
    )
    
    kb = InlineKeyboardBuilder()
    kb.button(text="✏️ Vaqtni o'zgartirish", callback_data=f"dish_edit_mt_{dish.id}")
    kb.button(text="🗑 O'chirish", callback_data=f"dish_del_conf_{dish.id}")
    kb.row(get_back_kb("dish_list_page_1").inline_keyboard[0][0])
    
    await call.message.edit_text(text, reply_markup=kb.as_markup())

# --- TAHRIRLASH (MEAL TYPE) ---
@router.callback_query(F.data.startswith("dish_edit_mt_"))
async def dish_edit_mt_start(call: CallbackQuery, state: FSMContext, session: AsyncSession):
    dish_id = int(call.data.split("_")[-1])
    dish = await session.get(Dish, dish_id)
    
    await state.update_data(dish_id=dish_id)
    await state.set_state(DishEditState.waiting_for_new_mt)
    
    kb = InlineKeyboardBuilder()
    for mt in MealType:
        kb.button(text=mt.value, callback_data=f"new_mt_{mt.value}")
    kb.adjust(2)
    kb.row(get_back_kb(f"dish_list_{dish_id}").inline_keyboard[0][0])
    
    await call.message.edit_text(
        f"✏️ <b>{dish.name}</b> uchun yangi vaqtni tanlang:",
        reply_markup=kb.as_markup()
    )

@router.callback_query(DishEditState.waiting_for_new_mt, F.data.startswith("new_mt_"))
async def dish_edit_mt_save(call: CallbackQuery, state: FSMContext, session: AsyncSession):
    new_mt = call.data.split("_", 2)[2]
    data = await state.get_data()
    
    dish = await session.get(Dish, data['dish_id'])
    if dish:
        dish.meal_type = new_mt
        await session.commit()
        await call.message.edit_text(f"✅ Taom vaqti <b>{new_mt}</b> ga o'zgartirildi!", reply_markup=get_back_kb("menu_dishes"))
    
    await state.clear()

# --- O'CHIRISH ---
@router.callback_query(F.data.startswith("dish_del_conf_"))
async def dish_del_confirm(call: CallbackQuery):
    dish_id = int(call.data.split("_")[-1])
    kb = InlineKeyboardBuilder()
    kb.button(text="🗑 Ha, o'chirilsin", callback_data=f"dish_del_yes_{dish_id}")
    kb.button(text="❌ Yo'q, qaytish", callback_data=f"dish_list_{dish_id}")
    kb.adjust(1)
    await call.message.edit_text("⚠️ <b>Rostdan ham bu taomni o'chirmoqchimisiz?</b>", reply_markup=kb.as_markup())

@router.callback_query(F.data.startswith("dish_del_yes_"))
async def dish_del_perform(call: CallbackQuery, session: AsyncSession):
    dish_id = int(call.data.split("_")[-1])
    dish = await session.get(Dish, dish_id)
    if dish:
        # Soft delete (is_active = False)
        dish.is_active = False
        await session.commit()
        await call.message.edit_text("✅ Taom o'chirildi.", reply_markup=get_back_kb("menu_dishes"))
    else:
        await call.answer("Xatolik!", show_alert=True)
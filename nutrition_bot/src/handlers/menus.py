# path: src/handlers/menus.py
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from sqlalchemy import select, func, desc, delete
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
from html import escape

from src.models.dish import Dish, MealType, DishCategory
from src.models.menu import Menu, MenuItem
from src.models.bread import BreadVariant
from src.states.states import MenuState
from src.keyboards.builders import get_back_kb, get_confirm_kb
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram_calendar import SimpleCalendar, SimpleCalendarCallback

router = Router()

# --- KONFIGURATSIYA ---
MEAL_CONFIGS = {
    MealType.NONUSHTA.value: [
        (DishCategory.ASOSIY, True, False),
        (DishCategory.KOMPOT_CHOY, True, False),
        (DishCategory.QOSHIMCHA, False, True),
    ],
    MealType.TUSHLIK.value: [
        (DishCategory.BIRINCHI, True, False),
        (DishCategory.IKKINCHI, False, False),
        (DishCategory.SALAT, True, False),
        (DishCategory.KOMPOT_CHOY, True, False),
    ],
    MealType.KECHKI_OVQAT.value: [
        (DishCategory.ASOSIY, True, False),
        (DishCategory.SALAT, True, False),
        (DishCategory.KOMPOT_CHOY, True, False),
    ],
    MealType.TOLMA_CHOY.value: [] # Dinamik boshqariladi
}

@router.message(F.text == "📅 Taomnoma")
async def menu_main_text(message: Message):
    await show_menus_menu(message)

@router.callback_query(F.data == "menu_menus")
async def menu_main_callback(call: CallbackQuery):
    await show_menus_menu(call)

async def show_menus_menu(event: Message | CallbackQuery):
    kb = InlineKeyboardBuilder()
    kb.button(text="➕ Taomnoma tuzish", callback_data="menu_create")
    kb.button(text="📋 Ro'yxatni ko'rish", callback_data="menu_list_page_1")
    kb.adjust(1)
    kb.row(get_back_kb("admin_home").inline_keyboard[0][0])
    text = "📅 <b>Taomnoma bo'limi:</b>"
    if isinstance(event, Message): await event.answer(text, reply_markup=kb.as_markup())
    else: await event.message.edit_text(text, reply_markup=kb.as_markup())

# --- RO'YXAT (GURUHLANGAN) ---
@router.callback_query(F.data.startswith("menu_list_page_"))
async def menu_list(call: CallbackQuery, session: AsyncSession):
    page = int(call.data.split("_")[-1])
    page_size = 5
    offset = (page - 1) * page_size
    total = await session.scalar(select(func.count(func.distinct(Menu.date))))
    stmt = select(Menu.date).distinct().order_by(desc(Menu.date)).limit(page_size).offset(offset)
    dates = (await session.execute(stmt)).scalars().all()
    if not dates:
        await call.message.edit_text("📭 Taomnomalar yo'q.", reply_markup=get_back_kb("menu_menus"))
        return
    kb = InlineKeyboardBuilder()
    for d in dates: kb.button(text=f"📅 {d.strftime('%d.%m.%Y')}", callback_data=f"menu_date_{d.strftime('%Y-%m-%d')}")
    kb.adjust(1)
    tp = (total + page_size - 1) // page_size
    p_row = []
    if page > 1: p_row.append(InlineKeyboardBuilder().button(text="⬅️", callback_data=f"menu_list_page_{page-1}").as_markup().inline_keyboard[0][0])
    p_row.append(InlineKeyboardBuilder().button(text=f"{page}/{tp}", callback_data="noop").as_markup().inline_keyboard[0][0])
    if page < tp: p_row.append(InlineKeyboardBuilder().button(text="➡️", callback_data=f"menu_list_page_{page+1}").as_markup().inline_keyboard[0][0])
    if p_row: kb.row(*p_row)
    kb.row(get_back_kb("menu_menus").inline_keyboard[0][0])
    await call.message.edit_text("📋 <b>Sanalardan birini tanlang:</b>", reply_markup=kb.as_markup())

@router.callback_query(F.data.startswith("menu_date_"))
async def menu_date_details(call: CallbackQuery, session: AsyncSession):
    date_str = call.data.split("_")[-1]
    selected_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    stmt = select(Menu).where(Menu.date == selected_date).order_by(Menu.meal_type)
    menus = (await session.execute(stmt)).scalars().all()
    kb = InlineKeyboardBuilder()
    for m in menus: kb.button(text=f"🍽 {m.meal_type.value}", callback_data=f"menu_view_{m.id}")
    kb.adjust(1).row(get_back_kb("menu_list_page_1").inline_keyboard[0][0])
    await call.message.edit_text(f"📅 <b>Sana: {selected_date.strftime('%d.%m.%Y')}</b>", reply_markup=kb.as_markup())

@router.callback_query(F.data.startswith("menu_view_"))
async def menu_view(call: CallbackQuery, session: AsyncSession):
    menu_id = int(call.data.split("_")[-1])
    stmt = select(Menu).options(selectinload(Menu.items).selectinload(MenuItem.dish), selectinload(Menu.bread)).where(Menu.id == menu_id)
    menu = (await session.execute(stmt)).scalar_one_or_none()
    if not menu: return
    bread_text = f"{menu.bread.weight}gr" if menu.bread else "Yo'q"
    text = f"📅 <b>Sana:</b> {menu.date}\n🍽 <b>Vaqt:</b> {menu.meal_type.value}\n🍞 <b>Non:</b> {bread_text}\n\n<b>Taomlar:</b>\n"
    for item in menu.items: text += f"▫️ {item.category_snapshot.value}: <b>{escape(item.dish.name)}</b>\n"
    kb = InlineKeyboardBuilder()
    kb.button(text="✏️ Tahrirlash", callback_data=f"menu_edit_{menu.id}")
    kb.button(text="🗑 O'chirish", callback_data=f"menu_del_confirm_{menu.id}")
    kb.row(get_back_kb(f"menu_date_{menu.date.strftime('%Y-%m-%d')}").inline_keyboard[0][0])
    await call.message.edit_text(text, reply_markup=kb.as_markup())

# --- TAHRIRLASH ---
@router.callback_query(F.data.startswith("menu_edit_"))
async def menu_edit_start(call: CallbackQuery, state: FSMContext, session: AsyncSession):
    menu_id = int(call.data.split("_")[-1])
    menu = await session.get(Menu, menu_id)
    if not menu: return
    await state.update_data(edit_menu_id=menu_id, date=menu.date.strftime("%Y-%m-%d"), meal_type=menu.meal_type.value, selected_items=[], current_cat_idx=0)
    await call.answer("Tahrirlash boshlandi")
    if menu.meal_type == MealType.TOLMA_CHOY: await start_tolma_flow(call, state)
    else: await ask_next_category(call, state, session)

# --- TUZISH ---
@router.callback_query(F.data == "menu_create")
async def menu_create_start(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(MenuState.select_date)
    await call.message.edit_text("📅 <b>Sana tanlang:</b>", reply_markup=await SimpleCalendar().start_calendar())

@router.callback_query(MenuState.select_date, SimpleCalendarCallback.filter())
async def process_date(call: CallbackQuery, callback_data: SimpleCalendarCallback, state: FSMContext):
    selected, date = await SimpleCalendar().process_selection(call, callback_data)
    if selected:
        await state.update_data(date=date.strftime("%Y-%m-%d"))
        await state.set_state(MenuState.select_meal_type)
        kb = InlineKeyboardBuilder()
        for mt in MealType: kb.button(text=mt.value, callback_data=f"mmt_{mt.value}")
        kb.adjust(2).row(get_back_kb("menu_menus").inline_keyboard[0][0])
        await call.message.edit_text(f"📅 Sana: {date.strftime('%d.%m.%Y')}\n🍽 <b>Vaqtni tanlang:</b>", reply_markup=kb.as_markup())

@router.callback_query(MenuState.select_meal_type, F.data.startswith("mmt_"))
async def menu_meal_type(call: CallbackQuery, state: FSMContext, session: AsyncSession):
    mt_str = call.data.split("_", 1)[1]
    await state.update_data(meal_type=mt_str, selected_items=[], current_cat_idx=0)
    if mt_str == MealType.TOLMA_CHOY.value: await start_tolma_flow(call, state)
    else: await ask_next_category(call, state, session)

# --- TOLMA CHOY FLOW ---
async def start_tolma_flow(call: CallbackQuery, state: FSMContext):
    kb = InlineKeyboardBuilder()
    kb.button(text="🥟 Somsa", callback_data="tmain_SOMSA")
    kb.button(text="🍰 Pishiriq", callback_data="tmain_PISHIRIQ")
    kb.button(text="🥛 Yogurt", callback_data="tmain_YOGURT")
    kb.adjust(1)
    await state.set_state(MenuState.select_tolma_main_cat)
    await call.message.edit_text("☕️ <b>Tolma choy:</b> Asosiy taom qaysi bo'limda?", reply_markup=kb.as_markup())

@router.callback_query(MenuState.select_tolma_main_cat, F.data.startswith("tmain_"))
async def handle_tolma_main_cat(call: CallbackQuery, state: FSMContext, session: AsyncSession):
    cat_str = call.data.split("_")[1]
    tolma_steps = [(cat_str, True, False), (DishCategory.QOSHIMCHA.value, False, True), (DishCategory.KOMPOT_CHOY.value, False, False)]
    await state.update_data(tolma_steps=tolma_steps, current_cat_idx=0)
    await ask_next_category(call, state, session)

# --- ASOSIY MANTIQ ---
async def ask_next_category(call: CallbackQuery, state: FSMContext, session: AsyncSession, force_show_dishes: bool = False):
    data = await state.get_data()
    mt = data['meal_type']
    idx = data['current_cat_idx']
    configs = data.get('tolma_steps') if mt == MealType.TOLMA_CHOY.value else MEAL_CONFIGS.get(mt)

    if idx >= len(configs):
        if mt == MealType.TOLMA_CHOY.value:
            await state.update_data(bread_variant_id=None)
            await show_confirm_step(call, state)
        else: await select_bread_step(call, state, session)
        return

    cat, is_required, is_multiple = configs[idx]
    cat_val = cat.value if hasattr(cat, 'value') else cat

    # Savollar
    if mt == MealType.TUSHLIK.value and cat_val == DishCategory.IKKINCHI.value and not force_show_dishes:
        kb = InlineKeyboardBuilder()
        kb.button(text="✅ Ha, bor", callback_data="ask_sec_yes")
        kb.button(text="❌ Yo'q", callback_data="ask_sec_no")
        return await call.message.edit_text("🍲 <b>Ikkinchi taom bormi?</b>", reply_markup=kb.adjust(2).as_markup())

    if cat_val == DishCategory.QOSHIMCHA.value and not force_show_dishes:
        kb = InlineKeyboardBuilder()
        kb.button(text="✅ Ha, bor", callback_data="ask_ext_yes")
        kb.button(text="❌ Yo'q", callback_data="ask_ext_no")
        return await call.message.edit_text("➕ <b>Qo'shimcha bormi?</b>", reply_markup=kb.adjust(2).as_markup())

    if mt == MealType.TOLMA_CHOY.value and cat_val == DishCategory.KOMPOT_CHOY.value and not force_show_dishes:
        kb = InlineKeyboardBuilder()
        kb.button(text="✅ Ha, bor", callback_data="ask_drink_yes")
        kb.button(text="❌ Yo'q", callback_data="ask_drink_no")
        return await call.message.edit_text("☕️ <b>Kompot yoki choy bormi?</b>", reply_markup=kb.adjust(2).as_markup())

    stmt = select(Dish).where(Dish.category == cat_val, Dish.meal_type == mt, Dish.is_active == True)
    dishes = (await session.execute(stmt)).scalars().all()

    if not dishes:
        await state.update_data(current_cat_idx=idx + 1)
        return await ask_next_category(call, state, session)

    kb = InlineKeyboardBuilder()
    for d in dishes:
        prefix = "✅ " if any(i['dish_id'] == d.id for i in data.get('selected_items', [])) else ""
        kb.button(text=f"{prefix}{d.name}", callback_data=f"m_dish_{d.id}")
    
    await state.set_state(MenuState.selecting_items)
    await call.message.edit_text(f"🍽 <b>{cat_val}</b> tanlang:", reply_markup=kb.adjust(1).as_markup())

@router.callback_query(F.data.startswith("ask_sec_"))
async def handle_sec_ask(call: CallbackQuery, state: FSMContext, session: AsyncSession):
    if call.data == "ask_sec_no":
        data = await state.get_data()
        await state.update_data(current_cat_idx=data.get('current_cat_idx', 0) + 1)
        await ask_next_category(call, state, session)
    else: await ask_next_category(call, state, session, force_show_dishes=True)

@router.callback_query(F.data.startswith("ask_ext_"))
async def handle_ext_ask(call: CallbackQuery, state: FSMContext, session: AsyncSession):
    if call.data == "ask_ext_no":
        data = await state.get_data()
        await state.update_data(current_cat_idx=data.get('current_cat_idx', 0) + 1)
        await ask_next_category(call, state, session)
    else: await ask_next_category(call, state, session, force_show_dishes=True)

@router.callback_query(F.data.startswith("ask_drink_"))
async def handle_drink_ask(call: CallbackQuery, state: FSMContext, session: AsyncSession):
    if call.data == "ask_drink_no":
        data = await state.get_data()
        await state.update_data(current_cat_idx=data.get('current_cat_idx', 0) + 1)
        await ask_next_category(call, state, session)
    else: await ask_next_category(call, state, session, force_show_dishes=True)

@router.callback_query(MenuState.selecting_items, F.data.startswith("m_dish_"))
async def menu_dish_sel(call: CallbackQuery, state: FSMContext, session: AsyncSession):
    dish_id = int(call.data.split("_")[-1])
    data = await state.get_data()
    mt = data['meal_type']
    idx = data['current_cat_idx']
    configs = data.get('tolma_steps') if mt == MealType.TOLMA_CHOY.value else MEAL_CONFIGS.get(mt)
    cat, _, is_multiple = configs[idx]
    cat_val = cat.value if hasattr(cat, 'value') else cat
    
    items = data.get('selected_items', [])
    existing = next((i for i in items if i['dish_id'] == dish_id), None)
    if is_multiple and existing: items.remove(existing)
    else: items.append({'dish_id': dish_id, 'category': cat_val})
    await state.update_data(selected_items=items)
    
    if cat_val == DishCategory.QOSHIMCHA.value:
        kb = InlineKeyboardBuilder()
        kb.button(text="✅ Ha, bor", callback_data="ask_ext_yes")
        kb.button(text="❌ Yo'q", callback_data="ask_ext_no")
        await call.message.edit_text("➕ <b>Yana qo'shimcha bormi?</b>", reply_markup=kb.adjust(2).as_markup())
    else:
        await state.update_data(current_cat_idx=idx + 1)
        await ask_next_category(call, state, session)

async def select_bread_step(call: CallbackQuery, state: FSMContext, session: AsyncSession):
    await state.set_state(MenuState.select_bread)
    breads = (await session.execute(select(BreadVariant).where(BreadVariant.is_active==True).order_by(BreadVariant.weight))).scalars().all()
    
    # Non yo'q bo'lsa — tasdiqlashga o'tamiz
    if not breads:
        await state.update_data(bread_variant_id=None)
        await show_confirm_step(call, state)
        return
    
    kb = InlineKeyboardBuilder()
    for b in breads: kb.button(text=f"🍞 {b.weight}gr", callback_data=f"bread_{b.id}")
    kb.adjust(len(breads)).row(get_back_kb("menu_menus").inline_keyboard[0][0])
    await call.message.edit_text("🍞 <b>Non miqdorini tanlang:</b>", reply_markup=kb.as_markup())

@router.callback_query(MenuState.select_bread, F.data.startswith("bread_"))
async def menu_bread_selected(call: CallbackQuery, state: FSMContext):
    await state.update_data(bread_variant_id=int(call.data.split("_")[1]))
    await show_confirm_step(call, state)

async def show_confirm_step(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    text = f"📋 <b>Tasdiqlang:</b>\n📅 Sana: {data['date']}\n🍽 Vaqt: {data['meal_type']}\n🍲 Taomlar: {len(data['selected_items'])} ta"
    await state.set_state(MenuState.confirm)
    await call.message.edit_text(text, reply_markup=get_confirm_kb("menu"))

@router.callback_query(MenuState.confirm, F.data == "menu_save")
async def menu_save_final(call: CallbackQuery, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    edit_id = data.get('edit_menu_id')
    try:
        if edit_id:
            menu = await session.get(Menu, edit_id)
            menu.bread_variant_id = data.get('bread_variant_id')
            await session.execute(delete(MenuItem).where(MenuItem.menu_id == edit_id))
            for item in data['selected_items']:
                session.add(MenuItem(menu_id=edit_id, dish_id=item['dish_id'], category_snapshot=item['category']))
            await session.commit()
            await call.message.edit_text("✅ Yangilandi!", reply_markup=get_back_kb("menu_list_page_1"))
        else:
            new_menu = Menu(date=datetime.strptime(data['date'], "%Y-%m-%d").date(), meal_type=data['meal_type'], bread_variant_id=data.get('bread_variant_id'))
            session.add(new_menu)
            await session.flush()
            for item in data['selected_items']:
                session.add(MenuItem(menu_id=new_menu.id, dish_id=item['dish_id'], category_snapshot=item['category']))
            await session.commit()
            await call.message.edit_text("✅ Saqlandi!", reply_markup=get_back_kb("menu_menus"))
    except Exception as e:
        await session.rollback()
        await call.message.edit_text(f"⚠️ Xato: {escape(str(e))}", reply_markup=get_back_kb("menu_menus"))
    await state.clear()

@router.callback_query(F.data.startswith("menu_del_confirm_"))
async def menu_del_confirm(call: CallbackQuery):
    menu_id = int(call.data.split("_")[-1])
    kb = InlineKeyboardBuilder()
    kb.button(text="🗑 Ha, o'chirilsin", callback_data=f"menu_del_yes_{menu_id}")
    kb.button(text="❌ Yo'q, qaytish", callback_data=f"menu_view_{menu_id}")
    kb.adjust(1)
    await call.message.edit_text("⚠️ O'chirilsinmi?", reply_markup=kb.as_markup())

@router.callback_query(F.data.startswith("menu_del_yes_"))
async def menu_del_perform(call: CallbackQuery, session: AsyncSession):
    menu_id = int(call.data.split("_")[-1])
    menu = await session.get(Menu, menu_id)
    if menu:
        await session.delete(menu)
        await session.commit()
        await call.message.edit_text("✅ O'chirildi.", reply_markup=get_back_kb("menu_list_page_1"))
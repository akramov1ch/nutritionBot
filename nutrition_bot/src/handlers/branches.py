# path: src/handlers/branches.py
import random
import string
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from html import escape

from src.models.branch import Branch
from src.models.user import User, UserRole
from src.states.states import BranchState
from src.keyboards.builders import get_back_kb, get_confirm_kb, get_pagination_kb, get_skip_kb
from aiogram.utils.keyboard import InlineKeyboardBuilder

router = Router()

def generate_password(length=8):
    characters = string.ascii_letters + string.digits
    return ''.join(random.choices(characters, k=length))

# --- ASOSIY MENYU ---
@router.message(F.text == "🏫 Filiallar")
async def branch_menu_text(message: Message):
    await show_branches_menu(message)

@router.callback_query(F.data == "menu_branches")
async def branch_menu_callback(call: CallbackQuery):
    await show_branches_menu(call)

async def show_branches_menu(event: Message | CallbackQuery):
    kb = InlineKeyboardBuilder()
    kb.button(text="➕ Filial qo‘shish", callback_data="branch_add")
    kb.button(text="📋 Ro‘yxat", callback_data="branch_list_page_1")
    kb.adjust(1)
    kb.row(get_back_kb("admin_home").inline_keyboard[0][0])
    
    text = "🏫 <b>Filiallar bo'limi:</b>\nKerakli amalni tanlang:"
    if isinstance(event, Message): await event.answer(text, reply_markup=kb.as_markup())
    else: await event.message.edit_text(text, reply_markup=kb.as_markup())

# --- RO'YXAT VA PAGINATSIYA ---
@router.callback_query(F.data.startswith("branch_list_page_"))
async def branch_list(call: CallbackQuery, session: AsyncSession):
    page = int(call.data.split("_")[-1])
    page_size = 5
    offset = (page - 1) * page_size
    
    total = await session.scalar(select(func.count()).select_from(Branch).where(Branch.is_active == True))
    result = await session.execute(
        select(Branch).where(Branch.is_active == True).order_by(Branch.name).limit(page_size).offset(offset)
    )
    branches = result.scalars().all()
    
    await call.message.edit_text(
        "📋 <b>Filialni tanlang:</b>", 
        reply_markup=get_pagination_kb(branches, page, total, "branch_view", page_size)
    )

# --- FILIAL TAFSILOTLARI VA O'CHIRISH ---
@router.callback_query(F.data.startswith("branch_view_") & ~F.data.contains("page"))
async def branch_details(call: CallbackQuery, session: AsyncSession):
    branch_id = int(call.data.split("_")[-1])
    branch = await session.get(Branch, branch_id)
    
    if not branch:
        await call.answer("Filial topilmadi!", show_alert=True)
        return

    text = (
        f"🏫 <b>Filial ma'lumotlari:</b>\n\n"
        f"📍 Nomi: <b>{branch.name}</b>\n"
        f"👨‍🎓 O'quvchilar: <b>{branch.student_count} ta</b>\n"
        f"📊 Sheets Tab: <b>{branch.sheet_name or 'Biriktirilmagan'}</b>"
    )
    
    kb = InlineKeyboardBuilder()
    kb.button(text="🗑 Filialni o'chirish", callback_data=f"branch_del_conf_{branch.id}")
    kb.row(get_back_kb("branch_list_page_1").inline_keyboard[0][0])
    
    await call.message.edit_text(text, reply_markup=kb.as_markup())

@router.callback_query(F.data.startswith("branch_del_conf_"))
async def branch_del_confirm(call: CallbackQuery):
    branch_id = int(call.data.split("_")[-1])
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Ha, o'chirilsin", callback_data=f"branch_del_yes_{branch_id}")
    kb.button(text="❌ Yo'q, qaytish", callback_data=f"branch_view_{branch_id}")
    kb.adjust(1)
    await call.message.edit_text("⚠️ <b>Rostdan ham ushbu filialni o'chirmoqchimisiz?</b>\nBarcha xodimlar loginlari ham o'chib ketadi!", reply_markup=kb.as_markup())

@router.callback_query(F.data.startswith("branch_del_yes_"))
async def branch_del_execute(call: CallbackQuery, session: AsyncSession):
    branch_id = int(call.data.split("_")[-1])
    branch = await session.get(Branch, branch_id)
    if branch:
        await session.delete(branch)
        await session.commit()
        await call.answer("Filial o'chirildi", show_alert=True)
        await show_branches_menu(call)
    else:
        await call.answer("Xatolik!")

# --- QO'SHISH JARAYONI ---
@router.callback_query(F.data == "branch_add")
async def branch_add(call: CallbackQuery, state: FSMContext):
    await state.set_state(BranchState.name)
    await call.message.edit_text("🏫 <b>Filial nomini kiriting:</b>", reply_markup=get_back_kb("menu_branches"))

@router.message(BranchState.name)
async def branch_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(BranchState.count)
    await message.answer(f"👨‍🎓 <b>'{message.text}' uchun boshlang'ich o'quvchilar sonini kiriting:</b>", reply_markup=get_back_kb("menu_branches"))

@router.message(BranchState.count)
async def branch_count(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("⚠️ Raqam kiriting!")
        return
    await state.update_data(count=int(message.text))
    await state.set_state(BranchState.sheet_name)
    await message.answer(
        "📝 <b>Google Sheets'dagi tab (list) nomini kiriting:</b>\n"
        "(Masalan: <code>T-R</code>)\n\n"
        "ℹ️ <i>Agar Google Sheet ishlatmasangiz, o'tkazib yuboring.</i>", 
        reply_markup=get_skip_kb("branch")
    )

@router.callback_query(BranchState.sheet_name, F.data == "branch_skip")
async def branch_sheet_skip(call: CallbackQuery, state: FSMContext):
    await state.update_data(sheet_name=None)
    await state.set_state(BranchState.topic_id)
    await call.message.edit_text(
        "💬 <b>Telegram guruh topic ID sini kiriting:</b>\n"
        "(Guruhda topic ochib, uning ID sini kiriting)\n\n"
        "ℹ️ <i>Agar guruh ishlatmasangiz, o'tkazib yuboring.</i>",
        reply_markup=get_skip_kb("branch_topic")
    )

@router.message(BranchState.sheet_name)
async def branch_sheet_name(message: Message, state: FSMContext):
    await state.update_data(sheet_name=message.text.strip())
    await state.set_state(BranchState.topic_id)
    await message.answer(
        "💬 <b>Telegram guruh topic ID sini kiriting:</b>\n"
        "(Guruhda topic ochib, uning ID sini kiriting)\n\n"
        "ℹ️ <i>Agar guruh ishlatmasangiz, o'tkazib yuboring.</i>",
        reply_markup=get_skip_kb("branch_topic")
    )

@router.callback_query(BranchState.topic_id, F.data == "branch_topic_skip")
async def branch_topic_skip(call: CallbackQuery, state: FSMContext):
    await state.update_data(topic_id=None)
    data = await state.get_data()
    await state.set_state(BranchState.confirm)
    text = f"🏫 <b>Yangi Filial:</b>\n\nNomi: {data['name']}\nO'quvchilar: {data['count']}\nTab: {data.get('sheet_name') or '❌'}\nTopic ID: ❌"
    await call.message.edit_text(text, reply_markup=get_confirm_kb("branch"))

@router.message(BranchState.topic_id)
async def branch_topic_id(message: Message, state: FSMContext):
    if not message.text.lstrip('-').isdigit():
        await message.answer("⚠️ Topic ID raqam bo'lishi kerak!")
        return
    await state.update_data(topic_id=int(message.text.strip()))
    data = await state.get_data()
    await state.set_state(BranchState.confirm)
    text = f"🏫 <b>Yangi Filial:</b>\n\nNomi: {data['name']}\nO'quvchilar: {data['count']}\nTab: {data.get('sheet_name') or '❌'}\nTopic ID: {data['topic_id']}"
    await message.answer(text, reply_markup=get_confirm_kb("branch"))

@router.callback_query(BranchState.confirm, F.data == "branch_save")
async def branch_save(call: CallbackQuery, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    branch_slug = data['name'].lower().replace(" ", "_").replace("(", "").replace(")", "")
    
    try:
        # 1. Filialni yaratish
        new_branch = Branch(
            name=data['name'],
            student_count=data['count'],
            sheet_name=data.get('sheet_name'),
            topic_id=data.get('topic_id'),
        )
        session.add(new_branch)
        await session.flush()

        # 2. Login va parollarni generatsiya qilish
        m_pass = generate_password()
        x_pass = generate_password()
        
        u_mudir = User(username=f"{branch_slug}_mudir", password=m_pass, role=UserRole.XOJALIK_MUDIRI, branch_id=new_branch.id)
        u_xodim = User(username=f"{branch_slug}_oshxona", password=x_pass, role=UserRole.OSHXONA_XODIMI, branch_id=new_branch.id)
        
        session.add_all([u_mudir, u_xodim])
        await session.commit()

        # 3. MANA BU YERDA LOGINLARNI KO'RSATAMIZ:
        res = (
            f"✅ <b>Filial muvaffaqiyatli ochildi!</b>\n\n"
            f"🏫 <b>Filial:</b> {data['name']}\n"
            f"📊 <b>Sheets Tab:</b> {data['sheet_name']}\n\n"
            f"👤 <b>Xo'jalik Mudiri:</b>\n"
            f"Login: <code>{u_mudir.username}</code>\n"
            f"Parol: <code>{m_pass}</code>\n\n"
            f"👤 <b>Oshxona Xodimi:</b>\n"
            f"Login: <code>{u_xodim.username}</code>\n"
            f"Parol: <code>{x_pass}</code>\n\n"
            f"⚠️ <i>Ushbu ma'lumotlarni nusxalab oling!</i>"
        )
        await call.message.edit_text(res, reply_markup=get_back_kb("menu_branches"))

    except Exception as e:
        await session.rollback()
        await call.message.answer(f"⚠️ Xato: {escape(str(e))}")
    
    await state.clear()
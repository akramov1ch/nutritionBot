# path: src/main.py
import asyncio
import logging
from datetime import datetime
from typing import List, Optional

import uvicorn
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from decimal import Decimal

# Ichki modullar
from src.config import settings
from src.database import async_session_maker
from src.models.menu import Menu, MenuItem
from src.models.dish import Dish
from src.models.recipe import RecipeIngredient
from src.models.user import User
from src.models.branch import Branch
from src.handlers import admin, products, dishes, recipes, menus, branches
from src.handlers import supplier
from src.middlewares.auth import RoleMiddleware
from src.middlewares.db import DbSessionMiddleware
from src.utils.sheet_sync import hourly_sync_task
from src.utils.daily_report import build_report_context, generate_pdf, generate_docx

# --- LOGGING ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# --- FASTAPI ---
app = FastAPI(title="Yuksalish Maktabi Nutrition System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- SCHEMAS ---
class LoginRequest(BaseModel):
    username: str
    password: str
    role: str

class UserInfo(BaseModel):
    username: str
    role: str
    branch_id: int
    branch_name: Optional[str] = None
    student_count: int  # <--- BU JUDA MUHIM!

class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserInfo
#Bildirishnoma
class NotificationRequest(BaseModel):
    date: Optional[str] = None
    branch_name: Optional[str] = None
    student_count: int
    nonushta: int
    tushlik: int
    tolma_choy: int
    kechki_ovqat: int

# --- DATABASE DEPENDENCY ---
async def get_db():
    async with async_session_maker() as session:
        try:
            yield session
        finally:
            await session.close()

# --- API ENDPOINTS ---

@app.post("/api/auth/login", response_model=LoginResponse)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    stmt = (
        select(User)
        .options(selectinload(User.branch))
        .where(
            User.username == data.username,
            User.password == data.password,
            User.role == data.role
        )
    )
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Foydalanuvchi nomi, parol yoki rol xato!",
        )
    
    return {
        "access_token": f"token-for-{user.username}",
        "token_type": "bearer",
        "user": {
            "username": user.username,
            "role": user.role,
            "branch_id": user.branch_id,
            "branch_name": user.branch.name if user.branch else "Noma'lum",
            "student_count": user.branch.student_count if user.branch else 0 # <--- BU QATOR SIZDA YO'Q EDI!
        }
    }

@app.api_route("/api/calculate", methods=["GET", "POST"])
@app.api_route("/api/dashboard/calculate", methods=["GET", "POST"])
async def calculate_menu(request: Request, start_date: Optional[str] = None, end_date: Optional[str] = None, db: AsyncSession = Depends(get_db)):
    try:
        # Agar POST bo'lsa va body'da ma'lumot bo'lsa, ularni olamiz
        if request.method == "POST":
            try:
                body = await request.json()
                start_date = start_date or body.get("start_date") or body.get("date")
                end_date = end_date or body.get("end_date") or start_date
            except:
                pass

        if not start_date:
            raise HTTPException(status_code=400, detail="start_date talab qilinadi")
            
        s_date = datetime.strptime(start_date, "%Y-%m-%d").date()
        e_date = datetime.strptime(end_date or start_date, "%Y-%m-%d").date()
        stmt = (
            select(Menu)
            .options(
                selectinload(Menu.items).selectinload(MenuItem.dish).selectinload(Dish.ingredients).selectinload(RecipeIngredient.product),
                selectinload(Menu.bread)
            )
            .where(Menu.date.between(s_date, e_date))
            .order_by(Menu.date)
        )
        result = await db.execute(stmt)
        return result.scalars().all()
    except Exception as e:
        logger.error(f"API Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/branch/student-count")
async def get_branch_student_count(username: str, db: AsyncSession = Depends(get_db)):
    stmt = (
        select(User)
        .options(selectinload(User.branch))
        .where(User.username == username)
    )
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user or not user.branch:
        raise HTTPException(status_code=404, detail="Foydalanuvchi yoki filial topilmadi")

    sc = user.branch.student_count
    return {
        "student_count": sc,
        "branch_name": user.branch.name,
        "nonushta": round(sc * 0.3),
        "tushlik": sc,
        "tolma_choy": sc,
        "kechki_ovqat": 0,
    }


# ─── DAILY REPORT HELPER ───────────────────────────────────────────────────
async def _get_daily_items(username: str, date_str: str, db: AsyncSession):
    """Username va sana bo'yicha filialning kunlik mahsulot ro'yxatini hisoblaydi"""
    from datetime import date as date_type
    stmt = select(User).options(selectinload(User.branch)).where(User.username == username)
    user = (await db.execute(stmt)).scalar_one_or_none()
    if not user or not user.branch:
        raise HTTPException(status_code=404, detail="Foydalanuvchi yoki filial topilmadi")

    try:
        report_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="Sana formati noto'g'ri (YYYY-MM-DD)")

    branch = user.branch
    stmt2 = (
        select(Menu)
        .options(
            selectinload(Menu.items)
            .selectinload(MenuItem.dish)
            .selectinload(Dish.ingredients)
            .selectinload(RecipeIngredient.product)
        )
        .where(Menu.date == report_date)
    )
    menus_result = await db.execute(stmt2)
    menus = menus_result.scalars().all()

    totals: dict[str, dict] = {}
    for menu in menus:
        for item in menu.items:
            for ing in item.dish.ingredients:
                pname = ing.product.name
                unit = getattr(ing.product, "unit", "kg")
                amount = ing.amount * Decimal(branch.student_count)
                if pname not in totals:
                    totals[pname] = {"product": pname, "amount": float(amount), "unit": unit}
                else:
                    totals[pname]["amount"] += float(amount)

    return branch, report_date, list(totals.values()), len(menus)


@app.get("/api/daily-report")
async def daily_report_json(username: str, date: str, db: AsyncSession = Depends(get_db)):
    branch, report_date, items, menu_count = await _get_daily_items(username, date, db)
    ctx = build_report_context(branch.name, report_date, branch.student_count, items)
    ctx["menu_count"] = menu_count
    return ctx


@app.get("/api/daily-report/pdf")
async def daily_report_pdf(username: str, date: str, db: AsyncSession = Depends(get_db)):
    branch, report_date, items, menu_count = await _get_daily_items(username, date, db)
    ctx = build_report_context(branch.name, report_date, branch.student_count, items)
    pdf_bytes = generate_pdf(ctx)
    filename = f"hisobot_{branch.name}_{date}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/daily-report/docx")
async def daily_report_docx(username: str, date: str, db: AsyncSession = Depends(get_db)):
    branch, report_date, items, menu_count = await _get_daily_items(username, date, db)
    ctx = build_report_context(branch.name, report_date, branch.student_count, items)
    docx_bytes = generate_docx(ctx)
    filename = f"hisobot_{branch.name}_{date}.docx"
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")


# --- TELEGRAM BOT ---
async def start_bot():
    bot = Bot(token=settings.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    app.state.bot = bot # FastAPI ichida ishlatish uchun botni saqlab qo'yamiz
    dp = Dispatcher()
    dp.message.outer_middleware(RoleMiddleware())
    dp.callback_query.outer_middleware(RoleMiddleware())
    dp.update.outer_middleware(DbSessionMiddleware())
    dp.include_routers(admin.router, products.router, dishes.router, recipes.router, menus.router, branches.router, supplier.router)
    logger.info("🤖 Telegram Bot ishga tushdi...")
    await dp.start_polling(bot)

@app.post("/api/notify")
async def notify_admin(data: NotificationRequest):
    bot: Bot = getattr(app.state, "bot", None)
    if not bot:
        raise HTTPException(status_code=500, detail="Bot ishga tushmagan!")
    
    text = (
        f"📊 <b>Yangi hisob-kitob amalga oshirildi!</b>\n\n"
        f"🏫 Filial: <b>{data.branch_name or 'Nomaum'}</b>\n"
        f"📅 Sana: <b>{data.date or 'Bugun'}</b>\n"
        f"👨‍🎓 Jami o'quvchi: <b>{data.student_count}</b>\n\n"
        f"☕ Nonushta: <b>{data.nonushta}</b>\n"
        f"🍲 Tushlik: <b>{data.tushlik}</b>\n"
        f"🍰 Tolma choy: <b>{data.tolma_choy}</b>\n"
        f"🌙 Kechki ovqat: <b>{data.kechki_ovqat}</b>"
    )
    
    # Barcha adminlarga yuborish
    tasks = []
    for admin_id in settings.ALL_ADMINS:
        tasks.append(bot.send_message(chat_id=admin_id, text=text))
    
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)
        
    return {"status": "ok"}

# --- MAIN ---
async def main():
    bot_task = asyncio.create_task(start_bot())
    sync_task = asyncio.create_task(hourly_sync_task())
    config = uvicorn.Config(app, host="0.0.0.0", port=8000, log_level="info")
    server = uvicorn.Server(config)
    logger.info("🌐 FastAPI server http://localhost:8000 manzilida ishga tushdi")
    await server.serve()
    bot_task.cancel()
    sync_task.cancel()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Tizim to'xtatildi")
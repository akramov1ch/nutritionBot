# path: src/utils/sheet_sync.py
import gspread
import logging
import asyncio
import os
from google.oauth2.service_account import Credentials
from sqlalchemy import select
from src.models.branch import Branch
from src.database import async_session_maker
from src.config import settings

# Loglarni sozlash
logger = logging.getLogger(__name__)

async def sync_students_from_sheets():
    """
    Google Sheets'dan barcha filiallar uchun o'quvchilar sonini qayta hisoblaydi.
    H ustuni (index 7) 'amalda' bo'lgan qatorlar sanaladi.
    """
    logger.info("🔄 Google Sheets bilan sinxronizatsiya boshlandi...")
    
    # google_creds.json borligini tekshirish
    if not os.path.exists("google_creds.json"):
        logger.error("🚨 google_creds.json fayli topilmadi! Ildiz papkaga joylashtiring.")
        return

    try:
        # 1. Google API sozlamalari
        scopes = ["https://www.googleapis.com/auth/spreadsheets"]
        creds = Credentials.from_service_account_file("google_creds.json", scopes=scopes)
        client = gspread.authorize(creds)
        
        # .env dagi GOOGLE_SHEET_ID ni tekshirish
        if not settings.GOOGLE_SHEET_ID:
            logger.error("🚨 GOOGLE_SHEET_ID .env faylida ko'rsatilmagan!")
            return
            
        spreadsheet = client.open_by_key(settings.GOOGLE_SHEET_ID)
        
        async with async_session_maker() as session:
            # 2. Bazadan barcha faol va sheet_name biriktirilgan filiallarni olamiz
            stmt = select(Branch).where(Branch.is_active == True, Branch.sheet_name != None)
            result = await session.execute(stmt)
            branches = result.scalars().all()
            
            if not branches:
                return

            for branch in branches:
                try:
                    # Filialga biriktirilgan tabni ochamiz
                    worksheet = spreadsheet.worksheet(branch.sheet_name)
                    
                    # H ustunidagi barcha ma'lumotlarni olamiz (H - bu 8-ustun)
                    h_column = worksheet.col_values(8)
                    
                    # "amalda" so'zini sanaymiz (kichik harflarda va bo'shliqlarsiz)
                    count = sum(1 for val in h_column if val.strip().lower() == "amalda")
                    
                    # Bazadagi sonni yangilaymiz
                    branch.student_count = count
                    logger.info(f"✅ {branch.name} (Tab: {branch.sheet_name}): {count} ta faol o'quvchi.")
                    
                except gspread.exceptions.WorksheetNotFound:
                    logger.error(f"❌ Varaq topilmadi: '{branch.sheet_name}' (Filial: {branch.name})")
                except Exception as e:
                    logger.error(f"❌ {branch.name} filialini yangilashda xato: {e}")
            
            # O'zgarishlarni saqlaymiz
            await session.commit()
            logger.info("🚀 Sinxronizatsiya yakunlandi.")
            
    except Exception as e:
        logger.error(f"🚨 Sheets Sync tizimida jiddiy xato: {e}")

async def hourly_sync_task():
    """Har soatda sinxronizatsiyani ishga tushiruvchi fon vazifasi"""
    # Bot ishga tushganda darhol bir marta sinxronlash uchun 10 soniya kutamiz
    await asyncio.sleep(5)
    while True:
        await sync_students_from_sheets()
        # 3600 soniya = 1 soat
        await asyncio.sleep(3600)

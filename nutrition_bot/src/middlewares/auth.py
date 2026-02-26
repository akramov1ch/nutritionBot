from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery
from src.config import settings

class RoleMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[Any, Dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: Dict[str, Any]
    ) -> Any:
        # Xabar yoki tugma bosgan foydalanuvchini olish
        user = getattr(event, "from_user", None)
        
        # Agar foydalanuvchi ma'lumotlari bo'lmasa (masalan, kanal xabari bo'lsa)
        if not user:
            return await handler(event, data)

        user_id = user.id
        
        # Rolni aniqlash va data ichiga joylash
        if user_id in settings.NUTRI_IDS:
            data["role"] = "nutri"
        elif user_id in settings.SUPPLIER_IDS:
            data["role"] = "supplier"
        else:
            # Ro'yxatda yo'q foydalanuvchilar uchun kirishni taqiqlash
            if isinstance(event, Message):
                await event.answer("⛔ <b>Sizda ruxsat yo‘q.</b>")
            elif isinstance(event, CallbackQuery):
                await event.answer("⛔ Sizda ruxsat yo‘q.", show_alert=True)
            return

        # Handlerga o'tkazish
        return await handler(event, data)
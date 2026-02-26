# path: src/config.py
from pydantic_settings import BaseSettings
from typing import List
import json

class Settings(BaseSettings):
    # Telegram Bot sozlamalari
    BOT_TOKEN: str
    NUTRI_IDS: List[int]
    SUPPLIER_IDS: List[int]
    
    # Ma'lumotlar bazasi sozlamalari
    DB_HOST: str
    DB_PORT: int
    DB_USER: str
    DB_PASS: str
    DB_NAME: str
    
    # Redis sozlamalari
    REDIS_URL: str

    # Google Sheets sozlamalari
    GOOGLE_SHEET_ID: str

    # Telegram guruh ID (masalliq hisobot yuboriladi)
    GROUP_CHAT_ID: int = 0

    @property
    def DATABASE_URL(self) -> str:
        return f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASS}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    @property
    def ALL_ADMINS(self) -> List[int]:
        return self.NUTRI_IDS + self.SUPPLIER_IDS

    class Config:
        env_file = ".env"
        extra = "ignore"

    @classmethod
    def parse_env_var(cls, field_name: str, raw_val: str):
        # List ko'rinishidagi ID'larni JSON formatidan o'girish
        if field_name in ['NUTRI_IDS', 'SUPPLIER_IDS']:
            try:
                return json.loads(raw_val)
            except:
                return []
        return raw_val

settings = Settings()
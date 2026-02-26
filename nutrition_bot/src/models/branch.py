# path: src/models/branch.py
from sqlalchemy import String, Integer, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.models.base import Base
from typing import List

class Branch(Base):
    __tablename__ = "branches"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    student_count: Mapped[int] = mapped_column(Integer, default=0)
    topic_id: Mapped[int | None] = mapped_column(Integer, nullable=True)  # Telegram topic ID
    
    # Google Sheets'dagi tab nomi (masalan: T-R)
    sheet_name: Mapped[str] = mapped_column(String(50), nullable=True)
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Foydalanuvchilar bilan bog'liqlik
    users = relationship("User", back_populates="branch", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Branch(name={self.name}, sheet={self.sheet_name})>"
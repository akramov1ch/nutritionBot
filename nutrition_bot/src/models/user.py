# path: src/models/user.py
from sqlalchemy import String, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.models.base import Base
import enum

class UserRole(str, enum.Enum):
    XOJALIK_MUDIRI = "XOJALIK_MUDIRI"
    OSHXONA_XODIMI = "OSHXONA_XODIMI"

class User(Base):
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    password: Mapped[str] = mapped_column(String(255))  # Soddalik uchun ochiq matn (hashlash tavsiya etiladi)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole))
    
    # Har bir foydalanuvchi bitta filialga tegishli
    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id", ondelete="CASCADE"))
    
    # Aloqalar
    branch = relationship("Branch", back_populates="users")

    def __repr__(self):
        return f"<User(username={self.username}, role={self.role})>"
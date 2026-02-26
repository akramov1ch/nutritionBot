from sqlalchemy import Integer, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from src.models.base import Base

class BreadVariant(Base):
    __tablename__ = "bread_variants"
    id: Mapped[int] = mapped_column(primary_key=True)
    weight: Mapped[int] = mapped_column(Integer, unique=True) # 50, 80, 100, 120
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
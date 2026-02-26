from sqlalchemy import String, Enum, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.models.base import Base
import enum

class MealType(str, enum.Enum):
    NONUSHTA = "NONUSHTA"
    TUSHLIK = "TUSHLIK"
    TOLMA_CHOY = "TOLMA_CHOY"
    KECHKI_OVQAT = "KECHKI_OVQAT"

class DishCategory(str, enum.Enum):
    ASOSIY = "ASOSIY"
    BIRINCHI = "BIRINCHI"
    IKKINCHI = "IKKINCHI"
    SALAT = "SALAT"
    KOMPOT_CHOY = "KOMPOT_CHOY"
    NON = "NON"
    YOGURT = "YOGURT"
    PISHIRIQ = "PISHIRIQ"
    SOMSA = "SOMSA"
    QOSHIMCHA = "QOSHIMCHA" # <--- YANGI QO'SHILDI

class Dish(Base):
    __tablename__ = "dishes"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    meal_type: Mapped[MealType] = mapped_column(Enum(MealType))
    category: Mapped[DishCategory] = mapped_column(Enum(DishCategory))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    ingredients = relationship("RecipeIngredient", back_populates="dish", cascade="all, delete-orphan")
from sqlalchemy import Date, ForeignKey, Enum, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import date
from src.models.base import Base
from src.models.dish import MealType, DishCategory

class Menu(Base):
    __tablename__ = "menus"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[date] = mapped_column(Date)
    meal_type: Mapped[MealType] = mapped_column(Enum(MealType))
    
    # O'ZGARISH: nullable=True qo'shildi (Non bo'lmasligi mumkin)
    bread_variant_id: Mapped[int | None] = mapped_column(ForeignKey("bread_variants.id"), nullable=True)

    bread = relationship("BreadVariant")
    items = relationship("MenuItem", back_populates="menu", cascade="all, delete-orphan")

    __table_args__ = (UniqueConstraint('date', 'meal_type', name='uq_menu_date_type'),)

class MenuItem(Base):
    __tablename__ = "menu_items"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    menu_id: Mapped[int] = mapped_column(ForeignKey("menus.id"))
    dish_id: Mapped[int] = mapped_column(ForeignKey("dishes.id"))
    category_snapshot: Mapped[DishCategory] = mapped_column(Enum(DishCategory))

    menu = relationship("Menu", back_populates="items")
    dish = relationship("Dish")
from sqlalchemy import String, Boolean, Numeric, Enum
from sqlalchemy.orm import Mapped, mapped_column
from src.models.base import Base
import enum
from decimal import Decimal

class UnitType(str, enum.Enum):
    KG = "KG"
    GRAMM = "GRAMM"
    LITR = "LITR"
    ML = "ML"
    DONA = "DONA"

class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    unit: Mapped[UnitType] = mapped_column(Enum(UnitType))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
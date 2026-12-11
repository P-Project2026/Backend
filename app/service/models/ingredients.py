from sqlalchemy import Column, Integer, String, Boolean, Text, Numeric
from app.database import Base


class Ingredient(Base):
    __tablename__ = "ingredients"

    ingredient_id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    category = Column(String(100), nullable=False)
    unit = Column(String(20), nullable=False)
    is_seasoning = Column(Boolean, nullable=False)
    conversion_rule = Column(Text, nullable=False)
    recipe_count = Column(Integer, nullable=False)
    median_quantity = Column(Integer, nullable=False)
    # 표준 단위(g, ml, 개)당 예상 식재료 가격 (원)
    unit_price_krw = Column(Numeric(10, 4), nullable=True)
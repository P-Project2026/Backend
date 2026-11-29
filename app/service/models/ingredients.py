from sqlalchemy import Column, Integer, String, Boolean, Text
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
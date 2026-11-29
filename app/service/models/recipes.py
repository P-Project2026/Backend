from sqlalchemy import Column, Integer, String, Text, JSON
from app.database import Base


class Recipe(Base):
    __tablename__ = "recipes"

    recipe_id = Column(Integer, primary_key=True)
    title = Column(Text, nullable=False)
    servings = Column(String(50), nullable=True)
    cooking_time = Column(String(50), nullable=True)
    difficulty = Column(String(20), nullable=False)
    thumbnail_url = Column(Text, nullable=False)
    ingredients_raw = Column(JSON, nullable=False)
    steps = Column(JSON, nullable=False)
    canonical_dish = Column(String(100), nullable=False)
    ingredients_normalized = Column(JSON, nullable=False)
    main_ingredients = Column(Text, nullable=False)
    seasoning_ingredients = Column(Text, nullable=True)
    servings_num = Column(Integer, nullable=False)
    cooking_time_min = Column(Integer, nullable=False)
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
    # 레시피 전체 인분 기준 예상 시중 가격 (원)
    market_price_krw = Column(Integer, nullable=True)

    # 레시피 전체 인분 기준 예상 직접 조리 비용 (원)
    home_cost_krw = Column(Integer, nullable=True)
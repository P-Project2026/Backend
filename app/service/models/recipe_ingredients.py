from sqlalchemy import Column, Integer, ForeignKey, Numeric
from app.database import Base


class RecipeIngredient(Base):
    __tablename__ = "recipe_ingredients"

    recipe_id = Column(
        Integer,
        ForeignKey("recipes.recipe_id"),
        primary_key=True,
    )

    ingredient_id = Column(
        Integer,
        ForeignKey("ingredients.ingredient_id"),
        primary_key=True,
    )

    quantity = Column(
        Numeric(10, 2),
        nullable=False,
    )
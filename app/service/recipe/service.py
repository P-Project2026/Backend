from sqlalchemy.orm import Session

from app.service.models.recipes import Recipe
from app.service.models.ingredients import Ingredient
from app.service.models.recipe_ingredients import RecipeIngredient


# 레시피 기본 정보 조회
def get_recipe(db: Session, recipe_id: int):
    return (
        db.query(Recipe)
        .filter(Recipe.recipe_id == recipe_id)
        .first()
    )


# 레시피에 필요한 식재료 조회
def get_recipe_ingredients(db: Session, recipe_id: int):
    return (
        db.query(RecipeIngredient, Ingredient)
        .join(
            Ingredient,
            RecipeIngredient.ingredient_id
            == Ingredient.ingredient_id,
        )
        .filter(RecipeIngredient.recipe_id == recipe_id)
        .order_by(Ingredient.ingredient_id)
        .all()
    )
from sqlalchemy.orm import Session
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo
from sqlalchemy import func

from app.service.models.ingredient import UserIngredient
from app.service.models.recipes import Recipe
from app.service.models.ingredients import Ingredient
from app.service.models.recipe_ingredients import RecipeIngredient
from app.service.recipe.schemas import RecipeIngredientResponse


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

# 사용자의 유효한 보유 식재료를 조회하고 식재료별 수량을 합산
def get_owned_quantities(
    db: Session,
    user_id: int
) -> dict[int, Decimal]:

    today = datetime.now(ZoneInfo("Asia/Seoul")).date()

    rows = (
        db.query(
            UserIngredient.ingredient_id,
            func.sum(UserIngredient.quantity).label("total_quantity")
        )
        .filter(
            UserIngredient.user_id == user_id,
            UserIngredient.expires_on >= today
        )
        .group_by(UserIngredient.ingredient_id)
        .all()
    )

    return {
        ingredient_id: total_quantity
        for ingredient_id, total_quantity in rows
    }

# 레시피 필요 식재료와 사용자의 보유 식재료 비교
def compare_ingredients(
    recipe_rows,
    owned_quantities: dict[int, Decimal]
) -> list[RecipeIngredientResponse]:

    ingredients = []

    for recipe_ingredient, ingredient in recipe_rows:

        required = recipe_ingredient.quantity

        owned = owned_quantities.get(
            ingredient.ingredient_id,
            Decimal("0")
        )

        # 필요한 수량이 0인 경우
        if required == 0:
            status = "adjustable"
            missing = Decimal("0")
            display_quantity = "적당량"

        # 필요한 수량이 정해져 있는 경우
        else:
            missing = max(required - owned, Decimal("0"))
            display_quantity = f"{required.normalize():f}{ingredient.unit}"

            if owned >= required:
                status = "owned"
            else:
                status = "missing"

        ingredients.append(
            RecipeIngredientResponse(
                ingredient_id=ingredient.ingredient_id,
                name=ingredient.name,
                quantity=required,
                unit=ingredient.unit,
                is_seasoning=ingredient.is_seasoning,
                display_quantity=display_quantity,
                owned_quantity=owned,
                missing_quantity=missing,
                status=status
            )
        )

    return ingredients

# 사용자 보유 식재료 기반 랜덤 레시피 추천
def get_random_recipe(db: Session, user_id: int):

    # 1. 사용자의 유효한 보유 식재료 조회
    owned_quantities = get_owned_quantities(db, user_id)

    # 2. 보유량이 0보다 큰 식재료 ID 추출
    owned_ids = [
        ingredient_id
        for ingredient_id, quantity in owned_quantities.items()
        if quantity > 0
    ]

    # 3. 보유 식재료 기반 추천
    if owned_ids:
        candidate_ids = (
            db.query(RecipeIngredient.recipe_id)
            .join(
                Ingredient,
                RecipeIngredient.ingredient_id == Ingredient.ingredient_id
            )
            .filter(
                RecipeIngredient.ingredient_id.in_(owned_ids),
                Ingredient.is_seasoning.is_(False)
            )
            .distinct()
            .subquery()
        )

        recipe = (
            db.query(Recipe)
            .join(
                candidate_ids,
                Recipe.recipe_id == candidate_ids.c.recipe_id
            )
            .order_by(func.random())
            .first()
        )

        if recipe is not None:
            return recipe

    # 4. 추천 후보가 없으면 전체 레시피 중 랜덤 추천
    return (
        db.query(Recipe)
        .order_by(func.random())
        .first()
    )
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.service.models.users import User
from app.service.ingredient.ingredient import get_current_user

from app.service.recipe.schemas import (
    RecipeDetailResponse,
    RecipeIngredientResponse,
)
from app.service.recipe.service import (
    get_recipe,
    get_recipe_ingredients,
)


router = APIRouter(prefix="/recipes", tags=["recipes"])


# 레시피 상세 조회
@router.get(
    "/{recipe_id}",
    response_model=RecipeDetailResponse,
    status_code=200,
)
def get_recipe_detail(
    recipe_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 1. 레시피 기본 정보 조회
    recipe = get_recipe(db, recipe_id)

    # 2. 존재하지 않는 레시피 처리
    if recipe is None:
        raise HTTPException(
            status_code=404,
            detail="존재하지 않는 레시피입니다.",
        )

    # 3. 필요 식재료 조회
    rows = get_recipe_ingredients(db, recipe_id)

    ingredients = []

    # 4. 식재료 응답 데이터 구성
    for recipe_ingredient, ingredient in rows:
        quantity = recipe_ingredient.quantity

        if quantity == 0:
            display_quantity = "적당량"
        else:
            display_quantity = (
                f"{quantity.normalize():f}{ingredient.unit}"
            )

        ingredients.append(
            RecipeIngredientResponse(
                ingredient_id=ingredient.ingredient_id,
                name=ingredient.name,
                quantity=quantity,
                unit=ingredient.unit,
                is_seasoning=ingredient.is_seasoning,
                display_quantity=display_quantity,
            )
        )

    # 5. 레시피 상세 정보 반환
    return RecipeDetailResponse(
        recipe_id=recipe.recipe_id,
        canonical_dish=recipe.canonical_dish,
        thumbnail_url=recipe.thumbnail_url,
        servings_num=recipe.servings_num,
        cooking_time_min=recipe.cooking_time_min,
        difficulty=recipe.difficulty,
        ingredients=ingredients,
        steps=recipe.steps,
    )
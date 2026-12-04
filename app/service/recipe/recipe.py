from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.service.models.users import User
from app.service.ingredient.ingredient import get_current_user
from app.service.recipe.schemas import RecipeDetailResponse
from app.service.recipe.service import (
    get_recipe,
    get_recipe_ingredients,
    get_owned_quantities,
    compare_ingredients
)
from app.service.recipe.schemas import RandomRecipeResponse
from app.service.recipe.service import get_random_recipe

router = APIRouter(prefix="/recipes", tags=["recipes"])

# 랜덤 레시피 추천 API
@router.get(
    "/random",
    response_model=RandomRecipeResponse,
    status_code=200
)
def recommend_random_recipe(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    recipe = get_random_recipe(db, current_user.id)

    if recipe is None:
        raise HTTPException(
            status_code=404,
            detail="추천할 수 있는 레시피가 없습니다."
        )

    return RandomRecipeResponse(
        recipe_id=recipe.recipe_id,
        canonical_dish=recipe.canonical_dish
    )

@router.get("/{recipe_id}", response_model=RecipeDetailResponse, status_code=200)
def get_recipe_detail(
    recipe_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 1. 레시피 기본 정보 조회
    recipe = get_recipe(db, recipe_id)

    if recipe is None:
        raise HTTPException(
            status_code=404,
            detail="존재하지 않는 레시피입니다."
        )

    # 2. 레시피에 필요한 식재료 조회
    rows = get_recipe_ingredients(db, recipe_id)

    # 3. 현재 사용자의 보유 식재료 수량 조회
    owned_quantities = get_owned_quantities(db, current_user.id)

    # 4. 필요 식재료와 보유 식재료 비교
    ingredients = compare_ingredients(rows, owned_quantities)

    # 5. 레시피 상세 정보 반환
    return RecipeDetailResponse(
        recipe_id=recipe.recipe_id,
        canonical_dish=recipe.canonical_dish,
        thumbnail_url=recipe.thumbnail_url,
        servings_num=recipe.servings_num,
        cooking_time_min=recipe.cooking_time_min,
        difficulty=recipe.difficulty,
        ingredients=ingredients,
        steps=recipe.steps
    )
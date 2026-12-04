from decimal import Decimal
from typing import Literal
from pydantic import BaseModel


# 레시피에 필요한 개별 식재료 정보
class RecipeIngredientResponse(BaseModel):
    ingredient_id: int
    name: str
    quantity: Decimal
    unit: str
    is_seasoning: bool
    display_quantity: str

    # 사용자 보유 식재료 비교 정보
    owned_quantity: Decimal
    missing_quantity: Decimal
    status: Literal["owned", "missing", "adjustable"]


# 개별 조리 단계 정보
class RecipeStepResponse(BaseModel):
    step: int
    desc: str


# 레시피 상세 조회 응답
class RecipeDetailResponse(BaseModel):
    recipe_id: int
    canonical_dish: str
    thumbnail_url: str
    servings_num: int
    cooking_time_min: int
    difficulty: str
    ingredients: list[RecipeIngredientResponse]
    steps: list[RecipeStepResponse]


# 개별 조리 단계 정보
class RecipeStepResponse(BaseModel):
    step: int
    desc: str


# 레시피 상세 조회 응답
class RecipeDetailResponse(BaseModel):
    recipe_id: int
    canonical_dish: str
    thumbnail_url: str
    servings_num: int
    cooking_time_min: int
    difficulty: str
    ingredients: list[RecipeIngredientResponse]
    steps: list[RecipeStepResponse]

    # 랜덤 레시피 추천 응답
class RandomRecipeResponse(BaseModel):
    recipe_id: int
    canonical_dish: str
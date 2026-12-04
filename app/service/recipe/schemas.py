from decimal import Decimal
from pydantic import BaseModel


# 레시피에 필요한 개별 식재료 정보
class RecipeIngredientResponse(BaseModel):
    ingredient_id: int
    name: str
    quantity: Decimal
    unit: str
    is_seasoning: bool
    display_quantity: str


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
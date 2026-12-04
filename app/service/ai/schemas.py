from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

from app.service.recipe.schemas import RecipeIngredientResponse


# 1. 프론트엔드 -> 백엔드
class RecommendationRequest(BaseModel):
    user_query: str = Field(default="", max_length=500)


# 2. 백엔드 -> AI 서버
class AIFridgeItem(BaseModel):
    name: str
    quantity: Decimal
    unit: str
    expires_on: date
    is_seasoning: bool


class AIRequest(BaseModel):
    user_query: str
    user_fridge: list[AIFridgeItem]
    candidate_k: int = Field(default=20, ge=5, le=100)
    top_n: int = Field(default=5, ge=1, le=20)


# 3. AI 서버 -> 백엔드
class AIRecommendation(BaseModel):
    recipe_id: int
    final_score: float
    badges: list[str]
    reason: str
    matched_main: list[str]
    missing_main: list[str]


class AIResponse(BaseModel):
    priority_mode: str
    top_recipe_ids: list[int]
    recommendations: list[AIRecommendation]


# 4. 백엔드 -> 프론트엔드
class RecommendedRecipeResponse(BaseModel):
    recipe_id: int
    canonical_dish: str
    thumbnail_url: str
    servings_num: int
    cooking_time_min: int
    difficulty: str
    reason: str
    badges: list[str]
    ingredients: list[RecipeIngredientResponse]


class RecommendationResponse(BaseModel):
    recommendations: list[RecommendedRecipeResponse]
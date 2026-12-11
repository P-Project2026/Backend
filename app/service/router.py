from fastapi import APIRouter

from app.service.auth import auth
from app.service.ingredient import ingredient
from app.service.recipe import recipe
from app.service.ai import ai
from app.service.statistics import statistics

router = APIRouter()

# 로그인 관련
router.include_router(auth.router)

# 식재료 관련
router.include_router(ingredient.router)

# 레시피 관련
router.include_router(recipe.router)

# AI 관련
router.include_router(ai.router)

# 누적 절약 금액 관련
router.include_router(statistics.router)
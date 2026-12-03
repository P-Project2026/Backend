from fastapi import APIRouter

from app.service.auth import auth
from app.service.ingredient import ingredient

router = APIRouter()

# 로그인 관련
router.include_router(auth.router)

# 식재료 관련
router.include_router(ingredient.router)
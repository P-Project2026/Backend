from datetime import datetime
from zoneinfo import ZoneInfo
from fastapi import HTTPException

from sqlalchemy.orm import Session

from app.service.models.ingredient import UserIngredient
from app.service.models.ingredients import Ingredient
from app.service.ai.schemas import AIFridgeItem
from app.service.ai.schemas import (
    AIResponse,
    RecommendedRecipeResponse,
    RecommendationResponse
)
from app.service.recipe.service import (
    get_recipe,
    get_recipe_ingredients,
    get_owned_quantities,
    compare_ingredients
)
from app.service.recipe.service import get_owned_input_quantities


def get_user_fridge(db: Session, user_id: int) -> list[AIFridgeItem]:

    # 한국 시간 기준 오늘 날짜
    today = datetime.now(ZoneInfo("Asia/Seoul")).date()

    # 사용자 냉장고 식재료 조회
    rows = (
        db.query(UserIngredient, Ingredient)
        .join(
            Ingredient,
            UserIngredient.ingredient_id == Ingredient.ingredient_id
        )
        .filter(
            UserIngredient.user_id == user_id,
            UserIngredient.expires_on >= today,
            UserIngredient.quantity > 0
        )
        .order_by(UserIngredient.expires_on.asc())
        .all()
    )

    # AI 서버 전달용 데이터 생성
    user_fridge = []

    for user_ingredient, ingredient in rows:
        user_fridge.append(
            AIFridgeItem(
                name=ingredient.name,
                quantity=user_ingredient.quantity,
                unit=ingredient.unit,
                expires_on=user_ingredient.expires_on,
                is_seasoning=ingredient.is_seasoning
            )
        )

    return user_fridge

def build_recommendation_response(
    db: Session,
    user_id: int,
    ai_response: AIResponse
) -> RecommendationResponse:

        # 사용자의 식재료 보유량 조회 (표준 단위)
    owned_quantities = get_owned_quantities(db, user_id)

    # 사용자가 등록한 원본 수량 및 단위 조회
    owned_inputs = get_owned_input_quantities(db, user_id)

    # 최종 추천 레시피를 저장할 리스트
    recommendations = []

    # AI 추천 순서대로 레시피 조회
    for item in ai_response.recommendations:

        recipe = get_recipe(db, item.recipe_id)

        if recipe is None:
            raise HTTPException(
                status_code=502,
                detail="AI 추천 레시피와 DB 데이터가 일치하지 않습니다."
            )

        # 레시피에 필요한 식재료 조회
        recipe_rows = get_recipe_ingredients(
            db, item.recipe_id
        )

        # 필요량과 보유량 비교
        ingredients = compare_ingredients(
            recipe_rows,
            owned_quantities,
            owned_inputs
        )

        # 실제 부족 재료 확인
        has_missing = any(
            ingredient.status == "missing"
            for ingredient in ingredients
        )

        has_adjustable = any(
            ingredient.status == "adjustable"
            for ingredient in ingredients
        )

        # AI 추천 이유 및 배지
        badges = item.badges.copy()
        reason = item.reason

        # 재료 100% 보유 여부 검증
        if has_missing or has_adjustable:

            badges = [
                badge for badge in badges
                if badge != "재료 100% 보유"
            ]

            if has_missing:
                reason = (
                    "사용자 요청과 냉장고 식재료를 "
                    "기반으로 추천한 레시피입니다. "
                    "부족한 재료를 확인해 주세요."
                )
            else:
                reason = (
                    "사용자 요청과 냉장고 식재료를 "
                    "기반으로 추천한 레시피입니다. "
                    "양 조절 재료를 확인해 주세요."
                )

        # 프론트엔드용 응답 생성
        recommendations.append(
            RecommendedRecipeResponse(
                recipe_id=recipe.recipe_id,
                canonical_dish=recipe.canonical_dish,
                thumbnail_url=recipe.thumbnail_url,
                servings_num=recipe.servings_num,
                cooking_time_min=recipe.cooking_time_min,
                difficulty=recipe.difficulty,
                reason=reason,
                badges=badges,
                ingredients=ingredients
            )
        )

    return RecommendationResponse(
        recommendations=recommendations
    )
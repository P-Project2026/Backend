from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import OperationalError
import sqlite3

from app.database import get_db, SessionLocal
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
from app.service.recipe.schemas import (
    RecipeCompleteRequest,
    RecipeCompleteResponse
)
from app.service.recipe.service import complete_recipe
from app.service.recipe.service import get_owned_input_quantities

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

# 레시피 조회 API
@router.get("/{recipe_id}", response_model=RecipeDetailResponse, status_code=200)
def get_recipe_detail(
    recipe_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 레시피 기본 정보 조회
    recipe = get_recipe(db, recipe_id)

    if recipe is None:
        raise HTTPException(
            status_code=404,
            detail="존재하지 않는 레시피입니다."
        )

    # 해당 레시피에 필요한 식재료 조회
    rows = get_recipe_ingredients(db, recipe_id)

    # 사용자의 식재료 보유량 조회 (표준 단위)
    owned_quantities = get_owned_quantities(db, current_user.id)

    # 사용자가 등록한 원본 수량 및 단위 조회
    owned_inputs = get_owned_input_quantities(db, current_user.id)

    # 필요량과 보유량을 비교하고 화면 표시용 수량 및 단위 결정
    ingredients = compare_ingredients(
        rows,
        owned_quantities,
        owned_inputs
    )

    # 레시피 상세 정보 반환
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

# 식재료 차감 API
@router.post(
    "/{recipe_id}/complete",
    response_model=RecipeCompleteResponse,
    status_code=200
)
def complete_recipe_endpoint(
    recipe_id: int,
    data: RecipeCompleteRequest,
    current_user: User = Depends(get_current_user)
):

    # 인증된 사용자의 ID 저장
    user_id = current_user.id

    # 차감 작업 전용 DB 세션 생성
    with SessionLocal() as db:

        try:
            # 식재료 조회 전에 SQLite 쓰기 권한 확보
            db.connection().exec_driver_sql("BEGIN IMMEDIATE")

            # 식재료 검증 및 차감 처리
            return complete_recipe(
                db=db,
                user_id=user_id,
                recipe_id=recipe_id,
                data=data
            )

        except OperationalError as e:

            # DB 오류 발생 시 변경 사항 취소
            db.rollback()

            # SQLite 오류 코드 확인
            error_code = getattr(
                e.orig, "sqlite_errorcode", None
            )

            # SQLite 잠금 또는 사용 중 오류 처리
            if error_code is not None and (
                error_code & 0xFF
            ) in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):

                raise HTTPException(
                    status_code=503,
                    detail="다른 작업이 진행 중입니다. 잠시 후 다시 시도해 주세요."
                ) from e

            # 잠금 이외의 DB 오류는 그대로 전달
            raise
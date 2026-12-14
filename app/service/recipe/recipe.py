# Python 표준 라이브러리
import sqlite3

# 외부 라이브러리
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy.exc import OperationalError

# DB 세션 및 사용자 인증
from app.database import get_db, SessionLocal
from app.service.models.users import User
from app.service.ingredient.ingredient import get_current_user

# 레시피 요청 및 응답 스키마
from app.service.recipe.schemas import (
    RecipeDetailResponse,
    RandomRecipeResponse,
    RecipeCompleteRequest,
    RecipeCompleteResponse,
    RecipeImportLinkRequest,
    RecipeImportResponse,
    SubmittedRecipeRequest,
    SubmittedRecipeResponse
)

# 레시피 조회, 추천 및 식재료 차감 기능
from app.service.recipe.service import (
    get_recipe,
    get_recipe_ingredients,
    get_owned_quantities,
    get_owned_input_quantities,
    compare_ingredients,
    get_random_recipe,
    complete_recipe
)

# AI 서버 레시피 분석 요청
from app.service.ai.client import (
    request_recipe_from_url,
    request_recipe_from_image
)

# 레시피 분석 결과 변환 및 사용자 등록 레시피 저장
from app.service.recipe.recipe_import import (
    convert_imported_recipe,
    save_submitted_recipe
)

router = APIRouter(prefix="/recipes", tags=["recipes"])

# 사용자가 직접 등록한 레시피를 저장하는 API
@router.post(
    "",
    response_model=SubmittedRecipeResponse,
    status_code=201
)
def submit_recipe(
    data: SubmittedRecipeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # 로그인한 사용자의 레시피를 DB에 저장
    return save_submitted_recipe(
        db=db,
        user_id=current_user.id,
        data=data
    )

# URL에서 레시피 정보를 추출하는 API
@router.post(
    "/import/link",
    response_model=RecipeImportResponse,
    status_code=200
)
def import_recipe_from_link(
    data: RecipeImportLinkRequest,
    current_user: User = Depends(get_current_user)
):

    # 입력된 URL의 앞뒤 공백 제거
    url = data.url.strip()

    # HTTP 또는 HTTPS 주소인지 기본 확인
    if not url.startswith(("http://", "https://")):
        raise HTTPException(
            status_code=422,
            detail="올바른 레시피 URL을 입력해 주세요."
        )

    # AI 서버에 URL 분석 요청
    ai_response = request_recipe_from_url(url)

    # AI 응답을 프론트엔드 형식으로 변환하여 반환
    return convert_imported_recipe(ai_response)
# 이미지에서 레시피 정보를 추출하는 API
@router.post(
    "/import/photo",
    response_model=RecipeImportResponse,
    status_code=200
)
def import_recipe_from_photo(
    image: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):

    # 프론트엔드와 동일하게 최대 10MB로 제한
    max_size = 10 * 1024 * 1024

    try:
        # 이미지 파일인지 기본 확인
        if not image.content_type or not image.content_type.startswith("image/"):
            raise HTTPException(
                status_code=422,
                detail="이미지 파일만 업로드할 수 있습니다."
            )

        # 최대 허용 용량보다 1바이트 더 읽어서 초과 여부 확인
        content = image.file.read(max_size + 1)

        if len(content) > max_size:
            raise HTTPException(
                status_code=413,
                detail="10MB 이하의 이미지만 업로드할 수 있습니다."
            )

        # 빈 파일 업로드 방지
        if not content:
            raise HTTPException(
                status_code=422,
                detail="이미지 파일이 비어 있습니다."
            )

        # AI 서버에 이미지 분석 요청
        ai_response = request_recipe_from_image(
            filename=image.filename or "recipe.jpg",
            content=content,
            content_type=image.content_type
        )

        # AI 응답을 프론트엔드 형식으로 변환하여 반환
        return convert_imported_recipe(ai_response)

    finally:
        # 요청 처리 후 업로드 파일 닫기
        image.file.close()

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
import re

from fastapi import HTTPException
from pydantic import ValidationError

from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.service.recipe.schemas import (
    RecipeImportResponse,
    ImportedIngredientResponse,
    ImportedStepResponse,
    SubmittedRecipeRequest,
    SubmittedRecipeResponse
)
from app.service.models.submitted_recipes import SubmittedRecipe

# 인분 문자열에서 인분 수를 추출하는 함수
def parse_servings(servings: str | None) -> int | None:

    if not servings:
        return None

    # "2인분", "2"처럼 명확한 숫자만 추출
    match = re.fullmatch(
        r"(\d+)\s*(?:인분)?",
        str(servings).strip()
    )

    if match:
        return int(match.group(1))

    # 인분 정보를 알 수 없거나 범위로 표시된 경우
    return None


# AI 서버의 분석 결과를 프론트엔드 형식으로 변환
def convert_imported_recipe(
    data: dict
) -> RecipeImportResponse:

    # AI 서버의 레시피 분석 성공 여부 확인
    if data.get("status") != "PARSED":
        raise HTTPException(
            status_code=422,
            detail="레시피 정보를 추출하지 못했습니다."
        )

    # 응답 내부의 실제 레시피 정보 추출
    recipe = data.get("recipe")

    if not isinstance(recipe, dict):
        raise HTTPException(
            status_code=502,
            detail="AI 서버의 레시피 응답이 올바르지 않습니다."
        )

    try:
        ingredients = []

        # AI 식재료 정보를 화면 표시용 형식으로 변환
        for item in recipe.get("ingredients") or []:

            name = (
                item.get("normalized_name")
                or item.get("raw_name")
                or ""
            )

            # 원본 수량 표현을 우선 사용
            amount = item.get("amount_text") or ""

            # 원본 수량이 없으면 수량과 단위를 조합
            if not amount:
                quantity = item.get("quantity")
                unit = item.get("unit") or ""

                if quantity is not None:
                    amount = f"{quantity}{unit}"

            ingredients.append(
                ImportedIngredientResponse(
                    name=name,
                    amount=amount
                )
            )

        # 조리 순서 문자열을 객체 형태로 변환
        steps = [
            ImportedStepResponse(desc=step)
            for step in recipe.get("steps") or []
        ]

        # 프론트엔드에서 사용하는 최종 응답 생성
        return RecipeImportResponse(
            canonical_dish=(
                recipe.get("canonical_dish")
                or recipe.get("title")
                or ""
            ),
            cooking_time_min=recipe.get("cooking_time_min"),
            servings_num=parse_servings(
                recipe.get("servings")
            ),
            difficulty=recipe.get("difficulty") or "",
            ingredients=ingredients,
            steps=steps
        )

    except (ValidationError, TypeError, AttributeError, ValueError) as e:
        raise HTTPException(
            status_code=502,
            detail="AI 서버의 레시피 응답 형식이 올바르지 않습니다."
        ) from e

    # 사용자가 등록한 레시피를 DB에 저장하는 함수
def save_submitted_recipe(
    db: Session,
    user_id: int,
    data: SubmittedRecipeRequest
) -> SubmittedRecipeResponse:

    # 요리 이름의 앞뒤 공백 제거
    canonical_dish = data.canonical_dish.strip()

    if not canonical_dish:
        raise HTTPException(
            status_code=422,
            detail="요리 이름을 입력해 주세요."
        )

    # 이름이 비어 있는 식재료 제외
    ingredients = [
        {
            "name": item.name.strip(),
            "amount": item.amount.strip()
        }
        for item in data.ingredients
        if item.name.strip()
    ]

    if not ingredients:
        raise HTTPException(
            status_code=422,
            detail="식재료를 1개 이상 입력해 주세요."
        )

    # 내용이 비어 있는 조리 단계 제외
    valid_steps = [
        item.desc.strip()
        for item in data.steps
        if item.desc.strip()
    ]

    if not valid_steps:
        raise HTTPException(
            status_code=422,
            detail="조리 순서를 1개 이상 입력해 주세요."
        )

    # 조리 단계 번호를 1번부터 순서대로 부여
    steps = [
        {
            "step": index,
            "desc": desc
        }
        for index, desc in enumerate(valid_steps, start=1)
    ]

    # 사용자 등록 레시피 객체 생성
    submitted_recipe = SubmittedRecipe(
        user_id=user_id,
        canonical_dish=canonical_dish,
        cooking_time_min=data.cooking_time_min,
        servings_num=data.servings_num,
        difficulty=data.difficulty,
        ingredients=ingredients,
        steps=steps,
        status="pending"
    )

    try:
        # DB 세션에 새로운 레시피 추가
        db.add(submitted_recipe)

        # INSERT 실행 및 자동 생성된 ID 확보
        db.flush()

        # 프론트엔드에 반환할 응답 생성
        response = SubmittedRecipeResponse(
            recipe_id=submitted_recipe.id
        )

        # DB에 변경 사항 확정
        db.commit()

        return response

    except SQLAlchemyError as e:

        # DB 오류 발생 시 저장 작업 취소
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="레시피 저장 중 오류가 발생했습니다."
        ) from e
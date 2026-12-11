import hashlib
import json

from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.service.models.cooking_history import CookingHistory
from app.service.recipe.schemas import (
    RecipeCompleteRequest,
    RecipeCompleteResponse
)


# 요리 완료 요청 내용을 SHA-256 해시값으로 변환하는 함수
def generate_request_hash(
    recipe_id: int,
    data: RecipeCompleteRequest
) -> str:

    # 1. 식재료 목록을 ID 기준으로 정렬하고 요청 내용 정리
    ingredients = [
        {
            "ingredient_id": item.ingredient_id,
            "used_quantity": format(
                item.used_quantity.normalize(), "f"
            ),
            "unit": (
                item.unit.strip()
                if item.unit is not None
                else None
            )
        }
        for item in sorted(
            data.ingredients,
            key=lambda item: item.ingredient_id
        )
    ]

    # 2. 레시피 ID와 실제 사용 식재료 정보 구성
    payload = {
        "recipe_id": recipe_id,
        "ingredients": ingredients
    }

    # 3. 동일한 요청 내용이 동일한 문자열이 되도록 JSON 변환
    payload_json = json.dumps(
        payload,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":")
    )

    # 4. JSON 문자열을 SHA-256 해시값으로 변환
    return hashlib.sha256(
        payload_json.encode("utf-8")
    ).hexdigest()


# 동일한 요청이 이미 성공적으로 처리되었는지 확인하는 함수
def get_existing_response(
    db: Session,
    user_id: int,
    request_id: str,
    request_hash: str
) -> RecipeCompleteResponse | None:

    # 1. 동일 사용자의 요청 ID로 기존 요리 완료 기록 조회
    history = (
        db.query(CookingHistory)
        .filter(
            CookingHistory.user_id == user_id,
            CookingHistory.request_id == request_id
        )
        .first()
    )

    # 2. 기존 기록이 없으면 새로운 요청으로 판단
    if history is None:
        return None

    # 3. 동일한 요청 ID에 다른 요청 내용이 전달되면 오류 반환
    if history.request_hash != request_hash:
        raise HTTPException(
            status_code=409,
            detail="이미 사용된 요청 ID입니다. 요청 내용이 일치하지 않습니다."
        )

    # 4. 기존 성공 응답 데이터가 없는 경우 오류 반환
    if history.response_data is None:
        raise HTTPException(
            status_code=500,
            detail="기존 요리 완료 기록을 불러올 수 없습니다."
        )

    # 5. 저장된 최초 성공 응답을 기존 응답 모델로 변환
    return RecipeCompleteResponse.model_validate(
        history.response_data
    )
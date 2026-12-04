from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.service.models.users import User
from app.service.ingredient.ingredient import get_current_user

from app.service.ai.schemas import (
    RecommendationRequest,
    RecommendationResponse,
    AIRequest
)

from app.service.ai.service import (
    get_user_fridge,
    build_recommendation_response
)

from app.service.ai.client import request_ai_recommendations


router = APIRouter(
    prefix="/ai",
    tags=["ai"]
)


@router.post(
    "/recommendations",
    response_model=RecommendationResponse,
    status_code=200
)
def recommend_recipes(
    data: RecommendationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # 1. 로그인한 사용자의 냉장고 데이터 조회
    user_fridge = get_user_fridge(db, current_user.id)

    # 2. AI 서버에 전달할 요청 데이터 생성
    ai_request = AIRequest(
        user_query=data.user_query.strip(),
        user_fridge=user_fridge
    )

    # 3. AI 서버에 추천 요청
    ai_response = request_ai_recommendations(ai_request)

    # 4. 추천 결과 가공 및 반환
    return build_recommendation_response(
        db,
        current_user.id,
        ai_response
    )
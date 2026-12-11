from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.service.models.users import User
from app.service.ingredient.ingredient import get_current_user

from app.service.statistics.schemas import MonthlySavingsResponse
from app.service.statistics.service import get_monthly_savings


# 통계 관련 API 라우터 생성
router = APIRouter(
    prefix="/statistics",
    tags=["statistics"]
)


# 로그인한 사용자의 이번 달 누적 절약액 조회 API
@router.get(
    "/savings/monthly",
    response_model=MonthlySavingsResponse,
    status_code=200
)
def get_monthly_savings_endpoint(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # 인증된 사용자의 월별 절약액 조회
    return get_monthly_savings(
        db=db,
        user_id=current_user.id
    )
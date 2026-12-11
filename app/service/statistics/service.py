from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.service.models.cooking_history import CookingHistory
from app.service.statistics.schemas import MonthlySavingsResponse


# 한국 시간 기준 이번 달의 시작 및 종료 시각을 구하는 함수
def get_month_range():

    # 현재 한국 시간 조회
    now = datetime.now(ZoneInfo("Asia/Seoul"))

    # 이번 달 1일 00시 00분 00초
    month_start = now.replace(
        day=1,
        hour=0,
        minute=0,
        second=0,
        microsecond=0
    )

    # 다음 달 1일 00시 00분 00초 계산
    # 12월인 경우 다음 해 1월로 변경
    if now.month == 12:
        month_end = month_start.replace(
            year=now.year + 1,
            month=1
        )
    else:
        month_end = month_start.replace(
            month=now.month + 1
        )

    # SQLite에 저장된 UTC 시각과 비교하기 위해
    # 한국 시간 기준 조회 범위를 UTC로 변환
    start_utc = month_start.astimezone(
        timezone.utc
    ).replace(tzinfo=None)

    end_utc = month_end.astimezone(
        timezone.utc
    ).replace(tzinfo=None)

    return now.year, now.month, start_utc, end_utc


# 로그인한 사용자의 이번 달 누적 절약액을 조회하는 함수
def get_monthly_savings(
    db: Session,
    user_id: int
) -> MonthlySavingsResponse:

    # 1. 이번 달 조회 기간 계산
    year, month, start_utc, end_utc = get_month_range()

    # 2. 사용자별 요리 기록의 절약액 합계 및 횟수 조회
    total_saved, cooking_count = (
        db.query(
            func.coalesce(
                func.sum(CookingHistory.saved_krw),
                0
            ),
            func.count(CookingHistory.id)
        )
        .filter(
            CookingHistory.user_id == user_id,
            CookingHistory.completed_at >= start_utc,
            CookingHistory.completed_at < end_utc
        )
        .one()
    )

    # 3. 월별 누적 절약액 응답 반환
    return MonthlySavingsResponse(
        year=year,
        month=month,
        total_saved_krw=int(total_saved),
        cooking_count=cooking_count
    )
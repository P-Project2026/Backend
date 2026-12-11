from sqlalchemy import (
    Column, Integer, ForeignKey, Numeric,
    DateTime, Index, func,
    String, JSON, UniqueConstraint
)
from app.database import Base

# 사용자별 요리 완료 및 예상 절약액 기록 모델
class CookingHistory(Base):
    __tablename__ = "cooking_history"

    # 요리 완료 기록 고유 ID
    id = Column(Integer, primary_key=True)

    # 요리를 완료한 사용자 ID
    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    # 사용자가 조리한 레시피 ID
    recipe_id = Column(
        Integer,
        ForeignKey("recipes.recipe_id"),
        nullable=False
    )

    # 실제 차감 원가 / 조미료 제외 레시피 원가
    usage_ratio = Column(Numeric(16, 6), nullable=True)

    # 사용 비율을 반영한 예상 시중 가격
    market_price_krw = Column(Integer, nullable=True)

    # 사용 비율을 반영한 예상 직접 조리 비용
    home_cost_krw = Column(Integer, nullable=True)

    # 요리 완료 당시 계산된 예상 절약액
    saved_krw = Column(Integer, nullable=True)

    # 요리 완료 일시 (UTC 기준으로 저장)
    completed_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    # 요리 완료 작업을 구별하기 위한 고유 요청 ID
    request_id = Column(String(36), nullable=True)

    # 동일한 요청 내용인지 검증하기 위한 SHA-256 해시값
    request_hash = Column(String(64), nullable=True)

    # 중복 요청 시 반환할 최초 성공 응답 데이터
    response_data = Column(JSON, nullable=True)

    # 사용자별 기간 조회 성능을 위한 복합 인덱스
    __table_args__ = (
        # 사용자별 기간 조회 성능을 위한 복합 인덱스
        Index(
            "ix_cooking_history_user_completed",
            "user_id",
            "completed_at"
        ),

        # 동일 사용자의 요청 ID가 중복 저장되는 것을 방지
        UniqueConstraint(
            "user_id",
            "request_id",
            name="uq_cooking_history_user_request"
        ),
    )
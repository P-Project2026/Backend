from sqlalchemy import (
    Column,
    Integer,
    String,
    ForeignKey,
    JSON,
    DateTime,
    func
)

from app.database import Base


# 사용자가 직접 등록한 레시피를 저장하는 모델
class SubmittedRecipe(Base):

    __tablename__ = "submitted_recipes"

    # 등록 레시피 고유 ID
    id = Column(Integer, primary_key=True)

    # 레시피를 등록한 사용자 ID
    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    # 레시피 기본 정보
    canonical_dish = Column(String(100), nullable=False)
    cooking_time_min = Column(Integer, nullable=True)
    servings_num = Column(Integer, nullable=True)
    difficulty = Column(String(20), nullable=True)

    # 식재료 이름 및 수량
    ingredients = Column(JSON, nullable=False)

    # 조리 순서
    steps = Column(JSON, nullable=False)

    # 관리자 검토 상태 (기본값: 검토 대기)
    status = Column(
        String(20),
        nullable=False,
        server_default="pending"
    )

    # 레시피 등록 일시
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
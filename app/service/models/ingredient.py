from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, Numeric, String, func
from app.database import Base


class UserIngredient(Base):
    __tablename__ = "user_ingredients"

    id = Column(Integer, primary_key=True)
    user_id = Column(
        # 식재료 보유자 id
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )
    ingredient_id = Column(
        # 식재료 id
        Integer,
        ForeignKey("ingredients.ingredient_id"),
        nullable=False,
        index=True,
    )
    quantity = Column(Numeric(10, 2), nullable=False) # 개수
    expires_on = Column(Date, nullable=False) # 유통기한
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
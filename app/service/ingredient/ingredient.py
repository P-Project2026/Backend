"""
식재료 관리 통합 API

- 식재료 추가
- 식재료 삭제
- 식재료 출력(all)
- 식재료 출력(단일)

"""

from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.service.auth.token import get_token_user
from app.service.models.ingredient import UserIngredient
from app.service.models.ingredients import Ingredient
from app.service.models.users import User

router = APIRouter(prefix="/ingredient", tags=["ingredient"])
bearer = HTTPBearer(auto_error=False)

# 프론트에서 보내는 데이터
class AddRequest(BaseModel):
    ingredient_id: int = Field(gt=0)
    quantity: Decimal = Field(
        gt=0,
        max_digits=10,
        decimal_places=2,
    )
    expires_on: date

# 프론트에 리턴할 데이터(확인 필요)
class IngredientResponse(BaseModel):
    id: int
    

# 토큰
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db),) -> User:
    
    user = None
    
    if credentials is not None:
        user = get_token_user(db, credentials.credentials)
        
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="로그인이 필요하거나 토큰이 만료되었습니다.",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    return user

# 식재료 추가
@router.post("", response_model=IngredientResponse, status_code=201)
def add_ingredient(
    data: AddRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 공통 식재료에 실제 존재하는 ID인지 확인
    ingredient = (
        db.query(Ingredient)
        .filter(Ingredient.ingredient_id == data.ingredient_id)
        .first()
    )

    if ingredient is None:
        raise HTTPException(
            status_code=404,
            detail="존재하지 않는 식재료입니다.",
        )

    # 사용자 ID는 프론트 입력이 아닌 로그인 정보에서 가져옴
    item = UserIngredient(
        user_id=current_user.id,
        ingredient_id=ingredient.ingredient_id,
        quantity=data.quantity,
        expires_on=data.expires_on,
    )

    db.add(item)

    try:
        db.commit()
        db.refresh(item)
    except Exception:
        db.rollback()
        raise

    # 이름과 단위는 공통 식재료 테이블에서 가져옴
    return IngredientResponse(
        id=item.id,
        ingredient_id=item.ingredient_id,
        name=ingredient.name,
        quantity=item.quantity,
        unit=ingredient.unit,
        expires_on=item.expires_on,
    )
    

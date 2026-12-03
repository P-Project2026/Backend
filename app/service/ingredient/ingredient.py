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

from app.service.ingredient.conversion import convert_quantity

router = APIRouter(prefix="/ingredient", tags=["ingredient"])
bearer = HTTPBearer(auto_error=False)

# 식재료 추가 시 받는 데이터
class AddRequest(BaseModel):
    name: str = Field(
        min_length=1,
        max_length=100,
    )    
    quantity: Decimal = Field(
        gt=0,
        max_digits=10,
        decimal_places=2,
    )
    unit: str = Field(
        min_length=1,
        max_length=5,
    )
    expires_on: date

# 단일 조회 리턴 데이터
class IngredientDetailResponse(BaseModel):
    id: int
    type: str = Field(
        min_length=1,
        max_length=100,
    )
    name: str = Field(
        min_length=1,
        max_length=100,
    )
    quantity: Decimal = Field(
        gt=0,
        max_digits=10,
        decimal_places=2
    )
    unit: str = Field(
        min_length=1,
        max_length=100,
    )
    expires_on: date    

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
@router.post("", response_model=IngredientDetailResponse, status_code=201)
def add_ingredient(
    data: AddRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 공통 식재료에 실제 존재하는 식재료인지 확인
    ingredient = (
        db.query(Ingredient)
        .filter(Ingredient.name == data.name)
        .first()
    )

    if ingredient is None:
        raise HTTPException(
            status_code=404,
            detail="존재하지 않는 식재료입니다.",
        )
        
    try:
        converted_quantity = convert_quantity(
            quantity=data.quantity,
            unit=data.unit,
            base_unit=ingredient.unit,
            conversion_rule=ingredient.conversion_rule,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        )

    # 사용자 ID는 프론트 입력이 아닌 로그인 정보에서 가져옴
    item = UserIngredient(
        user_id=current_user.id,
        ingredient_id=ingredient.ingredient_id,
        quantity=converted_quantity,
        input_quantity=data.quantity,
        input_unit=data.unit.strip(),
        expires_on=data.expires_on,
    )

    db.add(item)

    try:
        db.commit()
        db.refresh(item)
    except Exception:
        db.rollback()
        raise

    # 이름은 공통 식재료에서 가져오고 수량·단위는 원래 입력값을 반환합니다.
    return IngredientDetailResponse(
        id=item.id,
        type="조미료" if ingredient.is_seasoning else "식재료",
        name=ingredient.name,
        quantity=item.input_quantity,
        unit=item.input_unit,
        expires_on=item.expires_on,
    )

# 식재료 삭제
@router.delete("/delete", status_code=204)
def delete_ingredient(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)):
    
    user_ingredient = (
        db.query(UserIngredient)
        .filter(UserIngredient.id == item_id)
        .filter(UserIngredient.user_id == current_user.id)
        .first()
    )
    
    if user_ingredient is None:
        raise HTTPException(
            status_code = 404,
            detail = "존재하지 않는 식재료입니다.",
        )
        
    db.delete(user_ingredient)
    
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

# 식재료 단일 조회
@router.get("/{item_id}", response_model=IngredientDetailResponse, status_code=200)
def get_ingredient(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)):
    
    result = (
        db.query(UserIngredient, Ingredient)
        .join(
            Ingredient,
            UserIngredient.ingredient_id == Ingredient.ingredient_id,
        )
        .filter(
            UserIngredient.id == item_id,
            UserIngredient.user_id == current_user.id,
        )
        .first()
    )
        
    if result is None:
        raise HTTPException(
            status_code = 404,
            detail = "존재하지 않는 식재료입니다.",
        )
    
    user_ingredient, ingredient = result
    
    return IngredientDetailResponse(
        id=item_id,
        type="조미료" if ingredient.is_seasoning else "식재료",
        name=ingredient.name,
        quantity=user_ingredient.input_quantity,
        unit=user_ingredient.input_unit,
        expires_on=user_ingredient.expires_on,
    )
    
# 전체조회
@router.get("", response_model=list[IngredientDetailResponse], status_code=200)
def get_ingredients(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    
    result = (
            db.query(UserIngredient, Ingredient)
            .join(
                Ingredient,
                UserIngredient.ingredient_id == Ingredient.ingredient_id,
            )
            .filter(
                UserIngredient.user_id == current_user.id,
            )
            .all()
        )
    
    return [
        IngredientDetailResponse(
            id=user_ingredient.id,
            type="조미료" if ingredient.is_seasoning else "식재료",
            name=ingredient.name,
            quantity=user_ingredient.input_quantity,
            unit=user_ingredient.input_unit,
            expires_on=user_ingredient.expires_on,
            )
        for user_ingredient, ingredient in result
    ]

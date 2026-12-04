"""
계정 관련 통합 API

- 회원가입 
- 로그인

"""


from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.database import get_db
from app.service.models.users import User
from app.service.auth.token import create_token

router = APIRouter(prefix="/auth", tags=["auth"])

password_hasher = PasswordHasher()

# 회원가입 api 요청 시 받을 데이터 길이 제한 정의
class RegisterRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    username: str = Field(min_length=1, maxlength=50)
    password: str = Field(min_length=8, max_length=128)

# 로그인 api 요청 시 받을 데이터 길이 제한 정의
class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    
# 회원가입 성공 시 반환할 데이터 정의(비밀번호 포함x)
class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    username: str

# 로그인 성공 시 반환할 데이터 정의(로그인 토큰 포함됨)
class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    expires_at: datetime
    user: UserResponse
    
#평문 비밀번호 해싱 함수
def hash_password(password: str) -> str:
    return password_hasher.hash(password)

#평문 / 해싱문자열 일치 확인
def verify_password(password: str, stored_hash: str) -> bool:
    try:
        return password_hasher.verify(stored_hash, password)
    except VerifyMismatchError:
        return False

# 회원가입, get_db가 제공한 세션을 db매개변수로 받음
@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED,)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    #공백제거, 소문자 통일
    email = data.email.strip().lower()
    
    #이미 가입된 유저 확인(email 중복)
    existing_user = db.query(User).filter(User.email == email).first()
    
    if existing_user:
        raise HTTPException(status_code=409, detail="이미 사용 중인 이메일입니다.",)
    
    # Argon2id 기반 해시를 생성해 저장합니다.
    user = User(
        email=email,
        username=data.username,
        password_hash=hash_password(data.password),
    )
    
    db.add(user)
    
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="회원가입 정보가 기존 데이터와 중복됩니다.",)
    
    # 저장한 user 객체 다시 불러오기
    db.refresh(user)
    
    # user 객체 반환
    return user

# 로그인 api
@router.post("/login", response_model=LoginResponse)
def login(data: LoginRequest, db: Session = Depends(get_db),):
    email = data.email.strip().lower()
    
    user = db.query(User).filter(User.email == email).first()
    
    if user is None or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="이메일 또는 비밀번호가 올바르지 않습니다.",)

    # 로그인 성공 시
    token, expires_at = create_token(db, user.id)
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_at": expires_at,
        "user": user,
    }

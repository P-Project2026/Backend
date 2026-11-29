"""
로그인 유지 토큰 발급

"""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.service.models.tokens import AuthToken
from app.service.models.users import User

def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)

def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

# 토큰 생성(로그인할때)
def create_token(db: Session, user_id: int) -> tuple[str, datetime]:
    token = secrets.token_urlsafe(32)
    expires_at = utc_now() + timedelta(minutes=30)
    
    db.add(AuthToken(
        token_hash = hash_token(token),
        user_id = user_id,
        expires_at = expires_at,        
    ))
    
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    
    return token, expires_at

# 토큰 검증
def get_token_user(db: Session, token: str):
    saved_token = (
        db.query(AuthToken)
        .filter(AuthToken.token_hash == hash_token(token))
        .first()
    )
    
    if saved_token is None:
        return None
    
    if saved_token.expires_at is None or saved_token.expires_at <= utc_now():
        return None
    
    return (
        db.query(User)
        .filter(User.id == saved_token.user_id)
        .first()
    )

# 토큰 삭제
def delete_token(db: Session, token: str) -> None:
    saved_token = (
        db.query(AuthToken)
        .filter(AuthToken.token_hash == hash_token(token))
        .first()
    )

    if saved_token is None:
        return

    db.delete(saved_token)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
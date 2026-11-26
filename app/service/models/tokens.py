from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from app.database import Base

# 토큰의 해시, 사용자, 만료시간 저장
class AuthToken(Base):
    __tablename__ = "auth_tokens"
    
    id = Column(Integer, primary_key=True)
    
    # sha256 토큰 해시
    token_hash = Column(
        String(64),
        unique=True,
        nullable=False,
    )
    
    # 토큰 사용자
    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )
    
    # 토큰 유효시간
    expires_at = Column(
        DateTime,
        nullable=True,
    )
    
    
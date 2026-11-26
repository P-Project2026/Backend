from fastapi import APIRouter

from app.service import auth

router = APIRouter()

router.include_router(auth.router)
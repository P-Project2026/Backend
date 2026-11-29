from fastapi import APIRouter

from app.service.auth import auth

router = APIRouter()

router.include_router(auth.router)
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.service.router import router as service_router
#from app.ai.router import router as ai_router

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "https://p-project2026.github.io",],
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)

# backend service router
app.include_router(service_router, prefix="/service")

# ai service router
#app.include_router(ai_router, prefix="/ai")

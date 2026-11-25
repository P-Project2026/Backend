from fastapi import FastAPI
from app.service.router import router as service_router
#from app.ai.router import router as ai_router

app = FastAPI()

# backend service router
app.include_router(service_router, prefix="/service")

# ai service router
#app.include_router(ai_router, prefix="/ai")

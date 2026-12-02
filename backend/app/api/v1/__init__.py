from fastapi import APIRouter

from app.api.v1.intent import router as intent_router
from app.api.v1.products import router as products_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(products_router)
api_router.include_router(intent_router)

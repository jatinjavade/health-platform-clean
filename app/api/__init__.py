from fastapi import APIRouter
from app.api.batches import router as batches_router
from app.api.dashboard import router as dashboard_router

api_router = APIRouter()
api_router.include_router(batches_router)
api_router.include_router(dashboard_router)

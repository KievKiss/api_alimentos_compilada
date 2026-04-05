from fastapi import APIRouter

from backend.app.api.admin_foods import router as admin_foods_router
from backend.app.api.admin_imports import router as admin_imports_router
from backend.app.api.auth import router as auth_router
from backend.app.api.public_foods import router as public_foods_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(public_foods_router)
api_router.include_router(admin_foods_router)
api_router.include_router(admin_imports_router)

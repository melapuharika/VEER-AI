"""Top-level API v1 router aggregator."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.ai.router import router as ai_router
from app.api.v1.auth.router import router as auth_router
from app.api.v1.documents.router import router as documents_router
from app.api.v1.system.router import router as system_router
from app.api.v1.users.router import router as users_router

api_v1_router = APIRouter()
api_v1_router.include_router(system_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(users_router)
api_v1_router.include_router(documents_router)
api_v1_router.include_router(ai_router)

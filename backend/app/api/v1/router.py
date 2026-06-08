from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.users import router as users_router
from app.api.v1.devices import router as devices_router
from app.api.v1.tracks import router as tracks_router

router = APIRouter(prefix="/api/v1")

router.include_router(auth_router, tags=["Auth"])
router.include_router(users_router, tags=["Users"])
router.include_router(devices_router, tags=["Devices"])
router.include_router(tracks_router, tags=["Tracks"])

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.core.database import get_db
from app.services.auth_service import authenticate_user
from app.schemas.auth import LoginRequest, TokenResponse
from app.schemas.user import UserOut, UserProfileUpdate
from app.models.user import User
from app.core.security import hash_password

router = APIRouter(prefix="/auth")


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    return await authenticate_user(db, data.username, data.password)


@router.post("/logout")
async def logout(current_user: User = Depends(get_current_user)):
    # JWT is stateless; real invalidation would use a blacklist in Redis
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("/me", response_model=UserOut)
async def update_me(
    data: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if data.phone is not None:
        current_user.phone = data.phone
    if data.old_password and data.new_password:
        from app.core.security import verify_password
        if not verify_password(data.old_password, current_user.password_hash):
            from fastapi import HTTPException, status
            raise HTTPException(status_code=400, detail="Old password is incorrect")
        current_user.password_hash = hash_password(data.new_password)

    await db.flush()
    await db.refresh(current_user)
    return current_user

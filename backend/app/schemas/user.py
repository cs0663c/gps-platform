from datetime import datetime

from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    username: str = Field(min_length=2, max_length=64)
    password: str = Field(min_length=4, max_length=128)
    role: str = Field(default="user", pattern="^(admin|user)$")
    phone: str | None = Field(default=None, max_length=20)


class UserUpdate(BaseModel):
    username: str | None = Field(default=None, min_length=2, max_length=64)
    password: str | None = Field(default=None, min_length=4, max_length=128)
    phone: str | None = Field(default=None, max_length=20)
    is_active: bool | None = None


class UserOut(BaseModel):
    id: str
    username: str
    role: str
    phone: str | None = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class UserProfileUpdate(BaseModel):
    phone: str | None = Field(default=None, max_length=20)
    old_password: str | None = None
    new_password: str | None = Field(default=None, min_length=4, max_length=128)

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field


class UserProfileResponse(BaseModel):
    profile_id: int
    target_role: Optional[str] = None
    skills: List[str] = Field(default_factory=list)
    experience_level: Optional[str] = None

    model_config = {"from_attributes": True}


class UserResponse(BaseModel):
    user_id: int
    name: str
    email: EmailStr
    created_at: datetime
    profile: Optional[UserProfileResponse] = None

    model_config = {"from_attributes": True}


class UserProfileUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    target_role: Optional[str] = Field(default=None, max_length=100)
    skills: Optional[List[str]] = None
    experience_level: Optional[str] = Field(default=None, max_length=50)

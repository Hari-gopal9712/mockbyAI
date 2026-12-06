from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.database.session import get_db
from app.models.entities import User, UserProfile
from app.schemas.user import UserProfileUpdate, UserResponse
from app.services.security import get_current_user

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user = (
        db.query(User)
        .options(joinedload(User.profile))
        .filter(User.user_id == current_user.user_id)
        .first()
    )
    return UserResponse.model_validate(user)


@router.put("/me", response_model=UserResponse)
def update_me(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = (
        db.query(User)
        .options(joinedload(User.profile))
        .filter(User.user_id == current_user.user_id)
        .first()
    )

    if payload.name is not None:
        user.name = payload.name.strip()

    if user.profile is None:
        user.profile = UserProfile(user_id=user.user_id, skills=[])
        db.add(user.profile)

    if payload.target_role is not None:
        user.profile.target_role = payload.target_role.strip()
    if payload.skills is not None:
        cleaned = [s.strip() for s in payload.skills if s.strip()]
        user.profile.skills = cleaned
    if payload.experience_level is not None:
        user.profile.experience_level = payload.experience_level.strip()

    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)


from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    TokenResponse,
    UserResponse
)
from app.core.security import (
    verify_password,
    create_access_token
)
from app.core.dependencies import (
    get_current_user,
    require_roles
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(
    credentials: LoginRequest,
    db: Session = Depends(get_db)
):
    user = db.scalar(
        select(User).where(User.email == credentials.email)
    )

    if (
        not user
        or not user.is_active
        or not verify_password(
            credentials.password,
            user.password_hash
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    token = create_access_token(user.user_id)

    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserResponse)
def get_me(
    current_user: User = Depends(get_current_user)
):
    return UserResponse(
        user_id=current_user.user_id,
        email=current_user.email,
        full_name=current_user.full_name,
        roles=[role.role_name for role in current_user.roles]
    )


@router.get("/admin-check")
def admin_check(
    current_user: User = Depends(require_roles("ADMIN"))
):
    return {"message": "Admin access granted"}


@router.get("/staff-check")
def staff_check(
    current_user: User = Depends(require_roles("STAFF", "ADMIN"))
):
    return {"message": "Staff access granted"}

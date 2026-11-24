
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
from app.models.role import Role
from app.models.student import Student
from app.models.staff import Staff
from app.core.security import hash_password
from app.schemas.auth import StudentRegistration, StaffRegistration
from sqlalchemy.exc import IntegrityError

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


@router.post("/register/student", response_model=UserResponse, status_code=201)
def register_student(
    data: StudentRegistration,
    db: Session = Depends(get_db)
):
    if db.scalar(select(User).where(User.email == data.email)):
        raise HTTPException(409, "Email already registered")

    if db.scalar(select(Student).where(Student.usn == data.usn)):
        raise HTTPException(409, "USN already registered")

    role = db.scalar(
        select(Role).where(Role.role_name == "STUDENT")
    )

    if not role:
        raise HTTPException(500, "STUDENT role not configured")

    user = User(
        email=data.email,
        full_name=data.full_name,
        password_hash=hash_password(data.password),
        is_active=True,
    )

    student = Student(
        usn=data.usn,
        admission_year=data.admission_year,
        user=user,
    )

    user.roles.append(role)

    try:
        db.add(user)
        db.add(student)
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Registration details already exist")

    return UserResponse(
        user_id=user.user_id,
        email=user.email,
        full_name=user.full_name,
        roles=[r.role_name for r in user.roles],
    )


@router.post("/register/staff", response_model=UserResponse, status_code=201)
def register_staff(
    data: StaffRegistration,
    db: Session = Depends(get_db)
):
    if db.scalar(select(User).where(User.email == data.email)):
        raise HTTPException(409, "Email already registered")

    if db.scalar(
        select(Staff).where(Staff.employee_no == data.employee_no)
    ):
        raise HTTPException(409, "Employee number already registered")

    role = db.scalar(
        select(Role).where(Role.role_name == "STAFF")
    )

    if not role:
        raise HTTPException(500, "STAFF role not configured")

    user = User(
        email=data.email,
        full_name=data.full_name,
        password_hash=hash_password(data.password),
        is_active=True,
    )

    staff = Staff(
        employee_no=data.employee_no,
        designation=data.designation,
        user=user,
    )

    user.roles.append(role)

    try:
        db.add(user)
        db.add(staff)
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Registration details already exist")

    return UserResponse(
        user_id=user.user_id,
        email=user.email,
        full_name=user.full_name,
        roles=[r.role_name for r in user.roles],
    )


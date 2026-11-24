
from pydantic import BaseModel, EmailStr, ConfigDict, Field


class StudentRegistration(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=8)
    usn: str = Field(min_length=1, max_length=30)
    admission_year: int = Field(ge=2000)


class StaffRegistration(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=8)
    employee_no: str = Field(min_length=1, max_length=30)
    designation: str = Field(min_length=1, max_length=100)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    user_id: int
    email: str
    full_name: str
    roles: list[str]

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

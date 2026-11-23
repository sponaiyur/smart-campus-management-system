
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ComplaintCreate(BaseModel):
    title: str = Field(min_length=5, max_length=150)
    description: str = Field(min_length=10)
    category_id: int
    location_id: int


class ComplaintResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    complaint_id: int
    created_by_student_id: int
    category_id: int
    priority_id: int
    status_id: int
    location_id: int
    title: str
    description: str
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None = None

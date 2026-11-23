
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AssignmentCreate(BaseModel):
    staff_id: int = Field(gt=0)


class AssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    assignment_id: int
    complaint_id: int
    assignee_staff_id: int
    assigned_by_user_id: int
    assigned_at: datetime
    unassigned_at: datetime | None = None

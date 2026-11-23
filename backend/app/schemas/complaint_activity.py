
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ComplaintActivityResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    complaint_id: int
    event_type: str
    actor_user_id: int
    timestamp: datetime
    metadata: dict[str, Any] = Field(default_factory=dict)

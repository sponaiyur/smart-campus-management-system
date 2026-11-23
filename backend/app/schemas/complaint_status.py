
from typing import Literal

from pydantic import BaseModel


class ComplaintStatusUpdate(BaseModel):
    status_name: Literal["IN_PROGRESS", "RESOLVED"]

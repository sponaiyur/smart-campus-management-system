
from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator


class TimetableResolveRequest(BaseModel):
    simulated_datetime: datetime | None = None

    @field_validator("simulated_datetime")
    @classmethod
    def validate_timezone(cls, value):
        if value is not None and (
            value.tzinfo is None or value.utcoffset() is None
        ):
            raise ValueError(
                "simulated_datetime must include a timezone offset."
            )

        return value

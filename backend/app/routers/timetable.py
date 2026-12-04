
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.core.dependencies import require_roles
from app.models import User
from app.schemas.timetable import TimetableResolveRequest
from app.services.timetable import (
    resolve_student_timetable,
    TimetableUnavailableError,
)


router = APIRouter(
    prefix="/timetable",
    tags=["Timetable"],
)


@router.post("/resolve")
def resolve_timetable(
    request: TimetableResolveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("STUDENT")
    ),
):
    try:
        return resolve_student_timetable(
            db=db,
            user_id=current_user.user_id,
            current_datetime=request.simulated_datetime,
        )

    except TimetableUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

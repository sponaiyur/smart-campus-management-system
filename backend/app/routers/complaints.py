
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.core.dependencies import require_roles
from app.models import User
from app.schemas.complaint import ComplaintCreate, ComplaintResponse
from app.services.complaint import (
    create_complaint,
    get_student_complaints,
    get_complaint_by_id,
)
from app.services.complaint_activity import log_complaint_created
from app.schemas.assignment import AssignmentCreate, AssignmentResponse
from app.services.complaint_assignment import (
    assign_complaint,
    get_assignment_history,
)
from app.services.complaint_activity import log_assignment_changed
from app.schemas.complaint_status import ComplaintStatusUpdate
from app.services.complaint_status import update_complaint_status
from app.services.complaint_activity import log_status_changed
from app.schemas.complaint_activity import ComplaintActivityResponse
from app.services.complaint_activity import get_complaint_activity

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/complaints",
    tags=["Complaints"],
)


@router.post(
    "/",
    response_model=ComplaintResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_complaint(
    complaint_data: ComplaintCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("STUDENT")),
):
    try:
        complaint = create_complaint(
            db,
            complaint_data,
            current_user,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    # MySQL has already committed. MongoDB logging failure
    # must not cause the client to retry complaint creation.
    try:
        log_complaint_created(
            complaint_id=complaint.complaint_id,
            actor_user_id=current_user.user_id,
        )
    except Exception:
        logger.exception(
            "Failed to log COMPLAINT_CREATED event for complaint %s",
            complaint.complaint_id,
        )

    return complaint


@router.get(
    "/my",
    response_model=list[ComplaintResponse],
)
def list_my_complaints(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("STUDENT")),
):
    try:
        return get_student_complaints(db, current_user)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )


@router.get(
    "/{complaint_id}",
    response_model=ComplaintResponse,
)
def retrieve_complaint(
    complaint_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("STAFF", "ADMIN")),
):
    complaint = get_complaint_by_id(db, complaint_id)

    if complaint is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complaint not found",
        )

    return complaint


@router.post(
    "/{complaint_id}/assign",
    response_model=AssignmentResponse,
)
def assign_or_reassign_complaint(
    complaint_id: int,
    assignment_data: AssignmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("STAFF", "ADMIN")),
):
    try:
        assignment, event_type, previous_staff_id = assign_complaint(
            db=db,
            complaint_id=complaint_id,
            staff_id=assignment_data.staff_id,
            actor_user_id=current_user.user_id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    if event_type is not None:
        try:
            log_assignment_changed(
                complaint_id=complaint_id,
                actor_user_id=current_user.user_id,
                event_type=event_type,
                new_staff_id=assignment.assignee_staff_id,
                previous_staff_id=previous_staff_id,
            )
        except Exception:
            logger.exception(
                "Failed to log assignment event for complaint %s",
                complaint_id,
            )

    return assignment


@router.get(
    "/{complaint_id}/assignments",
    response_model=list[AssignmentResponse],
)
def retrieve_assignment_history(
    complaint_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("STAFF", "ADMIN")),
):
    try:
        return get_assignment_history(db, complaint_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )


'''@router.post(
    "/{complaint_id}/assign",
    response_model=AssignmentResponse,
)
def assign_or_reassign_complaint(
    complaint_id: int,
    assignment_data: AssignmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("STAFF", "ADMIN")),
):
    try:
        assignment, event_type, previous_staff_id = assign_complaint(
            db=db,
            complaint_id=complaint_id,
            staff_id=assignment_data.staff_id,
            actor_user_id=current_user.user_id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    if event_type is not None:
        try:
            log_assignment_changed(
                complaint_id=complaint_id,
                actor_user_id=current_user.user_id,
                event_type=event_type,
                new_staff_id=assignment.staff_id,
                previous_staff_id=previous_staff_id,
            )
        except Exception:
            logger.exception(
                "Failed to log assignment event for complaint %s",
                complaint_id,
            )

    return assignment
'''

'''@router.get(
    "/{complaint_id}/assignments",
    response_model=list[AssignmentResponse],
)
def retrieve_assignment_history(
    complaint_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("STAFF", "ADMIN")),
):
    try:
        return get_assignment_history(db, complaint_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
'''

@router.patch(
    "/{complaint_id}/status",
    response_model=ComplaintResponse,
)
def change_complaint_status(
    complaint_id: int,
    status_data: ComplaintStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("STAFF", "ADMIN")),
):
    try:
        complaint, old_status = update_complaint_status(
            db=db,
            complaint_id=complaint_id,
            new_status_name=status_data.status_name,
        )
    except ValueError as exc:
        message = str(exc)

        raise HTTPException(
            status_code=(
                status.HTTP_404_NOT_FOUND
                if message == "Complaint not found"
                else status.HTTP_400_BAD_REQUEST
            ),
            detail=message,
        )

    try:
        log_status_changed(
            complaint_id=complaint.complaint_id,
            actor_user_id=current_user.user_id,
            old_status=old_status,
            new_status=status_data.status_name,
        )
    except Exception:
        logger.exception(
            "Failed to log status event for complaint %s",
            complaint_id,
        )

    return complaint


@router.get(
    "/{complaint_id}/activity",
    response_model=list[ComplaintActivityResponse],
)
def retrieve_complaint_activity(
    complaint_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("STUDENT", "STAFF", "ADMIN")
    ),
):
    complaint = get_complaint_by_id(db, complaint_id)

    if complaint is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complaint not found",
        )

    user_roles = {
        role.role_name for role in current_user.roles
    }

    # Students can access only complaints they created.
    if "STUDENT" in user_roles and not (
        {"STAFF", "ADMIN"} & user_roles
    ):
        student = current_user.student_profile

        if (
            student is None
            or complaint.created_by_student_id != student.student_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot access this complaint's activity",
            )

    try:
        return get_complaint_activity(complaint_id)
    except Exception:
        logger.exception(
            "Failed to retrieve activity for complaint %s",
            complaint_id,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve complaint activity",
        )


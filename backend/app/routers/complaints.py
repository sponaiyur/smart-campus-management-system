import logging

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models import (
    User,
    Complaint,
    ComplaintCategory,
    ComplaintAssignment,
    ComplaintPriority,
    ComplaintStatus,
    Location,
    Staff,
)

from app.database.session import get_db
from app.core.dependencies import require_roles
from app.schemas.complaint import ComplaintCreate, ComplaintResponse
from app.services.complaint import (
    create_complaint,
    get_student_complaints,
    get_complaint_by_id,
)
from app.services.complaint_activity import (
    log_complaint_created,
    log_ai_priority_assigned,
    log_assignment_changed,
    log_status_changed,
    get_complaint_activity,
)
from app.schemas.assignment import AssignmentCreate, AssignmentResponse
from app.services.complaint_assignment import (
    assign_complaint,
    get_assignment_history,
)
from app.schemas.complaint_status import ComplaintStatusUpdate
from app.services.complaint_status import update_complaint_status
from app.schemas.complaint_activity import ComplaintActivityResponse
from app.services.complaint_ai import generate_complaint_insights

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

    # MySQL has already committed. MongoDB logging failures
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

    # Log the initial AI/category-rule priority decision.
    priority_assignment = getattr(
        complaint,
        "_priority_assignment",
        None,
    )

    if priority_assignment:
        try:
            log_ai_priority_assigned(
                complaint_id=complaint.complaint_id,
                actor_user_id=current_user.user_id,
                priority_name=priority_assignment["priority_name"],
                source=priority_assignment["source"],
                reasoning=priority_assignment["reasoning"],
            )
        except Exception:
            logger.exception(
                "Failed to log AI priority event for complaint %s",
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


@router.get("/options")
def get_complaint_options(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("STUDENT", "STAFF", "ADMIN")),
):
    categories = db.scalars(
        select(ComplaintCategory).order_by(
            ComplaintCategory.category_name
        )
    ).all()

    locations = db.scalars(
        select(Location).order_by(Location.location_name)
    ).all()

    priorities = db.scalars(
        select(ComplaintPriority).order_by(
            ComplaintPriority.priority_id
        )
    ).all()

    statuses = db.scalars(
        select(ComplaintStatus).order_by(
            ComplaintStatus.status_id
        )
    ).all()

    return {
        "categories": [
            {
                "category_id": item.category_id,
                "category_name": item.category_name,
            }
            for item in categories
        ],
        "locations": [
            {
                "location_id": item.location_id,
                "location_name": item.location_name,
            }
            for item in locations
        ],
        "priorities": [
            {
                "priority_id": item.priority_id,
                "priority_name": item.priority_name,
            }
            for item in priorities
        ],
        "statuses": [
            {
                "status_id": item.status_id,
                "status_name": item.status_name,
            }
            for item in statuses
        ],
    }


@router.get(
    "/queue",
    response_model=list[ComplaintResponse],
)
def list_complaint_queue(
    status_id: int | None = Query(default=None, ge=1),
    priority_id: int | None = Query(default=None, ge=1),
    category_id: int | None = Query(default=None, ge=1),
    assigned_staff_id: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("STAFF", "ADMIN")),
):
    query = select(Complaint)

    if status_id is not None:
        query = query.where(Complaint.status_id == status_id)

    if priority_id is not None:
        query = query.where(Complaint.priority_id == priority_id)

    if category_id is not None:
        query = query.where(Complaint.category_id == category_id)

    if assigned_staff_id is not None:
        active_assignments = select(
            ComplaintAssignment.complaint_id
        ).where(
            ComplaintAssignment.assignee_staff_id == assigned_staff_id,
            ComplaintAssignment.unassigned_at.is_(None),
        )

        query = query.where(
            Complaint.complaint_id.in_(active_assignments)
        )

    query = query.order_by(Complaint.created_at.desc())

    return list(db.scalars(query).all())


@router.get("/staff-options")
def list_staff_options(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("STAFF", "ADMIN")),
):
    staff_members = db.scalars(
        select(Staff)
        .join(Staff.user)
        .order_by(User.full_name)
    ).all()

    return [
        {
            "staff_id": staff.staff_id,
            "full_name": staff.user.full_name,
            "email": staff.user.email,
            "employee_no": staff.employee_no,
            "designation": staff.designation,
        }
        for staff in staff_members
    ]


@router.get("/ai-summary")
def get_ai_complaint_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("STUDENT")),
):
    try:
        return generate_complaint_insights(db, current_user)
    except Exception:
        logger.exception("AI complaint analysis failed")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to generate AI complaint insights",
        )


@router.get(
    "/{complaint_id}",
    response_model=ComplaintResponse,
)
def retrieve_complaint(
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

    # Students without staff/admin privileges can access
    # only complaints belonging to their student profile.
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
                detail="You cannot access this complaint",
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
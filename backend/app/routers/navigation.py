
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.core.dependencies import require_roles
from app.models import User
from app.schemas.navigation import (
    NavigationLocationResponse,
    NavigationRouteRequest,
    NavigationRouteResponse,
)
from app.services.navigation import (
    get_campus_locations,
    calculate_route,
)


router = APIRouter(
    prefix="/navigation",
    tags=["Navigation"],
)


@router.get(
    "/locations",
    response_model=list[NavigationLocationResponse],
)
def list_navigation_locations(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("STUDENT", "STAFF", "ADMIN")
    ),
):
    locations = get_campus_locations(db)

    return [
        {
            "campus_location_id": location.campus_location_id,
            "name": location.name,
            "description": location.description,
        }
        for location in locations
    ]


@router.post(
    "/route",
    response_model=NavigationRouteResponse,
)
def get_navigation_route(
    request: NavigationRouteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("STUDENT", "STAFF", "ADMIN")
    ),
):
    try:
        return calculate_route(
            db=db,
            start_location_id=request.start_location_id,
            destination_location_id=request.destination_location_id,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

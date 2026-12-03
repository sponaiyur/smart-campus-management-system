
from pydantic import BaseModel, Field


class NavigationRouteRequest(BaseModel):
    start_location_id: int = Field(gt=0)
    destination_location_id: int = Field(gt=0)


class NavigationLocationResponse(BaseModel):
    campus_location_id: int
    name: str
    description: str | None = None


class RouteNodeResponse(BaseModel):
    node_id: str
    name: str
    x: float
    y: float
    node_type: str


class RouteInstructionResponse(BaseModel):
    step: int
    instruction: str
    node_id: str


class NavigationRouteResponse(BaseModel):
    start_location: str
    destination: str
    nodes: list[RouteNodeResponse]
    instructions: list[RouteInstructionResponse]
    total_distance: float
    turn_count: int
    estimated_cost: float

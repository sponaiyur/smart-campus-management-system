from sqlalchemy import (
    String,
    ForeignKey,
    UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class LocationEntrance(Base):
    __tablename__ = "location_entrances"

    __table_args__ = (
        UniqueConstraint(
            "campus_location_id",
            "node_id",
            name="uq_location_entrance"
        ),
    )

    entrance_id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    campus_location_id: Mapped[int] = mapped_column(
        ForeignKey("campus_locations.campus_location_id"),
        nullable=False
    )

    node_id: Mapped[str] = mapped_column(
        String(20),
        ForeignKey("navigation_nodes.node_id"),
        nullable=False
    )

    entrance_label: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )
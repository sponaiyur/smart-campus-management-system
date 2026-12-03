from sqlalchemy import (
    String,
    Float,
    Boolean,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class NavigationEdge(Base):
    __tablename__ = "navigation_edges"

    __table_args__ = (
        UniqueConstraint(
            "source_node_id",
            "destination_node_id",
            name="uq_navigation_edge_pair"
        ),
        CheckConstraint(
            "source_node_id != destination_node_id",
            name="ck_navigation_edge_distinct_nodes"
        )
    )

    edge_id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    source_node_id: Mapped[str] = mapped_column(
        String(20),
        ForeignKey("navigation_nodes.node_id"),
        nullable=False
    )

    destination_node_id: Mapped[str] = mapped_column(
        String(20),
        ForeignKey("navigation_nodes.node_id"),
        nullable=False
    )

    distance: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    is_bidirectional: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True
    )

    path_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="WALKWAY"
    )
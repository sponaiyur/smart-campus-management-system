from sqlalchemy import String, Float
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class NavigationNode(Base):
    __tablename__ = "navigation_nodes"

    node_id: Mapped[str] = mapped_column(
        String(20),
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    x: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    y: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    node_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )
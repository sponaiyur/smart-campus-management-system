
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class Location(Base):
    __tablename__ = "locations"

    location_id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    location_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    location_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

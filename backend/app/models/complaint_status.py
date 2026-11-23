
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class ComplaintStatus(Base):
    __tablename__ = "complaint_statuses"

    status_id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    status_name: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False
    )

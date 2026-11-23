
from sqlalchemy import String, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class ComplaintPriority(Base):
    __tablename__ = "complaint_priorities"

    priority_id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    priority_name: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False
    )

    priority_rank: Mapped[int] = mapped_column(
        Integer,
        unique=True,
        nullable=False
    )

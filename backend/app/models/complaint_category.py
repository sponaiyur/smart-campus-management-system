
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class ComplaintCategory(Base):
    __tablename__ = "complaint_categories"

    category_id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    category_name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

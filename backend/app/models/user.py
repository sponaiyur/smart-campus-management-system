
from sqlalchemy import (
    Column,
    ForeignKey,
    Integer,
    String,
    Boolean,
    Table
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


user_roles = Table(
    "user_roles",
    Base.metadata,
    Column(
        "user_id",
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        primary_key=True
    ),
    Column(
        "role_id",
        Integer,
        ForeignKey("roles.role_id", ondelete="CASCADE"),
        primary_key=True
    )
)


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True
    )

    full_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    roles: Mapped[list["Role"]] = relationship(
        secondary=user_roles,
        back_populates="users"
    )

    student_profile: Mapped["Student | None"] = relationship(
        back_populates="user",
        uselist=False
    )

    staff_profile: Mapped["Staff | None"] = relationship(
        back_populates="user",
        uselist=False
    )

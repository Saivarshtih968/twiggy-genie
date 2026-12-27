
import uuid

from sqlalchemy import String, Float, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )

    city: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    address: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    latitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    longitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    diet: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="nonveg"
    )

    allergens: Mapped[list] = mapped_column(
        JSON,
        default=list,
        nullable=False
    )

    default_budget: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=500.0
    )

    user = relationship(
        "User",
        back_populates="profile"
    )

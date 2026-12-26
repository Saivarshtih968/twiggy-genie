
from sqlalchemy import (
    String, Integer, Boolean, Float, ForeignKey, JSON
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Dish(Base):
    __tablename__ = "dishes"

    id: Mapped[str] = mapped_column(String(10), primary_key=True)

    restaurant_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("restaurants.id"),
        nullable=False
    )

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    veg_type: Mapped[str] = mapped_column(String(20), nullable=False)
    jain_friendly: Mapped[bool] = mapped_column(Boolean, default=False)
    spice_level: Mapped[int] = mapped_column(Integer, nullable=False)

    allergens: Mapped[list] = mapped_column(JSON, default=list)

    price: Mapped[float] = mapped_column(Float, nullable=False)
    prep_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    rating: Mapped[float] = mapped_column(Float, nullable=False)

    restaurant = relationship(
        "Restaurant",
        back_populates="dishes"
    )

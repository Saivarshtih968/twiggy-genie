
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.auth.dependencies import get_db, get_current_user
from app.models.restaurant import Restaurant
from app.models.dish import Dish
from app.schemas.restaurant import RestaurantResponse, DishResponse

router = APIRouter(prefix="/commerce", tags=["Commerce"])


@router.get("/restaurants", response_model=list[RestaurantResponse])
def search_restaurants(
    city: str = Query(...),
    cuisine: str | None = None,
    vegetarian: bool | None = None,
    min_rating: float | None = Query(default=None, ge=0, le=5),
    max_price: float | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    query = db.query(Restaurant).filter(
        Restaurant.city.ilike(city.strip())
    )

    if cuisine:
        query = query.filter(Restaurant.cuisine.ilike(f"%{cuisine.strip()}%"))

    if vegetarian is True:
        query = query.filter(
            Restaurant.dishes.any(Dish.veg_type == "veg")
        )

    if min_rating is not None:
        query = query.filter(Restaurant.rating >= min_rating)

    if max_price is not None:
        query = query.filter(
            Restaurant.dishes.any(Dish.price <= max_price)
        )

    return query.order_by(Restaurant.rating.desc()).all()


@router.get(
    "/restaurants/{restaurant_id}/menu",
    response_model=list[DishResponse]
)
def get_menu(
    restaurant_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if restaurant is None:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    return db.query(Dish).filter(
        Dish.restaurant_id == restaurant_id
    ).order_by(Dish.rating.desc()).all()

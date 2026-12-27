
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.cart import Cart
from app.models.confirmation import OrderConfirmation
from app.models.restaurant import Restaurant
from app.models.dish import Dish
from app.models.profile import UserProfile


def create_order_preview(db: Session, user_id: str):
    cart = db.query(Cart).filter(Cart.user_id == user_id).first()

    if cart is None or not cart.items:
        raise HTTPException(status_code=400, detail="Cart is empty")

    profile = db.query(UserProfile).filter(
        UserProfile.user_id == user_id
    ).first()

    if profile is None:
        raise HTTPException(status_code=400, detail="User profile not found")

    restaurant_ids = {
        item.dish.restaurant_id for item in cart.items
    }

    if len(restaurant_ids) != 1:
        raise HTTPException(
            status_code=400,
            detail="All cart items must belong to one restaurant"
        )

    restaurant_id = next(iter(restaurant_ids))

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if restaurant is None or not restaurant.is_open:
        raise HTTPException(
            status_code=400,
            detail="Restaurant is unavailable"
        )

    items = []
    subtotal = 0.0
    snapshot = []

    for item in cart.items:
        dish = item.dish

        if profile.diet == "veg" and dish.veg_type != "veg":
            raise HTTPException(status_code=400, detail="Diet restriction violated")

        if profile.diet == "jain" and not dish.jain_friendly:
            raise HTTPException(status_code=400, detail="Jain restriction violated")

        if profile.diet == "eggetarian" and dish.veg_type == "nonveg":
            raise HTTPException(status_code=400, detail="Diet restriction violated")

        user_allergens = {a.lower() for a in profile.allergens}
        dish_allergens = {a.lower() for a in (dish.allergens or [])}

        if user_allergens.intersection(dish_allergens):
            raise HTTPException(status_code=400, detail="Allergen detected")

        total = float(dish.price) * item.quantity
        subtotal += total

        items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": item.quantity,
            "unit_price": float(dish.price),
            "total_price": total
        })

        snapshot.append({
            "dish_id": dish.id,
            "quantity": item.quantity,
            "unit_price": float(dish.price)
        })

    delivery_fee = 40.0
    total = subtotal + delivery_fee
    eta = sum(item.dish.prep_minutes for item in cart.items) + 20

    confirmation_id = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=5)

    confirmation = OrderConfirmation(
        confirmation_id=confirmation_id,
        user_id=user_id,
        cart_snapshot={"items": snapshot},
        expires_at=expires_at
    )

    db.add(confirmation)
    db.commit()

    return {
        "restaurant_name": restaurant.name,
        "items": items,
        "subtotal": round(subtotal, 2),
        "delivery_fee": delivery_fee,
        "total": round(total, 2),
        "eta_minutes": eta,
        "confirmation_id": confirmation_id,
        "expires_at": expires_at.isoformat()
    }

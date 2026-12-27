
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.dependencies import get_db, get_current_user
from app.services.order_service import create_order_preview
from app.models.confirmation import OrderConfirmation
from app.models.cart import Cart
from app.models.order import Order, OrderItem
from app.models.restaurant import Restaurant
from app.models.profile import UserProfile

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("/preview")
def preview_order(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return create_order_preview(db, current_user.id)


@router.post("/place")
def place_order(
    confirmation_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    confirmation = db.query(OrderConfirmation).filter(
        OrderConfirmation.confirmation_id == confirmation_id,
        OrderConfirmation.user_id == current_user.id
    ).with_for_update().first()

    if confirmation is None:
        raise HTTPException(status_code=400, detail="Invalid confirmation ID")

    if confirmation.used_at is not None:
        raise HTTPException(status_code=400, detail="Confirmation already used")

    if confirmation.expires_at <= datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Confirmation expired")

    cart = db.query(Cart).filter(Cart.user_id == current_user.id).first()

    if cart is None or not cart.items:
        raise HTTPException(status_code=400, detail="Cart is empty")

    current_snapshot = [
        {
            "dish_id": item.dish_id,
            "quantity": item.quantity,
            "unit_price": float(item.dish.price)
        }
        for item in cart.items
    ]

    if confirmation.cart_snapshot.get("items") != current_snapshot:
        raise HTTPException(status_code=400, detail="Cart changed after preview")

    profile = db.query(UserProfile).filter(
        UserProfile.user_id == current_user.id
    ).first()

    restaurant_ids = {item.dish.restaurant_id for item in cart.items}

    if len(restaurant_ids) != 1:
        raise HTTPException(status_code=400, detail="Multiple restaurants in cart")

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == next(iter(restaurant_ids))
    ).first()

    if restaurant is None or not restaurant.is_open:
        raise HTTPException(status_code=400, detail="Restaurant unavailable")

    subtotal = 0.0
    order_items = []

    for item in cart.items:
        dish = item.dish

        if profile.diet == "veg" and dish.veg_type != "veg":
            raise HTTPException(status_code=400, detail="Diet restriction violated")

        if profile.diet == "jain" and not dish.jain_friendly:
            raise HTTPException(status_code=400, detail="Jain restriction violated")

        if profile.diet == "eggetarian" and dish.veg_type == "nonveg":
            raise HTTPException(status_code=400, detail="Diet restriction violated")

        if set(a.lower() for a in profile.allergens).intersection(
            a.lower() for a in (dish.allergens or [])
        ):
            raise HTTPException(status_code=400, detail="Allergen detected")

        subtotal += float(dish.price) * item.quantity

        order_items.append(
            OrderItem(
                dish_id=dish.id,
                dish_name=dish.name,
                quantity=item.quantity,
                unit_price=float(dish.price)
            )
        )

    if subtotal + 40 > 2000:
        raise HTTPException(
            status_code=400,
            detail="Additional confirmation required for orders above ₹2000"
        )

    eta = sum(item.dish.prep_minutes for item in cart.items) + 20

    order = Order(
        user_id=current_user.id,
        restaurant_id=restaurant.id,
        status="PLACED",
        subtotal=subtotal,
        delivery_fee=40,
        total=subtotal + 40,
        delivery_address=profile.address or profile.city,
        eta_minutes=eta
    )

    db.add(order)
    db.flush()

    for item in order_items:
        item.order_id = order.id
        db.add(item)

    confirmation.used_at = datetime.now(timezone.utc)

    for item in list(cart.items):
        db.delete(item)

    db.commit()
    db.refresh(order)

    return {
        "order_id": order.id,
        "status": order.status,
        "total": order.total,
        "eta_minutes": order.eta_minutes
    }


@router.get("/{order_id}")
def track_order(
    order_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == current_user.id
    ).first()

    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")

    return {
        "order_id": order.id,
        "status": order.status,
        "total": order.total,
        "eta_minutes": order.eta_minutes
    }


@router.post("/{order_id}/cancel")
def cancel_order(
    order_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == current_user.id
    ).first()

    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")

    if order.status not in ["PLACED", "ACCEPTED"]:
        raise HTTPException(status_code=400, detail="Order cannot be cancelled")

    order.status = "CANCELLED"
    db.commit()

    return {"message": "Order cancelled", "status": order.status}


import json
from contextvars import ContextVar
from datetime import datetime, timezone

import jwt
from mcp.server.fastmcp import FastMCP
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.config import settings
from app.auth.security import decode_access_token
from app.models.user import User
from app.models.restaurant import Restaurant
from app.models.dish import Dish
from app.models.profile import UserProfile
from app.models.cart import Cart, CartItem
from app.models.confirmation import OrderConfirmation
from app.models.order import Order, OrderItem
from app.services.order_service import create_order_preview


mcp = FastMCP("Twiggy Genie")

current_user_id = ContextVar("current_user_id", default=None)


def get_user_id():
    user_id = current_user_id.get()
    if not user_id:
        raise ValueError("Authentication required")
    return user_id


def get_profile(db: Session, user_id: str):
    return db.query(UserProfile).filter(
        UserProfile.user_id == user_id
    ).first()


def dish_is_allowed(dish: Dish, profile: UserProfile) -> bool:
    if profile.diet == "veg" and dish.veg_type != "veg":
        return False

    if profile.diet == "jain" and not dish.jain_friendly:
        return False

    if profile.diet == "eggetarian" and dish.veg_type == "nonveg":
        return False

    user_allergens = {
        str(a).strip().lower() for a in (profile.allergens or [])
    }
    dish_allergens = {
        str(a).strip().lower() for a in (dish.allergens or [])
    }

    if user_allergens.intersection(dish_allergens):
        return False

    return True


def get_or_create_cart(db: Session, user_id: str):
    cart = db.query(Cart).filter(
        Cart.user_id == user_id
    ).first()

    if cart is None:
        cart = Cart(user_id=user_id)
        db.add(cart)
        db.commit()
        db.refresh(cart)

    return cart


@mcp.tool()
async def search_restaurants(
    city: str,
    cuisine: str = "",
    vegetarian: bool = False,
    min_rating: float = 0,
    max_price: float = 0
) -> dict:
    """Search restaurants by city, cuisine, rating and price."""

    user_id = get_user_id()
    db = SessionLocal()

    try:
        query = db.query(Restaurant).filter(
            Restaurant.city.ilike(city.strip())
        )

        if cuisine:
            query = query.filter(
                Restaurant.cuisine.ilike(f"%{cuisine.strip()}%")
            )

        if vegetarian:
            query = query.filter(
                Restaurant.dishes.any(Dish.veg_type == "veg")
            )

        if min_rating > 0:
            query = query.filter(Restaurant.rating >= min_rating)

        if max_price > 0:
            query = query.filter(
                Restaurant.dishes.any(Dish.price <= max_price)
            )

        restaurants = query.order_by(
            Restaurant.rating.desc()
        ).limit(20).all()

        return {
            "restaurants": [
                {
                    "id": r.id,
                    "name": r.name,
                    "city": r.city,
                    "cuisine": r.cuisine,
                    "rating": r.rating,
                    "price_band": r.price_band,
                    "is_open": r.is_open
                }
                for r in restaurants
            ]
        }
    finally:
        db.close()


@mcp.tool()
async def get_menu(restaurant_id: str) -> dict:
    """Get the available dishes for a restaurant, filtered by user restrictions."""

    user_id = get_user_id()
    db = SessionLocal()

    try:
        profile = get_profile(db, user_id)

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == restaurant_id
        ).first()

        if restaurant is None:
            return {"error": "Restaurant not found"}

        dishes = db.query(Dish).filter(
            Dish.restaurant_id == restaurant_id
        ).order_by(Dish.rating.desc()).all()

        safe_dishes = [
            {
                "id": d.id,
                "name": d.name,
                "veg_type": d.veg_type,
                "jain_friendly": d.jain_friendly,
                "allergens": d.allergens or [],
                "price": d.price,
                "prep_minutes": d.prep_minutes,
                "rating": d.rating
            }
            for d in dishes
            if profile and dish_is_allowed(d, profile)
        ]

        return {
            "restaurant": restaurant.name,
            "dishes": safe_dishes[:100]
        }
    finally:
        db.close()


@mcp.tool()
async def add_to_cart(dish_id: str, quantity: int = 1) -> dict:
    """Add a dish to the authenticated user's cart."""

    if quantity < 1 or quantity > 20:
        return {"error": "Quantity must be between 1 and 20"}

    user_id = get_user_id()
    db = SessionLocal()

    try:
        profile = get_profile(db, user_id)
        dish = db.query(Dish).filter(Dish.id == dish_id).first()

        if profile is None:
            return {"error": "User profile not found"}

        if dish is None:
            return {"error": "Dish not found"}

        if not dish_is_allowed(dish, profile):
            return {"error": "Dish violates your diet or allergen restrictions"}

        cart = get_or_create_cart(db, user_id)

        for existing in cart.items:
            if existing.dish.restaurant_id != dish.restaurant_id:
                return {
                    "error": "Your cart already contains dishes from another restaurant. Clear it first."
                }

        item = db.query(CartItem).filter(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish_id
        ).first()

        if item:
            if item.quantity + quantity > 20:
                return {"error": "Maximum quantity per dish is 20"}
            item.quantity += quantity
        else:
            db.add(CartItem(
                cart_id=cart.id,
                dish_id=dish_id,
                quantity=quantity
            ))

        db.commit()

        return {
            "message": "Dish added to cart",
            "dish_id": dish_id,
            "quantity_added": quantity
        }
    finally:
        db.close()


@mcp.tool()
async def view_cart() -> dict:
    """View the authenticated user's current cart."""

    user_id = get_user_id()
    db = SessionLocal()

    try:
        cart = get_or_create_cart(db, user_id)

        items = []
        subtotal = 0.0

        for item in cart.items:
            price = float(item.dish.price)
            line_total = price * item.quantity
            subtotal += line_total

            items.append({
                "dish_id": item.dish_id,
                "dish_name": item.dish.name,
                "quantity": item.quantity,
                "unit_price": price,
                "total_price": line_total
            })

        return {
            "items": items,
            "subtotal": round(subtotal, 2)
        }
    finally:
        db.close()


@mcp.tool()
async def preview_order() -> dict:
    """Validate the cart and create a short-lived order confirmation ID."""

    user_id = get_user_id()
    db = SessionLocal()

    try:
        result = create_order_preview(db, user_id)
        return result
    except Exception as exc:
        db.rollback()
        return {"error": str(getattr(exc, "detail", str(exc)))}
    finally:
        db.close()


@mcp.tool()
async def place_order(confirmation_id: str) -> dict:
    """Place an order using a valid, unused and unexpired preview confirmation ID."""

    user_id = get_user_id()
    db = SessionLocal()

    try:
        confirmation = db.query(OrderConfirmation).filter(
            OrderConfirmation.confirmation_id == confirmation_id,
            OrderConfirmation.user_id == user_id
        ).with_for_update().first()

        if confirmation is None:
            return {"error": "Invalid confirmation ID"}

        if confirmation.used_at is not None:
            return {"error": "Confirmation has already been used"}

        now = datetime.now(timezone.utc)

        if confirmation.expires_at <= now:
            return {"error": "Confirmation has expired. Preview your order again."}

        cart = db.query(Cart).filter(
            Cart.user_id == user_id
        ).first()

        if cart is None or not cart.items:
            return {"error": "Cart is empty"}

        current_snapshot = [
            {
                "dish_id": item.dish_id,
                "quantity": item.quantity,
                "unit_price": float(item.dish.price)
            }
            for item in cart.items
        ]

        if confirmation.cart_snapshot.get("items") != current_snapshot:
            return {"error": "Cart changed after preview. Preview again."}

        profile = get_profile(db, user_id)

        if profile is None:
            return {"error": "User profile not found"}

        restaurant_ids = {
            item.dish.restaurant_id for item in cart.items
        }

        if len(restaurant_ids) != 1:
            return {"error": "Cart must contain dishes from one restaurant"}

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == next(iter(restaurant_ids))
        ).first()

        if restaurant is None or not restaurant.is_open:
            return {"error": "Restaurant is unavailable"}

        subtotal = 0.0
        order_items = []

        for item in cart.items:
            dish = item.dish

            if not dish_is_allowed(dish, profile):
                return {"error": "Diet or allergen restriction violated"}

            line_total = float(dish.price) * item.quantity
            subtotal += line_total

            order_items.append(OrderItem(
                dish_id=dish.id,
                dish_name=dish.name,
                quantity=item.quantity,
                unit_price=float(dish.price)
            ))

        total = subtotal + 40.0

        if total > 2000:
            return {
                "error": "Additional confirmation is required for orders above ₹2000"
            }

        eta = sum(
            item.dish.prep_minutes for item in cart.items
        ) + 20

        order = Order(
            user_id=user_id,
            restaurant_id=restaurant.id,
            status="PLACED",
            subtotal=subtotal,
            delivery_fee=40,
            total=total,
            delivery_address=profile.address or profile.city,
            eta_minutes=eta
        )

        db.add(order)
        db.flush()

        for order_item in order_items:
            order_item.order_id = order.id
            db.add(order_item)

        confirmation.used_at = now

        for cart_item in list(cart.items):
            db.delete(cart_item)

        db.commit()
        db.refresh(order)

        return {
            "order_id": order.id,
            "status": order.status,
            "total": order.total,
            "eta_minutes": order.eta_minutes
        }

    except Exception as exc:
        db.rollback()
        return {"error": str(exc)}
    finally:
        db.close()


@mcp.tool()
async def track_order(order_id: str) -> dict:
    """Track an order belonging to the authenticated user."""

    user_id = get_user_id()
    db = SessionLocal()

    try:
        order = db.query(Order).filter(
            Order.id == order_id,
            Order.user_id == user_id
        ).first()

        if order is None:
            return {"error": "Order not found"}

        return {
            "order_id": order.id,
            "status": order.status,
            "total": order.total,
            "eta_minutes": order.eta_minutes
        }
    finally:
        db.close()


@mcp.tool()
async def cancel_order(order_id: str) -> dict:
    """Cancel an order if its current status allows cancellation."""

    user_id = get_user_id()
    db = SessionLocal()

    try:
        order = db.query(Order).filter(
            Order.id == order_id,
            Order.user_id == user_id
        ).first()

        if order is None:
            return {"error": "Order not found"}

        if order.status not in ["PLACED", "ACCEPTED"]:
            return {"error": "Order can no longer be cancelled"}

        order.status = "CANCELLED"
        db.commit()

        return {
            "message": "Order cancelled",
            "order_id": order.id,
            "status": order.status
        }
    finally:
        db.close()


class BearerAuthMiddleware:
    """Validate the user's JWT on every MCP HTTP request."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        authorization = headers.get(b"authorization", b"").decode()

        if not authorization.startswith("Bearer "):
            await self._unauthorized(send)
            return

        token = authorization[7:].strip()

        try:
            payload = decode_access_token(token)
            user_id = payload.get("sub")

            if not isinstance(user_id, str) or not user_id:
                raise ValueError("Invalid user ID")

            db = SessionLocal()
            try:
                user = db.query(User).filter(
                    User.id == user_id
                ).first()

                if user is None or not user.is_active:
                    raise ValueError("Inactive or unknown user")
            finally:
                db.close()

        except (jwt.InvalidTokenError, ValueError, TypeError):
            await self._unauthorized(send)
            return

        context_token = current_user_id.set(user_id)

        try:
            await self.app(scope, receive, send)
        finally:
            current_user_id.reset(context_token)

    async def _unauthorized(self, send):
        body = json.dumps({
            "detail": "Invalid or missing bearer token"
        }).encode()

        await send({
            "type": "http.response.start",
            "status": 401,
            "headers": [
                (b"content-type", b"application/json"),
                (b"www-authenticate", b"Bearer")
            ]
        })

        await send({
            "type": "http.response.body",
            "body": body
        })


# Create the Streamable HTTP application.
mcp_http_app = mcp.streamable_http_app()

# Protect every MCP request with bearer authentication.
authenticated_mcp_app = BearerAuthMiddleware(mcp_http_app)

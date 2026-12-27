
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.dependencies import get_db, get_current_user
from app.models.cart import Cart, CartItem
from app.models.dish import Dish
from app.schemas.commerce import CartItemRequest, CartResponse, CartItemResponse

router = APIRouter(prefix="/cart", tags=["Cart"])


def get_or_create_cart(db: Session, user_id: str):
    cart = db.query(Cart).filter(Cart.user_id == user_id).first()

    if cart is None:
        cart = Cart(user_id=user_id)
        db.add(cart)
        db.commit()
        db.refresh(cart)

    return cart


@router.post("/items")
def add_to_cart(
    request: CartItemRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    dish = db.query(Dish).filter(Dish.id == request.dish_id).first()

    if dish is None:
        raise HTTPException(status_code=404, detail="Dish not found")

    cart = get_or_create_cart(db, current_user.id)

    item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == request.dish_id
    ).first()

    if item:
        item.quantity += request.quantity
    else:
        item = CartItem(
            cart_id=cart.id,
            dish_id=request.dish_id,
            quantity=request.quantity
        )
        db.add(item)

    db.commit()

    return {"message": "Item added to cart", "dish_id": dish.id}


@router.get("", response_model=CartResponse)
def view_cart(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    cart = get_or_create_cart(db, current_user.id)

    items = []
    subtotal = 0.0

    for item in cart.items:
        price = float(item.dish.price)
        total = price * item.quantity
        subtotal += total

        items.append(
            CartItemResponse(
                dish_id=item.dish_id,
                dish_name=item.dish.name,
                quantity=item.quantity,
                unit_price=price,
                total_price=total
            )
        )

    return CartResponse(items=items, subtotal=round(subtotal, 2))


@router.delete("/items/{dish_id}")
def remove_from_cart(
    dish_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    cart = db.query(Cart).filter(
        Cart.user_id == current_user.id
    ).first()

    if cart is None:
        raise HTTPException(status_code=404, detail="Cart not found")

    item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish_id
    ).first()

    if item is None:
        raise HTTPException(status_code=404, detail="Cart item not found")

    db.delete(item)
    db.commit()

    return {"message": "Item removed from cart"}

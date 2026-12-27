from pydantic import BaseModel, Field


class RestaurantSearchRequest(BaseModel):
    city: str
    cuisine: str | None = None
    vegetarian: bool | None = None
    min_rating: float | None = Field(default=None, ge=0, le=5)
    max_price: float | None = Field(default=None, gt=0)


class CartItemRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=20)


class CartItemResponse(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: float
    total_price: float


class CartResponse(BaseModel):
    items: list[CartItemResponse]
    subtotal: float


class OrderPreviewResponse(BaseModel):
    restaurant_name: str
    items: list[CartItemResponse]
    subtotal: float
    delivery_fee: float
    total: float
    eta_minutes: int
    confirmation_id: str
    expires_at: str


class OrderResponse(BaseModel):
    order_id: str
    status: str
    total: float
    eta_minutes: int
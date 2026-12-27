from app.database import Base, engine

from app.models import (
    Restaurant,
    Dish,
    User,
    UserProfile,
    Cart,
    CartItem,
    Order,
    OrderItem,
    OrderConfirmation,
)

Base.metadata.create_all(bind=engine)

print("All database tables created successfully!")
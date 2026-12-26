
from sqlalchemy import select, func

from app.database import SessionLocal
from app.models.restaurant import Restaurant
from app.models.dish import Dish


session = SessionLocal()

try:
    restaurant_count = session.scalar(
        select(func.count()).select_from(Restaurant)
    )

    dish_count = session.scalar(
        select(func.count()).select_from(Dish)
    )

    cities = session.scalars(
        select(Restaurant.city).distinct()
    ).all()

    invalid_references = session.scalar(
        select(func.count())
        .select_from(Dish)
        .outerjoin(Restaurant, Dish.restaurant_id == Restaurant.id)
        .where(Restaurant.id.is_(None))
    )

    restaurant = session.get(Restaurant, "R001")
    dish = session.get(Dish, "D0001")

    print("\n========== PHASE 1 VERIFICATION ==========")

    print(f"Restaurants: {restaurant_count}/120")
    print(f"Dishes: {dish_count}/3000")

    print(f"\nCities represented ({len(cities)}):")
    for city in sorted(cities):
        print(f"- {city}")

    print(f"\nInvalid dish references: {invalid_references}")

    print("\nR001 retrieval:", "SUCCESS" if restaurant else "FAILED")
    if restaurant:
        print(f"Restaurant name: {restaurant.name}")

    print("\nD0001 retrieval:", "SUCCESS" if dish else "FAILED")
    if dish:
        print(f"Dish name: {dish.name}")

    print("\n==========================================")

finally:
    session.close()

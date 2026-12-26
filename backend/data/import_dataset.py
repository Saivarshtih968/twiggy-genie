
import json
from pathlib import Path

from sqlalchemy import select, func

from app.database import SessionLocal
from app.models.restaurant import Restaurant
from app.models.dish import Dish


DATA_DIR = Path(__file__).resolve().parent


def load_json(filename):
    file_path = DATA_DIR / filename

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def import_dataset():
    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")

    print(f"Loaded {len(restaurants)} restaurants")
    print(f"Loaded {len(dishes)} dishes")

    session = SessionLocal()

    try:
        # Import restaurants first because dishes reference them.
        for item in restaurants:
            restaurant = Restaurant(
                id=item["id"],
                name=item["name"],
                city=item["city"],
                cuisine=item["cuisine"],
                description=item.get("description"),
                lat=float(item["lat"]),
                lng=float(item["lng"]),
                rating=float(item["rating"]),
                open_hours=item["open_hours"],
                is_open=bool(item["is_open"]),
                price_band=int(item["price_band"]),
            )

            session.merge(restaurant)

        session.flush()

        print("Restaurants imported successfully!")

        # Import dishes.
        for item in dishes:
            allergens = item.get("allergens") or []

            if isinstance(allergens, str):
                allergens = [
                    value.strip()
                    for value in allergens.split(";")
                    if value.strip()
                ]

            dish = Dish(
                id=item["id"],
                restaurant_id=item["restaurant_id"],
                name=item["name"],
                veg_type=item["veg_type"],
                jain_friendly=bool(item["jain_friendly"]),
                spice_level=int(item["spice_level"]),
                allergens=allergens,
                price=float(item["price"]),
                prep_minutes=int(item["prep_minutes"]),
                rating=float(item["rating"]),
            )

            session.merge(dish)

        session.commit()

        print("Dishes imported successfully!")

        restaurant_count = session.scalar(
            select(func.count()).select_from(Restaurant)
        )

        dish_count = session.scalar(
            select(func.count()).select_from(Dish)
        )

        print("\n========== IMPORT SUMMARY ==========")
        print(f"Total restaurants in database: {restaurant_count}")
        print(f"Total dishes in database: {dish_count}")
        print("====================================")

    except Exception as error:
        session.rollback()
        print(f"Import failed: {error}")
        raise

    finally:
        session.close()


if __name__ == "__main__":
    import_dataset()


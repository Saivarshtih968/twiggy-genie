
from app.database import Base, engine

# Import models so SQLAlchemy registers them
from app.models.restaurant import Restaurant
from app.models.dish import Dish

def create_tables():
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully!")

if __name__ == "__main__":
    create_tables()


from app.database import Base, engine

# Import all models so SQLAlchemy registers their tables
from app.models import Restaurant, Dish, User, UserProfile

# Create any tables that do not already exist
Base.metadata.create_all(bind=engine)

print("Database tables created successfully!")

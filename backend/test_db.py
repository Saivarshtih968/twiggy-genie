
import os
import psycopg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    print("DATABASE_URL not found in .env")
else:
    try:
        connection = psycopg.connect(DATABASE_URL)

        print("Successfully connected to Neon PostgreSQL!")

        connection.close()

    except Exception as error:
        print("Database connection failed:")
        print(error)

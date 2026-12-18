import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL

BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / ".env")

APP_NAME = os.getenv("SOLYNK_APP_NAME", "Solynk")
APP_PORT = int(os.getenv("APP_PORT", "9000"))

FRONTEND_URL = os.getenv(
    "FRONTEND_URL",
    "http://localhost:9002"
)

DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=os.environ["POSTGRES_USER"],
    password=os.environ["POSTGRES_PASSWORD"],
    host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
    port=int(os.getenv("POSTGRES_PORT", "10000")),
    database=os.environ["POSTGRES_DB"]
)
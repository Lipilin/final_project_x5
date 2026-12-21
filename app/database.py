from os import environ
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


def get_database_url() -> str | URL:
    if database_url := environ.get("DATABASE_URL"):
        return database_url

    if postgres_host := environ.get("POSTGRES_HOST"):
        return URL.create(
            "postgresql+psycopg",
            username=environ["POSTGRES_USER"],
            password=environ["POSTGRES_PASSWORD"],
            host=postgres_host,
            database=environ["POSTGRES_DB"],
        )

    env_path = Path(__file__).resolve().parents[1] / ".env"
    return dotenv_values(env_path).get("DATABASE_URL") or "sqlite:///./room_booking.db"

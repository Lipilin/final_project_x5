from os import getenv
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


def get_database_url() -> str:
    if database_url := getenv("DATABASE_URL"):
        return database_url

    env_path = Path(__file__).resolve().parents[1] / ".env"
    return dotenv_values(env_path).get("DATABASE_URL") or "sqlite:///./room_booking.db"

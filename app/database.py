from os import environ

from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


def get_database_url() -> URL:
    return URL.create(
        "postgresql+psycopg",
        username=environ["POSTGRES_USER"],
        password=environ["POSTGRES_PASSWORD"],
        host=environ["POSTGRES_HOST"],
        database=environ["POSTGRES_DB"],
    )

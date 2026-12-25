from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.settings import PostgresSettings


SessionFactory = async_sessionmaker[AsyncSession]


class Base(DeclarativeBase):
    pass


def get_database_url(driver: str = "postgresql+psycopg") -> URL:
    settings = PostgresSettings()
    return URL.create(
        driver,
        username=settings.user,
        password=settings.password.get_secret_value(),
        host=settings.host,
        database=settings.db,
    )


@asynccontextmanager
async def get_session_factory() -> AsyncIterator[SessionFactory]:
    engine = create_async_engine(get_database_url("postgresql+asyncpg"), hide_parameters=True)
    try:
        yield async_sessionmaker(engine)
    finally:
        await engine.dispose()

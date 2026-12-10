"""Process-wide SQLAlchemy engine, owned by the app lifespan."""
import logging
from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel

from app.config import Settings

logger = logging.getLogger("testviewer.db")

engine: Engine | None = None


def open_engine(settings: Settings) -> None:
    global engine
    new_engine = create_engine(settings.postgres_url.get_secret_value(), pool_pre_ping=True)
    # Fail fast (like the old psycopg pool's explicit open): one cheap
    # round-trip at startup so an unreachable Postgres crashes the app.
    with new_engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    engine = new_engine
    logger.info("sqlalchemy engine open")


def close_engine() -> None:
    global engine
    if engine is not None:
        engine.dispose()
        logger.info("sqlalchemy engine disposed")
    engine = None


@contextmanager
def session():
    """One SQLModel session off the app-lifetime engine."""
    assert engine is not None, "engine is open for the app lifetime"
    with Session(engine) as s:
        yield s

"""Database setup (SQLAlchemy 2.0 style).

PostgreSQL is the default in Docker (see docker-compose.yml). For a quick local
run without Postgres, the app falls back to a local SQLite file — the URL comes
from the ``DATABASE_URL`` environment variable (see ``app/config.py``).
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings


def _engine_kwargs(url: str) -> dict:
    # SQLite needs this flag; PostgreSQL must not get it.
    if url.startswith("sqlite"):
        return {"connect_args": {"check_same_thread": False}}
    return {"pool_pre_ping": True}


engine = create_engine(settings.DATABASE_URL, **_engine_kwargs(settings.DATABASE_URL))
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    """Base class for all ORM models."""

    pass


def get_db():
    """FastAPI dependency: yields a database session, then closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables (imports models so they register on Base)."""
    import app.models  # noqa: F401  (imported for its side effect)

    Base.metadata.create_all(bind=engine)

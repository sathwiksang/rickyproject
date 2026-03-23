"""
SonicLens — Database Initialization

Provides engine creation, session management, and schema bootstrap.
Run this module directly to create all tables:

    python -m backend.database
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from backend.models import Base

logger = logging.getLogger(__name__)

_engine: Engine | None = None
_SessionFactory: sessionmaker[Session] | None = None


def init_engine(database_url: str, *, echo: bool = False) -> Engine:
    """
    Create and cache the SQLAlchemy engine.

    For SQLite connections, enables WAL mode and foreign key enforcement
    via PRAGMA statements on every new connection.
    """
    global _engine, _SessionFactory

    connect_args: dict = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    _engine = create_engine(
        database_url,
        echo=echo,
        connect_args=connect_args,
        pool_pre_ping=True,
    )

    # Enable SQLite-specific pragmas
    if database_url.startswith("sqlite"):

        @event.listens_for(_engine, "connect")
        def _set_sqlite_pragmas(dbapi_conn, _connection_record):
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.execute("PRAGMA foreign_keys=ON;")
            cursor.execute("PRAGMA busy_timeout=5000;")
            cursor.close()

    _SessionFactory = sessionmaker(bind=_engine, expire_on_commit=False)

    logger.info("Database engine initialized: %s", database_url.split("?")[0])
    return _engine


def get_engine() -> Engine:
    """Return the cached engine, raising if not yet initialized."""
    if _engine is None:
        raise RuntimeError("Database engine not initialized. Call init_engine() first.")
    return _engine


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """
    Provide a transactional session scope.

    Commits on clean exit, rolls back on exception, and always closes
    the session when the context manager exits.
    """
    if _SessionFactory is None:
        raise RuntimeError("Session factory not initialized. Call init_engine() first.")

    session = _SessionFactory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def create_all_tables() -> None:
    """Create all tables defined in the ORM models."""
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    logger.info("All database tables created successfully.")


def drop_all_tables() -> None:
    """Drop all tables — use with extreme caution."""
    engine = get_engine()
    Base.metadata.drop_all(bind=engine)
    logger.warning("All database tables dropped.")


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from config import get_config

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    cfg = get_config()
    init_engine(cfg.SQLALCHEMY_DATABASE_URI, echo=True)
    create_all_tables()
    print("✔ Database schema initialized.")

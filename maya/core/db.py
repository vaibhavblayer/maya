"""Database configuration and session utilities for Maya."""

from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

# Base directory for resolving default database path.
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_DB_PATH = _PROJECT_ROOT / "data" / "problems.db"


def _resolve_db_path() -> Path:
    """Return the configured SQLite file path, ensuring parent directories exist."""
    db_path = os.getenv("DPP_DB_PATH")
    if db_path:
        path = Path(db_path).expanduser()
    else:
        path = _DEFAULT_DB_PATH

    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _build_database_url() -> str:
    """Construct the SQLAlchemy database URL from the resolved path."""
    path = _resolve_db_path()
    return f"sqlite:///{path}"


DATABASE_URL: str | None = None
engine: Engine | None = None

SessionLocal = sessionmaker(
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    class_=Session,
)

Base = declarative_base()


def configure_engine(*, force: bool = False) -> Engine:
    """Configure the SQLAlchemy engine and session factory."""
    global engine, DATABASE_URL

    if engine is not None and not force:
        return engine

    if engine is not None:
        engine.dispose()

    DATABASE_URL = _build_database_url()
    engine = create_engine(
        DATABASE_URL,
        future=True,
        echo=os.getenv("SQLALCHEMY_ECHO", "0") == "1",
    )
    SessionLocal.configure(bind=engine)
    return engine


def reset_engine() -> Engine:
    """Force rebuilding of the SQLAlchemy engine (primarily for tests)."""
    return configure_engine(force=True)


def init_db() -> None:
    """Create all database tables."""
    configure_engine()
    # Import here to register models with the metadata
    from maya.core import models  # noqa: F401

    assert engine is not None
    Base.metadata.create_all(bind=engine)


@contextmanager
def session_scope() -> Iterator[Session]:
    """Provide a transactional scope around a series of operations."""
    configure_engine()
    session: Session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_database_path() -> Path:
    """Return the filesystem path for the configured SQLite database."""
    configure_engine()
    assert engine is not None
    db_path = engine.url.database
    if not db_path:
        raise RuntimeError("SQLite database path not configured")
    return Path(db_path)


# Ensure the engine is configured when the module is imported.
configure_engine()

from __future__ import annotations

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from .models import Base


def make_engine(url: str):
    kw = {"connect_args": {"check_same_thread": False}} if url.startswith("sqlite") else {}
    eng = create_engine(url, **kw)
    if url.startswith("sqlite"):
        @event.listens_for(eng, "connect")
        def _fk(dbapi_conn, _):  # enforce FK cascades in SQLite
            dbapi_conn.execute("PRAGMA foreign_keys=ON")
    return eng


def init_db(engine) -> sessionmaker:
    # Development convenience. Staging/production use Alembic migrations (Milestone 6).
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)

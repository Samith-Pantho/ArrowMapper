import logging

import pytest
from sqlalchemy import create_engine, inspect, text, StaticPool
from sqlalchemy.orm import Session

from app.infrastructure import database
from app.infrastructure.database import get_db, init_db
from app.infrastructure.settings import settings


class TestGetDb:
    """database.get_db"""

    def test_get_db_yields_session_and_closes_it(self):
        """get_db() is a plain generator: advancing it yields a Session bound to the
        module's SessionLocal, and advancing past the yield runs the
        `finally: db.close()` cleanup."""
        gen = get_db()
        db = next(gen)
        assert isinstance(db, Session)

        with pytest.raises(StopIteration):
            next(gen)


class TestBeforeCursorExecute:
    """database.before_cursor_execute (SQLAlchemy event listener)"""

    def test_logs_sql_when_debug_enabled(self, test_db: Session, monkeypatch, caplog):
        """The listener is registered on the SQLAlchemy `Engine` base class, so it
        fires for any engine's cursor executes — including the sqlite engine used by
        the `test_db` fixture — not just the module's production engine."""
        monkeypatch.setattr(settings, "debug", True)

        with caplog.at_level(logging.DEBUG, logger="app.infrastructure.database"):
            test_db.execute(text("SELECT 1"))

        assert any("SQL:" in message for message in caplog.messages)

    def test_does_not_log_sql_when_debug_disabled(self, test_db: Session, monkeypatch, caplog):
        monkeypatch.setattr(settings, "debug", False)

        with caplog.at_level(logging.DEBUG, logger="app.infrastructure.database"):
            test_db.execute(text("SELECT 1"))

        assert not any("SQL:" in message for message in caplog.messages)


class TestInitDb:
    """database.init_db"""

    def test_init_db_creates_tables(self, monkeypatch):
        """init_db() calls Base.metadata.create_all(bind=engine) using the module-level
        `engine`. Swap it for a throwaway in-memory sqlite engine so the test doesn't
        touch the real (production) database configuration."""
        test_engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        monkeypatch.setattr(database, "engine", test_engine)

        init_db()

        table_names = inspect(test_engine).get_table_names()
        assert len(table_names) > 0

"""Hard guardrails for database-backed ArrowMapper evaluations."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping
from urllib.parse import unquote, urlparse


class UnsafeEvaluationDatabase(RuntimeError):
    """Raised when an evaluation could target a non-test database."""


@dataclass(frozen=True)
class TestDatabaseTarget:
    url: str
    host: str
    port: int | None
    database: str
    username: str | None


def validate_test_database_url(url: str, *, required_suffix: str = "_test") -> TestDatabaseTarget:
    parsed = urlparse(url)
    if parsed.scheme not in {"postgresql", "postgres"}:
        raise UnsafeEvaluationDatabase("ArrowMapper evaluations require a PostgreSQL test database")
    database = unquote(parsed.path.lstrip("/"))
    if not database or not database.lower().endswith(required_suffix.lower()):
        raise UnsafeEvaluationDatabase(
            f"refusing database {database or '<missing>'!r}; its name must end in {required_suffix!r}"
        )
    if not parsed.hostname:
        raise UnsafeEvaluationDatabase("test database URL has no host")
    return TestDatabaseTarget(
        url=url,
        host=parsed.hostname,
        port=parsed.port,
        database=database,
        username=unquote(parsed.username) if parsed.username else None,
    )


def require_test_database(environment: Mapping[str, str] | None = None) -> TestDatabaseTarget:
    """Return the evaluation DB target only when both independent guards pass.

    Deliberately does not inspect DATABASE_URL, so a developer's normal ArrowMapper
    connection can never become an implicit fallback for generated validation workloads.
    """
    values = os.environ if environment is None else environment
    if values.get("ARROWMAPPER_VALIDATION_MODE") != "1":
        raise UnsafeEvaluationDatabase("ARROWMAPPER_VALIDATION_MODE=1 is required")
    url = values.get("ARROWMAPPER_VALIDATION_DATABASE_URL")
    if not url:
        raise UnsafeEvaluationDatabase("ARROWMAPPER_VALIDATION_DATABASE_URL is required")
    return validate_test_database_url(url)


def assert_connected_test_database(connection, expected: TestDatabaseTarget) -> str:
    """Verify the server-reported database before creating or deleting fixtures."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_database()")
        row = cursor.fetchone()
    actual = str(row[0]) if row else ""
    if actual != expected.database or not actual.lower().endswith("_test"):
        raise UnsafeEvaluationDatabase(
            f"connected database {actual!r} does not match guarded target {expected.database!r}"
        )
    return actual

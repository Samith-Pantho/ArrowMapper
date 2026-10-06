"""Read-only PostgreSQL inspection for RO4, plus the evaluation database reset.

All reads are explicit SQL against the isolated ``arrow_mapper_validation_test``
database. The connection target is guarded before it is opened and the
server-reported database name is checked after connecting. Nothing here imports
from ``backend/app``, so the invariant predicates cannot inherit the
application's own view of its state.

The one write is ``reset_ro4_documents``: RO4 truncates the document-owned tables
between seeds, and ``assert_empty_evaluation_database`` refuses to start a study
on a database that already holds documents, so a previous run's rows can never
be mistaken for this run's.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator

from validation.common.test_database import assert_connected_test_database, require_test_database

# The four tables whose rows belong to one committed version.
VERSION_TABLES = ("pca_rdl_ontology", "pca_rdl_quality", "pca_rdl_potential")


@contextmanager
def connection() -> Iterator[Any]:
    target = require_test_database()
    try:
        import psycopg2
    except ImportError as exc:  # pragma: no cover - environment guard
        raise RuntimeError("psycopg2 is required for RO4 database inspection") from exc
    conn = psycopg2.connect(target.url)
    try:
        assert_connected_test_database(conn, target)
        yield conn
    finally:
        conn.close()


def query_rows(conn: Any, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    with conn.cursor() as cursor:
        cursor.execute(sql, params)
        names = [item.name for item in cursor.description]
        return [dict(zip(names, row)) for row in cursor.fetchall()]


def _scalar(conn: Any, sql: str, params: tuple[Any, ...] = ()) -> int:
    with conn.cursor() as cursor:
        cursor.execute(sql, params)
        row = cursor.fetchone()
    return int(row[0]) if row and row[0] is not None else 0


_HISTORY_SQL = """
    SELECT h.document_history_id AS id,
           h.document_version AS version,
           h.previous_history_id AS previous,
           h.validation_status AS status,
           h.validation_summary AS summary,
           h.company_id AS company_id,
           h.create_dt AS created,
           (SELECT COUNT(*) FROM pca_rdl_ontology o
             WHERE o.document_history_id = h.document_history_id) AS ontology_rows,
           (SELECT COUNT(*) FROM pca_rdl_quality q
              JOIN pca_rdl_ontology o ON o.pca_rdl_id = q.pca_rdl_id
             WHERE o.document_history_id = h.document_history_id) AS quality_rows,
           (SELECT COUNT(*) FROM pca_rdl_potential p
              JOIN pca_rdl_ontology o ON o.pca_rdl_id = p.pca_rdl_id
             WHERE o.document_history_id = h.document_history_id) AS potential_rows,
           (SELECT COUNT(*) FROM company_mapping_quality cq
              JOIN pca_rdl_quality q ON q.pca_rdl_quality_id = cq.pca_rdl_quality_id
              JOIN pca_rdl_ontology o ON o.pca_rdl_id = q.pca_rdl_id
             WHERE o.document_history_id = h.document_history_id)
         + (SELECT COUNT(*) FROM company_mapping_potential cp
              JOIN pca_rdl_potential p ON p.pca_rdl_potential_id = cp.pca_rdl_potential_id
              JOIN pca_rdl_ontology o ON o.pca_rdl_id = p.pca_rdl_id
             WHERE o.document_history_id = h.document_history_id) AS mapping_rows
      FROM document_history h
     WHERE h.document_id = %s
     ORDER BY h.create_dt, split_part(h.document_version, '.', 1)::int, h.document_history_id
"""


def document_snapshot(conn: Any, document_id: str) -> dict[str, Any]:
    """One document as the database holds it, in a form the invariants can read.

    History rows are ordered by ``(create_dt, major version, id)``. The clock is
    the application's own and can tie between two processes (fact 14), so the
    version number breaks a tie rather than a random identifier; the number of
    tied neighbours is recorded so a collision is investigated before a chain
    defect is reported as a versioning fault.
    """
    document = query_rows(
        conn,
        "SELECT status, document_version_latest AS version_latest, company_id FROM document WHERE document_id = %s",
        (document_id,),
    )
    history = query_rows(conn, _HISTORY_SQL, (document_id,))
    for row in history:
        row["created"] = row["created"].isoformat() if row.get("created") is not None else None
        for name in ("ontology_rows", "quality_rows", "potential_rows", "mapping_rows"):
            row[name] = int(row[name])
    audit_rows = query_rows(
        conn,
        "SELECT action_type, log_type, COUNT(*) AS n FROM audit_log WHERE entity_id = %s GROUP BY action_type, log_type",
        (document_id,),
    )
    ties = sum(1 for earlier, later in zip(history, history[1:]) if earlier["created"] == later["created"])
    return {
        "document": {
            "status": document[0]["status"] if document else None,
            "version_latest": document[0]["version_latest"] if document else None,
        },
        "owner_company_id": document[0]["company_id"] if document else None,
        "history": history,
        "audit": {f"{row['action_type']}|{row['log_type']}": int(row["n"]) for row in audit_rows},
        "timestamp_ties": ties,
    }


def global_row_counts(conn: Any) -> dict[str, int]:
    """Row counts of every version-scoped table, for before/after refusal checks."""
    return {
        "history": _scalar(conn, "SELECT COUNT(*) FROM document_history"),
        "ontology": _scalar(conn, "SELECT COUNT(*) FROM pca_rdl_ontology"),
        "quality": _scalar(conn, "SELECT COUNT(*) FROM pca_rdl_quality"),
        "potential": _scalar(conn, "SELECT COUNT(*) FROM pca_rdl_potential"),
        "mapping": _scalar(conn, "SELECT COUNT(*) FROM company_mapping_quality")
        + _scalar(conn, "SELECT COUNT(*) FROM company_mapping_potential"),
    }


def orphan_rows(conn: Any) -> int:
    """Version-scoped rows that no committed history row owns."""
    return _scalar(
        conn,
        "SELECT COUNT(*) FROM pca_rdl_ontology o "
        "LEFT JOIN document_history h ON h.document_history_id = o.document_history_id "
        "WHERE h.document_history_id IS NULL",
    )


def document_history(conn: Any, document_id: str) -> list[dict[str, Any]]:
    return query_rows(
        conn,
        "SELECT document_history_id, document_version, previous_history_id, validation_status, "
        "validation_summary, create_dt FROM document_history WHERE document_id = %s "
        "ORDER BY create_dt, split_part(document_version, '.', 1)::int, document_history_id",
        (document_id,),
    )


def audit_rows(conn: Any, document_id: str) -> list[dict[str, Any]]:
    return query_rows(
        conn,
        "SELECT audit_log_id, user_id, action_type, entity_id, details, log_type, create_dt "
        "FROM audit_log WHERE entity_id = %s ORDER BY create_dt, audit_log_id",
        (document_id,),
    )


def database_document_count(conn: Any) -> int:
    return _scalar(conn, "SELECT COUNT(*) FROM document")


def assert_empty_evaluation_database(conn: Any) -> None:
    count = database_document_count(conn)
    if count:
        raise RuntimeError(
            f"RO4 requires an empty evaluation database; it already holds {count} document(s). "
            "Rerun through run_validations.sh, which starts a fresh stack."
        )


def reset_ro4_documents(conn: Any) -> None:
    """Truncate the document-owned tables; companies, users and ontology rows remain."""
    with conn.cursor() as cursor:
        cursor.execute("DELETE FROM company_mapping_quality")
        cursor.execute("DELETE FROM company_mapping_potential")
        cursor.execute("DELETE FROM pca_rdl_quality")
        cursor.execute("DELETE FROM pca_rdl_potential")
        cursor.execute("DELETE FROM pca_rdl_ontology")
        cursor.execute("DELETE FROM audit_log WHERE entity_type = 'document'")
        cursor.execute("UPDATE document_history SET previous_history_id = NULL")
        cursor.execute("DELETE FROM document_history")
        cursor.execute("DELETE FROM document")
    conn.commit()

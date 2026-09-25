"""Shared hard-delete helpers for Evaluation scripts' throwaway test data.

The API's own DELETE endpoints soft-delete (Company/Document.status set to
"deleted"/"archived" — see backend/app/services/company_service.py and
document_service.py) — the rows stay in the database forever. These helpers
connect directly to Postgres and remove rows entirely, walking each entity's
full dependency tree in FK-safe order (none of the FKs in models.py declare
ON DELETE CASCADE, so the database itself will reject an out-of-order raw
DELETE). Every function commits its own single transaction and is a no-op on
an empty id list.

Usage from any Evaluation script:
    from db_test_cleanup import get_connection, hard_delete_documents, hard_delete_companies

    conn = get_connection()
    hard_delete_documents(conn, [doc_id])
    conn.close()

Prereqs: pip install psycopg2-binary
"""
import os

import psycopg2

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://arrow_mapper_user:arrow_mapper_pass@localhost:5432/arrow_mapper_db",
)


def get_connection():
    return psycopg2.connect(DATABASE_URL)


def hard_delete_documents(conn, document_ids):
    """Fully remove one or more documents and everything under them:
    company_mapping_quality/potential -> pca_rdl_quality/potential ->
    pca_rdl_ontology -> document_history -> document, plus any audit_log
    rows about them. The company_mapping_* deletes are scoped via a join
    back to these specific documents' own pca_rdl_ontology rows, not by
    company_id, so mappings belonging to any other document are untouched.
    """
    document_ids = list(document_ids or [])
    if not document_ids:
        return
    with conn.cursor() as cur:
        cur.execute("""
            DELETE FROM company_mapping_quality WHERE pca_rdl_quality_id IN (
                SELECT prq.pca_rdl_quality_id FROM pca_rdl_quality prq
                JOIN pca_rdl_ontology pro ON pro.pca_rdl_id = prq.pca_rdl_id
                JOIN document_history dh ON dh.document_history_id = pro.document_history_id
                WHERE dh.document_id = ANY(%s)
            )
        """, (document_ids,))
        cur.execute("""
            DELETE FROM company_mapping_potential WHERE pca_rdl_potential_id IN (
                SELECT prp.pca_rdl_potential_id FROM pca_rdl_potential prp
                JOIN pca_rdl_ontology pro ON pro.pca_rdl_id = prp.pca_rdl_id
                JOIN document_history dh ON dh.document_history_id = pro.document_history_id
                WHERE dh.document_id = ANY(%s)
            )
        """, (document_ids,))
        cur.execute("""
            DELETE FROM pca_rdl_quality WHERE pca_rdl_id IN (
                SELECT pro.pca_rdl_id FROM pca_rdl_ontology pro
                JOIN document_history dh ON dh.document_history_id = pro.document_history_id
                WHERE dh.document_id = ANY(%s)
            )
        """, (document_ids,))
        cur.execute("""
            DELETE FROM pca_rdl_potential WHERE pca_rdl_id IN (
                SELECT pro.pca_rdl_id FROM pca_rdl_ontology pro
                JOIN document_history dh ON dh.document_history_id = pro.document_history_id
                WHERE dh.document_id = ANY(%s)
            )
        """, (document_ids,))
        cur.execute("""
            DELETE FROM pca_rdl_ontology WHERE document_history_id IN (
                SELECT document_history_id FROM document_history WHERE document_id = ANY(%s)
            )
        """, (document_ids,))
        # document_history.previous_history_id self-references the chain — break
        # it first so no row is still "pointed to" when its turn to delete comes.
        cur.execute("UPDATE document_history SET previous_history_id = NULL WHERE document_id = ANY(%s)", (document_ids,))
        cur.execute("DELETE FROM document_history WHERE document_id = ANY(%s)", (document_ids,))
        cur.execute("DELETE FROM audit_log WHERE entity_type = 'document' AND entity_id = ANY(%s)", (document_ids,))
        cur.execute("DELETE FROM document WHERE document_id = ANY(%s)", (document_ids,))
    conn.commit()


def hard_delete_users(conn, user_ids):
    """Fully remove one or more users: their audit_log rows, and any
    ontology_file rows they generated (the file row's created_by is nullable,
    so it's cleared rather than deleting evidence of a real generated file).
    Raises (and rolls back) if a user still owns a document/document_history/
    pca_rdl_*/company_mapping_* row as create_by — callers must hard-delete
    those first (e.g. via hard_delete_documents/hard_delete_companies) rather
    than have this silently leave orphaned-looking data or fail confusingly
    on the final DELETE's FK violation.
    """
    user_ids = list(user_ids or [])
    if not user_ids:
        return
    with conn.cursor() as cur:
        owns_something = {
            "document": "create_by", "document_history": "create_by",
            "pca_rdl_ontology": "create_by", "pca_rdl_quality": "create_by",
            "pca_rdl_potential": "create_by", "company_mapping_quality": "create_by",
            "company_mapping_potential": "create_by",
        }
        for table, column in owns_something.items():
            cur.execute(f"SELECT 1 FROM {table} WHERE {column} = ANY(%s) LIMIT 1", (user_ids,))
            if cur.fetchone():
                raise RuntimeError(
                    f"hard_delete_users: user(s) {user_ids} still own rows in '{table}' via "
                    f"'{column}' — hard-delete those first (e.g. hard_delete_documents/"
                    f"hard_delete_companies) before deleting the user."
                )
        cur.execute("UPDATE ontology_file SET created_by = NULL WHERE created_by = ANY(%s)", (user_ids,))
        cur.execute("DELETE FROM audit_log WHERE user_id = ANY(%s)", (user_ids,))
        cur.execute('DELETE FROM "user" WHERE user_id = ANY(%s)', (user_ids,))
    conn.commit()


def hard_delete_ontology_files(conn, file_ids):
    """Fully remove one or more generated/uploaded ontology_file rows (e.g. from
    POST /ontology/generate). Only removes the database row — the .ttl file
    itself lives on the backend server's storage volume, which Evaluation
    scripts running outside that container can't reach to delete."""
    file_ids = list(file_ids or [])
    if not file_ids:
        return
    with conn.cursor() as cur:
        cur.execute("DELETE FROM audit_log WHERE entity_type = 'ontology' AND entity_id = ANY(%s)", (file_ids,))
        cur.execute("DELETE FROM ontology_file WHERE file_id = ANY(%s)", (file_ids,))
    conn.commit()


def hard_delete_companies(conn, company_ids):
    """Fully remove one or more companies and everything under them: their
    documents (via hard_delete_documents' cascade), direct company_mapping_*
    rows, users (via hard_delete_users' cascade), and finally the company row
    itself.
    """
    company_ids = list(company_ids or [])
    if not company_ids:
        return
    with conn.cursor() as cur:
        cur.execute("SELECT document_id FROM document WHERE company_id = ANY(%s)", (company_ids,))
        document_ids = [row[0] for row in cur.fetchall()]
    hard_delete_documents(conn, document_ids)

    with conn.cursor() as cur:
        cur.execute("DELETE FROM company_mapping_quality WHERE company_id = ANY(%s)", (company_ids,))
        cur.execute("DELETE FROM company_mapping_potential WHERE company_id = ANY(%s)", (company_ids,))
        cur.execute('SELECT user_id FROM "user" WHERE company_id = ANY(%s)', (company_ids,))
        user_ids = [row[0] for row in cur.fetchall()]
    conn.commit()

    hard_delete_users(conn, user_ids)

    with conn.cursor() as cur:
        cur.execute("DELETE FROM company WHERE company_id = ANY(%s)", (company_ids,))
    conn.commit()

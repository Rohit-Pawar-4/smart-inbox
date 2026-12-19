"""Postgres (Supabase) data access using psycopg 3.

A short-lived connection is opened per request. That works well with
Supabase's transaction pooler; prepared statements are disabled because
pooled connections can't safely reuse them.
"""
import os
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row

VALID_STATUSES = ["New", "Reviewed", "Resolved"]

COLUMNS = (
    "id, name, contact, message, category, urgency, summary, "
    "suggested_reply, status, error, created_at"
)


@contextmanager
def get_conn():
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set")
    with psycopg.connect(
        url,
        row_factory=dict_row,
        prepare_threshold=None,
        connect_timeout=10,
    ) as conn:
        yield conn  # commits on success, rolls back on error


def insert_inquiry(name, contact, message, triage, error):
    with get_conn() as conn:
        row = conn.execute(
            f"""
            insert into inquiries
                (name, contact, message, category, urgency, summary,
                 suggested_reply, error)
            values (%s, %s, %s, %s, %s, %s, %s, %s)
            returning {COLUMNS}
            """,
            (
                name,
                contact,
                message,
                triage["category"],
                triage["urgency"],
                triage.get("summary"),
                triage.get("suggested_reply"),
                error,
            ),
        ).fetchone()
    return row


def list_inquiries(status=None):
    with get_conn() as conn:
        if status:
            rows = conn.execute(
                f"select {COLUMNS} from inquiries where status = %s "
                "order by created_at desc",
                (status,),
            ).fetchall()
        else:
            rows = conn.execute(
                f"select {COLUMNS} from inquiries order by created_at desc"
            ).fetchall()
    return rows


def update_status(inquiry_id, status):
    with get_conn() as conn:
        row = conn.execute(
            f"update inquiries set status = %s where id = %s returning {COLUMNS}",
            (status, inquiry_id),
        ).fetchone()
    return row

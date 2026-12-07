"""Persistent SQLite store for field-audit case tracking and verified active-learning feedback."""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_AUDIT_DB_PATH = ROOT / "data" / "processed" / "audit_cases.db"
VALID_STATUSES: tuple[str, ...] = ("queued", "dispatched", "confirmed_theft", "false_alarm")

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS audit_cases (
    cons_no TEXT PRIMARY KEY,
    status TEXT NOT NULL CHECK(status IN ('queued','dispatched','confirmed_theft','false_alarm')),
    notes TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);
"""


def get_db_path() -> Path:
    """Resolve the active SQLite database path (respects AUDIT_DB_PATH dynamically for tests)."""
    override = os.environ.get("AUDIT_DB_PATH", "").strip()
    return Path(override) if override else DEFAULT_AUDIT_DB_PATH


def _connect() -> sqlite3.Connection:
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute(_SCHEMA_SQL)
    conn.commit()
    return conn


def init_db() -> Path:
    """Ensure the audit_cases SQLite file and schema exist."""
    with _connect() as conn:
        conn.execute(_SCHEMA_SQL)
        conn.commit()
    return get_db_path()


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "cons_no": str(row["cons_no"]),
        "status": str(row["status"]),
        "notes": str(row["notes"]),
        "updated_at": str(row["updated_at"]),
    }


def list_cases(status: str | None = None) -> list[dict[str, Any]]:
    """Return persisted audit cases sorted newest-first, optionally filtered by status."""
    with _connect() as conn:
        if status:
            if status not in VALID_STATUSES:
                raise ValueError(f"Invalid status `{status}`. Must be one of {VALID_STATUSES}.")
            rows = conn.execute(
                "SELECT cons_no, status, notes, updated_at FROM audit_cases WHERE status = ? ORDER BY updated_at DESC",
                (status,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT cons_no, status, notes, updated_at FROM audit_cases ORDER BY updated_at DESC"
            ).fetchall()
    return [_row_to_dict(r) for r in rows]


def case_counts() -> dict[str, int]:
    """Return count of stored audit cases per valid status."""
    counts = {s: 0 for s in VALID_STATUSES}
    with _connect() as conn:
        rows = conn.execute(
            "SELECT status, COUNT(*) AS cnt FROM audit_cases GROUP BY status"
        ).fetchall()
    for row in rows:
        st = str(row["status"])
        if st in counts:
            counts[st] = int(row["cnt"])
    return counts


def status_map() -> dict[str, dict[str, Any]]:
    """Return {cons_no: case_dict} lookup across all saved audit cases."""
    return {c["cons_no"]: c for c in list_cases()}


def get_case(cons_no: str) -> dict[str, Any] | None:
    """Fetch a single saved case record by meter ID, or None if not yet tracked."""
    cid = str(cons_no).strip()
    if not cid:
        return None
    with _connect() as conn:
        row = conn.execute(
            "SELECT cons_no, status, notes, updated_at FROM audit_cases WHERE cons_no = ?",
            (cid,),
        ).fetchone()
    return _row_to_dict(row) if row is not None else None


def upsert_case(cons_no: str, status: str, notes: str = "") -> dict[str, Any]:
    """Insert or update an audit case status and inspector notes."""
    cid = str(cons_no).strip()
    if not cid:
        raise ValueError("cons_no must not be empty.")
    st = str(status).strip()
    if st not in VALID_STATUSES:
        raise ValueError(f"Invalid status `{st}`. Must be one of {VALID_STATUSES}.")
    clean_notes = str(notes or "")
    now_iso = datetime.now(timezone.utc).isoformat()

    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO audit_cases (cons_no, status, notes, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(cons_no) DO UPDATE SET
                status = excluded.status,
                notes = excluded.notes,
                updated_at = excluded.updated_at
            """,
            (cid, st, clean_notes, now_iso),
        )
        conn.commit()
        row = conn.execute(
            "SELECT cons_no, status, notes, updated_at FROM audit_cases WHERE cons_no = ?",
            (cid,),
        ).fetchone()
    return _row_to_dict(row)


def delete_case(cons_no: str) -> bool:
    """Delete a tracked case by meter ID. Returns True if a row was removed."""
    cid = str(cons_no).strip()
    if not cid:
        return False
    with _connect() as conn:
        cur = conn.execute("DELETE FROM audit_cases WHERE cons_no = ?", (cid,))
        conn.commit()
        return cur.rowcount > 0


def confirmed_feedback_items() -> list[dict[str, Any]]:
    """Map resolved field outcomes (`confirmed_theft` -> 1, `false_alarm` -> 0) for active learning."""
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT cons_no, status, notes, updated_at
            FROM audit_cases
            WHERE status IN ('confirmed_theft', 'false_alarm')
            ORDER BY updated_at DESC
            """
        ).fetchall()
    out: list[dict[str, Any]] = []
    for r in rows:
        st = str(r["status"])
        out.append({
            "cons_no": str(r["cons_no"]),
            "label": 1 if st == "confirmed_theft" else 0,
            "status": st,
            "notes": str(r["notes"]),
            "updated_at": str(r["updated_at"]),
        })
    return out

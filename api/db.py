"""SQLite storage for generation runs (plain SQL, no ORM)."""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id           TEXT PRIMARY KEY,
    prompt       TEXT NOT NULL,
    status       TEXT NOT NULL CHECK (status IN ('queued', 'running', 'done', 'failed')),
    plan_json    TEXT,
    error        TEXT,
    file_count   INTEGER,
    duration_s   REAL,
    created_at   TEXT NOT NULL,
    finished_at  TEXT
);
CREATE INDEX IF NOT EXISTS idx_runs_created_at ON runs (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_runs_status ON runs (status);
"""


def db_path() -> Path:
    return Path(os.getenv("CODECRAFT_DB", "data/codecraft.db"))


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)


def create_run(run_id: str, prompt: str) -> None:
    with connect() as conn:
        conn.execute(
            "INSERT INTO runs (id, prompt, status, created_at) VALUES (?, ?, 'queued', ?)",
            (run_id, prompt, _now()),
        )


def mark_running(run_id: str) -> None:
    with connect() as conn:
        conn.execute("UPDATE runs SET status = 'running' WHERE id = ?", (run_id,))


def mark_done(run_id: str, plan: dict, file_count: int, duration_s: float) -> None:
    with connect() as conn:
        conn.execute(
            """UPDATE runs
               SET status = 'done', plan_json = ?, file_count = ?, duration_s = ?, finished_at = ?
               WHERE id = ?""",
            (json.dumps(plan), file_count, round(duration_s, 2), _now(), run_id),
        )


def mark_failed(run_id: str, error: str, duration_s: float) -> None:
    with connect() as conn:
        conn.execute(
            """UPDATE runs
               SET status = 'failed', error = ?, duration_s = ?, finished_at = ?
               WHERE id = ?""",
            (error[:2000], round(duration_s, 2), _now(), run_id),
        )


def _row_to_dict(row: sqlite3.Row) -> dict:
    d = dict(row)
    d["plan"] = json.loads(d.pop("plan_json")) if d.get("plan_json") else None
    return d


def get_run(run_id: str) -> Optional[dict]:
    with connect() as conn:
        row = conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
    return _row_to_dict(row) if row else None


def list_runs(limit: int = 20, status: Optional[str] = None) -> list[dict]:
    query = "SELECT * FROM runs"
    params: list = []
    if status:
        query += " WHERE status = ?"
        params.append(status)
    query += " ORDER BY created_at DESC, rowid DESC LIMIT ?"
    params.append(limit)
    with connect() as conn:
        rows = conn.execute(query, params).fetchall()
    return [_row_to_dict(r) for r in rows]


def stats() -> dict:
    """Aggregate numbers across all runs."""
    with connect() as conn:
        row = conn.execute(
            """SELECT COUNT(*)                                            AS total_runs,
                      SUM(CASE WHEN status = 'done'   THEN 1 ELSE 0 END)  AS succeeded,
                      SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END)  AS failed,
                      ROUND(AVG(CASE WHEN status = 'done' THEN duration_s END), 2) AS avg_duration_s,
                      COALESCE(SUM(file_count), 0)                        AS files_generated
               FROM runs"""
        ).fetchone()
    return {k: (row[k] if row[k] is not None else 0) for k in row.keys()}

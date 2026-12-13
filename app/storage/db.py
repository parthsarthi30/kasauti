"""C7: SQLite storage. save_run, load_run, list_runs.

DB file ka path env var KASAUTI_DB se aata hai, default `kasauti.db`.
Har call apna connection kholta hai, isliye FastAPI ke threads mein safe hai.
API key State mein hoti hi nahi; yahan bhi kabhi nahi likhi jaati.
"""
import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone

from app.contracts import State

DEFAULT_DB_PATH = "kasauti.db"
SPEC_PREVIEW_CHARS = 80

_SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    run_id     TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    mode       TEXT NOT NULL,
    status     TEXT NOT NULL,
    state_json TEXT NOT NULL
)
"""


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(os.environ.get("KASAUTI_DB", DEFAULT_DB_PATH))
    conn.execute(_SCHEMA)
    return conn


def save_run(state: State) -> None:
    """Run save karo. Same run_id dobara aaye toh update hota hai, created_at wahi rehta hai."""
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with closing(_connect()) as conn, conn:  # `with conn` = commit/rollback
        conn.execute(
            """
            INSERT INTO runs (run_id, created_at, mode, status, state_json)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(run_id) DO UPDATE SET
                mode = excluded.mode,
                status = excluded.status,
                state_json = excluded.state_json
            """,
            (state["run_id"], now, state["mode"], state["status"], json.dumps(state)),
        )


def load_run(run_id: str) -> State:
    """Run wapas lo. Na mile toh KeyError."""
    with closing(_connect()) as conn:
        row = conn.execute(
            "SELECT state_json FROM runs WHERE run_id = ?", (run_id,)
        ).fetchone()
    if row is None:
        raise KeyError(f"run {run_id!r} nahi mila")
    return json.loads(row[0])


def list_runs() -> list[dict]:
    """Saare runs, naye pehle. History screen ke liye halka summary, poora State nahi."""
    with closing(_connect()) as conn:
        rows = conn.execute(
            """
            SELECT run_id, created_at, mode, status,
                   substr(json_extract(state_json, '$.spec'), 1, ?)
            FROM runs
            ORDER BY created_at DESC, rowid DESC
            """,
            (SPEC_PREVIEW_CHARS,),
        ).fetchall()
    return [
        {
            "run_id": r[0],
            "created_at": r[1],
            "mode": r[2],
            "status": r[3],
            "spec_preview": r[4] or "",
        }
        for r in rows
    ]

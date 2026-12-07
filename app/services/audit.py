"""SQLite audit storage; each operation owns and closes its connection."""
import json
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """CREATE TABLE IF NOT EXISTS query_audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    question TEXT NOT NULL,
    source_used TEXT NOT NULL,
    trace_json TEXT NOT NULL
)"""

def _path():
    # Lazy configuration import keeps the storage layer independently testable.
    from app.core.config import get_settings
    return get_settings().audit_db_path

@contextmanager
def _connect(path=None):
    target = str(path if path is not None else _path())
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(target, timeout=10)) as con:
        with con:
            con.execute(SCHEMA)
            yield con

def init_db() -> None:
    with _connect():
        pass

def write_audit(question: str, source_used: str, trace: list[str]) -> None:
    with _connect() as con:
        con.execute(
            "INSERT INTO query_audit(created_at, question, source_used, trace_json) VALUES (?, ?, ?, ?)",
            (datetime.now(timezone.utc).isoformat(), question, source_used, json.dumps(trace)),
        )

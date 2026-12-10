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

def summarize(path):
    """Read only aggregate counts, never raw questions or traces."""
    uri=Path(path).resolve().as_uri()+"?mode=ro"
    with closing(sqlite3.connect(uri,uri=True,timeout=10)) as con:
        # A single grouped query gives a consistent snapshot.
        rows=con.execute("SELECT source_used,COUNT(*) FROM query_audit GROUP BY source_used ORDER BY source_used").fetchall()
    return {"total_queries":sum(count for _,count in rows),
            "sources":{source:count for source,count in rows}}


def main(argv=None):
    import argparse
    parser=argparse.ArgumentParser(description="Summarize existing query audit counts without reading question text.")
    parser.add_argument("database",type=Path)
    args=parser.parse_args(argv)
    try:
        print(json.dumps(summarize(args.database),indent=2))
    except sqlite3.Error:
        parser.exit(1,"Unable to read the audit database. Check its path and schema.\n")


if __name__=="__main__":
    main()

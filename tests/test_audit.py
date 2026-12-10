import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app.services import audit

class AuditTests(unittest.TestCase):
    def test_first_write_creates_nested_directory_and_schema(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/"nested"/"audit.db"
            with patch.object(audit,"_path",return_value=target):
                audit.write_audit("question","kb",["retrieve"])
                audit.init_db()
                audit.write_audit("other","fallback",[])
            with sqlite3.connect(target) as con:
                rows=con.execute("SELECT question,source_used,trace_json FROM query_audit ORDER BY id").fetchall()
            self.assertEqual(rows,[("question","kb",json.dumps(["retrieve"])),("other","fallback","[]")])
    def test_connection_is_closed_and_failed_transaction_rolls_back(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/"audit.db"
            with audit._connect(target): pass
            with self.assertRaises(RuntimeError):
                with audit._connect(target) as con:
                    con.execute("INSERT INTO query_audit(created_at,question,source_used,trace_json) VALUES ('now','x','y','[]')")
                    raise RuntimeError("rollback")
            with self.assertRaises(sqlite3.ProgrammingError):
                con.execute("SELECT 1")
            with sqlite3.connect(target) as check:
                self.assertEqual(check.execute("SELECT count(*) FROM query_audit").fetchone()[0],0)

    def test_summary_read_only_and_aggregate(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/"audit ? data.db"
            with patch.object(audit,"_path",return_value=target):
                audit.write_audit("private question","kb",["private trace"])
                audit.write_audit("other","kb",[])
                audit.write_audit("different","fallback",[])
            before=target.read_bytes()
            self.assertEqual(audit.summarize(target),{"total_queries":3,"sources":{"fallback":1,"kb":2}})
            self.assertEqual(target.read_bytes(),before)
            missing=Path(d)/"absent.db"
            with self.assertRaises(sqlite3.Error):
                audit.summarize(missing)
            self.assertFalse(missing.exists())

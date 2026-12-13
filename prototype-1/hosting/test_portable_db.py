"""Local fictional rehearsal. No application state, services or secrets needed."""
from contextlib import closing
import hashlib
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "api"), str(HERE.parents[1] / "solo_demo")]
import app
import whatsapp
from portable_db import REQUIRED, check, copy_database


class MoveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src, self.dst = (Path(tmp.name) / name for name in ("source #1.sqlite", "destination.sqlite"))
        app.init(self.src)
        with closing(app.connect(self.src)) as db, db:
            whatsapp.init(db, demo=True)

    def test_copy_includes_committed_wal_and_inbox(self):
        with closing(app.connect(self.src)) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA wal_autocheckpoint=0")
            db.execute("CREATE TABLE migration_probe(id INTEGER PRIMARY KEY)")
            db.execute("INSERT INTO migration_probe VALUES (12)")
            db.commit()
            self.assertTrue(Path(str(self.src) + "-wal").exists())
            source = {name: db.execute("SELECT * FROM " + name).fetchall() for name in REQUIRED}
            report = copy_database(self.src, self.dst)
        self.assertEqual(self.dst.stat().st_mode & 0o777, 0o600)
        self.assertEqual(report["sha256"], hashlib.sha256(self.dst.read_bytes()).hexdigest())
        self.assertFalse(Path(str(self.dst) + "-wal").exists())
        with closing(app.connect(self.dst)) as restored:
            self.assertEqual(restored.execute("SELECT id FROM migration_probe").fetchone()[0], 12)
            for name, rows in source.items():
                self.assertEqual(rows, restored.execute("SELECT * FROM " + name).fetchall(), name)

    def test_refuse_overwrite_and_stale_sidecar(self):
        sentinel = self.src.read_bytes()
        with self.assertRaises(FileExistsError):
            copy_database(self.src, self.src)
        self.assertEqual(sentinel, self.src.read_bytes())
        Path(str(self.dst) + "-wal").touch()
        with self.assertRaises(FileExistsError):
            copy_database(self.src, self.dst)
        self.assertFalse(self.dst.exists())

    def test_reject_partial_database_without_creating_destination(self):
        with closing(app.connect(self.src)) as db, db:
            db.execute("ALTER TABLE wa_receipts RENAME TO incomplete")
        with self.assertRaises(ValueError):
            copy_database(self.src, self.dst)
        self.assertFalse(self.dst.exists())

    def test_refuse_broken_references(self):
        with closing(sqlite3.connect(self.src)) as db, db:
            db.execute("PRAGMA foreign_keys=OFF")
            db.execute("CREATE TABLE migration_probe(s INTEGER REFERENCES students(id))")
            db.execute("INSERT INTO migration_probe VALUES (-415)")
        with self.assertRaises(ValueError):
            check(self.src)

    def test_missing_source_cannot_create_empty_database(self):
        with self.assertRaises(FileNotFoundError):
            check(self.dst)
        self.assertFalse(self.dst.exists())


if __name__ == "__main__":
    unittest.main()

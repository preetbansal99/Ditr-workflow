"""Copy or inspect a trusted Prototype 1 SQLite database, never a live restore."""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

# A V1 JSON export from solo_demo does not include the inbox tables.
REQUIRED = frozenset("""
    students enrollments receipts expenses leads lead_events lead_imports
    lead_preview ad_spend ad_drafts reply_drafts wa_contacts wa_messages wa_receipts
""".split())


def read_only(path):
    conn = sqlite3.connect(path.resolve(strict=True).as_uri() + "?mode=ro", uri=True)
    conn.execute("PRAGMA query_only=ON")
    conn.execute("PRAGMA trusted_schema=OFF")
    return conn


def check(path):
    with closing(read_only(path)) as db:
        tables = {row[0] for row in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )}
        if not REQUIRED.issubset(tables):
            raise ValueError("Not a complete Prototype 1 SQLite snapshot.")
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("SQLite integrity check failed.")
        if db.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("The database contains orphaned records.")
        return {"verified": True, "tables": len(tables)}


def copy_database(source, target):
    """Use the online backup API, including committed WAL pages. No overwrites."""
    if any(Path(str(target) + suffix).exists() for suffix in ("", "-wal", "-shm", "-journal")):
        raise FileExistsError("A destination file or sidecar already exists.")
    with TemporaryDirectory(dir=target.parent) as staging:
        snapshot = Path(staging) / "snapshot.sqlite"
        snapshot.touch(mode=0o600, exist_ok=False)
        with closing(read_only(source)) as src, closing(sqlite3.connect(snapshot)) as dest:
            src.backup(dest)
            # A standalone file is safer to transport than a WAL sidecar set.
            if dest.execute("PRAGMA journal_mode=DELETE").fetchone() != ("delete",):
                raise ValueError("Could not create a standalone snapshot.")
        report = check(snapshot)
        with snapshot.open("rb") as stream:
            report["sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
        # On a local filesystem this publishes a complete file atomically or
        # fails if the target was created since our existence check.
        os.link(snapshot, target)
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    backup = commands.add_parser("copy", help="Copy all records into a NEW SQLite file.")
    backup.add_argument("source", type=Path)
    backup.add_argument("destination", type=Path)
    probe = commands.add_parser("check", help="Inspect SQLite integrity, required tables and references.")
    probe.add_argument("source", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    try:
        report = check(args.source) if args.operation == "check" else copy_database(args.source, args.destination)
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.error(f"{type(exc).__name__}: check source, permissions and destination. No restore performed.")
    print(json.dumps(report))


if __name__ == "__main__":
    main()

"""Rehearse a V1 fictional backup in empty RAM; never write the running database.

Run: python verify_backup.py ditr-fictional-backup.json
The checksum detects accidental changes, not malicious edits. Use your own file.
"""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3

if __package__:
    from . import ads, drafts, leads, ledger, owner_tools
else:
    import ads, drafts, leads, ledger, owner_tools


def verify(snapshot):
    """Return aggregate rupee subunits only after exact row and FK checks."""
    fields = owner_tools.BACKUP_COLUMNS
    if (not isinstance(snapshot, dict)
            or snapshot.keys() != {"schema_version", "created_at_utc", "tables", "tables_sha256"}
            or type(snapshot["schema_version"]) is not int or snapshot["schema_version"] != 1
            or not isinstance(snapshot["created_at_utc"], str)
            or datetime.fromisoformat(snapshot["created_at_utc"]).tzinfo != timezone.utc):
        raise ValueError("Unsupported format.")
    tables = snapshot["tables"]
    if (not isinstance(tables, dict) or tables.keys() != fields.keys()
            or owner_tools.digest(tables) != snapshot["tables_sha256"]):
        raise ValueError("Incomplete tables or checksum mismatch.")

    # SQL identifiers come solely from the fixed application allowlist, not JSON.
    with closing(sqlite3.connect(":memory:")) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        for module in (leads, ledger, ads, drafts, owner_tools):
            module.init(db)
        for table in reversed(fields):
            db.execute(f"DELETE FROM {table}")  # only fresh synthetic seed rows in RAM
        for table, labels in fields.items():
            cols = labels.split()
            query = f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join('?' for _ in cols)})"
            if not isinstance(tables[table], list):
                raise ValueError("Missing row list.")
            for row in tables[table]:
                if (not isinstance(row, dict) or row.keys() != set(cols)
                        or any(v is not None and type(v) not in (str, int) for v in row.values())):
                    raise ValueError("Invalid backup row.")
                db.execute(query, [row[c] for c in cols])
        if db.execute("PRAGMA foreign_key_check").fetchone() or db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("Inconsistent database.")
        restored = owner_tools.export_snapshot(db)
        if restored["tables_sha256"] != snapshot["tables_sha256"]:
            raise ValueError("Restored data differs from source.")

        seats = ledger.snapshot(db)
        paid = sum(r["paid_paise"] for r in seats)
        if paid != sum(r["amount_paise"] for r in ledger.verified_receipts(db)):
            raise ValueError("Received fees do not reconcile.")
        return {
            "enrollments": len(seats),
            "paid_paise": paid,
            "due_paise": sum(r["due_paise"] for r in seats),
            "credit_paise": sum(r["credit_paise"] for r in seats),
            "expenses_paise": db.execute("SELECT coalesce(sum(amount_paise), 0) FROM expenses").fetchone()[0],
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup", type=Path)
    args = parser.parse_args()
    try:
        summary = verify(json.loads(args.backup.read_text(encoding="utf-8")))
    except (OSError, ValueError, OverflowError, RecursionError, sqlite3.Error):
        parser.error("Could not verify this backup. Use a complete V1 export; no live data was changed.")
    print("Restored and verified in memory only:", json.dumps(summary))


if __name__ == "__main__":
    main()

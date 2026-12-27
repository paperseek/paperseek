"""Offline, reversible 1.1.2 projection. Stop writers and back up the database first."""
import argparse
import json
from pathlib import Path
import sqlite3

from paperseek_core.verification.engine import VerificationResult


def legacy(result):
    VerificationResult.model_validate(result)
    data = {k: v for k, v in result.items() if k not in {"doi_checks", "web", "web_selection", "batch_credits"}}
    data["candidates"] = [{k: v for k, v in candidate.items()
                           if k not in {"online_year", "has_issue_year", "work_type", "sources", "field_sources"}}
                          for candidate in result["candidates"]]
    return data


def convert(db, restore, *, postgres=False):
    """Run inside an exclusive transaction. The backup column shares the row's access and deletion rules."""
    table = "public.verification_rows" if postgres else "verification_rows"
    if not restore:
        kind = "jsonb" if postgres else "text"
        db.execute(f"ALTER TABLE {table} ADD COLUMN result_v113 {kind}")
    marker = "%s" if postgres else "?"
    value = "%s::jsonb" if postgres else "?"
    column = "result_v113" if restore else "result"
    changed = 0
    # Read bounded pages. Do not mutate a table while a SQLite SELECT cursor is still advancing.
    last = None
    while True:
        after = f" AND (batch,number)>({marker},{marker})" if last else ""
        rows = db.execute(f"SELECT batch,number,result,result_v113 FROM {table} WHERE {column} IS NOT NULL"
                          f"{after} ORDER BY batch,number LIMIT 100", last or ()).fetchall()
        if not rows:
            break
        for batch, number, current, backup in rows:
            original = backup if restore else current
            projected = legacy(original if postgres else json.loads(original))
            if restore:
                if not current or (current if postgres else json.loads(current)) != projected:
                    raise ValueError("A projected row changed. Reconcile the backup before restoring.")
                db.execute(f"UPDATE {table} SET result=result_v113 WHERE batch={marker} AND number={marker}",
                           (batch, number))
            else:
                db.execute(f"UPDATE {table} SET result_v113=result,result={value} WHERE batch={marker} AND number={marker}",
                           (json.dumps(projected, ensure_ascii=False), batch, number))
            changed += 1
        last = rows[-1][:2]
    if restore:
        db.execute(f"ALTER TABLE {table} DROP COLUMN result_v113")
    return changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "restore"])
    parser.add_argument("database", type=Path)
    parser.add_argument("--apply", action="store_true", help="Commit changes. Default is a dry run.")
    args = parser.parse_args()
    db = sqlite3.connect(args.database.resolve(strict=True).as_uri() + "?mode=rw", uri=True)
    try:
        db.execute("BEGIN EXCLUSIVE")
        count = convert(db, args.action == "restore")
        if args.apply:
            db.commit()
        print("Applied" if args.apply else "Dry run", count)
    finally:
        db.close()


if __name__ == "__main__":
    main()

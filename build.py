"""Compute the marts in SQLite and export an offline dashboard with no customer identifiers."""

import csv
import json
import sqlite3
from contextlib import closing

from ingest import load
from source import ROOT


def build(db):
    db.executescript((ROOT / "sales.sql").read_text(encoding="utf-8"))
    queries = {
        "monthly": "SELECT * FROM monthly ORDER BY market,month",
        "cohorts": "SELECT * FROM cohorts ORDER BY market,cohort,month",
        "products": "SELECT * FROM best_sellers",
        "daily": "SELECT * FROM calendar_sales ORDER BY market,day",
    }
    tables = {}
    folder = ROOT / "reports"
    folder.mkdir(exist_ok=True)
    for name, query in queries.items():
        cursor = db.execute(query)
        columns = [col[0] for col in cursor.description]
        records = cursor.fetchall()
        with (folder / f"{name}.csv").open("w", encoding="utf-8", newline="") as out:
            writer = csv.writer(out, lineterminator="\n")
            writer.writerow(columns)
            writer.writerows(records)
        tables[name] = [dict(zip(columns, row, strict=True)) for row in records]
    return tables


def export(tables):
    payload = json.dumps(tables, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    template = (ROOT / "template.html").read_text(encoding="utf-8")
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "index.html").write_text(
        template.replace("__RETAIL__", payload), encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    with closing(sqlite3.connect(load())) as db:
        data = build(db)
        print("Rows in scope:", db.execute("SELECT COUNT(*) FROM goods").fetchone()[0])
        print("Total net, pence:", sum(r["net"] for r in data["monthly"] if r["market"] == "All"))
        export(data)

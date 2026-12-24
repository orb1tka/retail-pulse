import csv
import sqlite3
import unittest
from pathlib import Path

ROOT = Path(__file__).parent


def read(name):
    with (ROOT / "reports" / name).open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


class RetailTest(unittest.TestCase):
    def test_invoice_and_credit(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("""CREATE TABLE lines(invoice TEXT,sku TEXT,label TEXT,qty INTEGER,
            day TEXT,pence INTEGER,customer TEXT,country TEXT)""")
        db.executemany(
            "INSERT INTO lines VALUES (?,?,?,?,?,?,?,?)",
            [
                ("1", "22111", "One", 1, "2011-02-01", 100, "10", "A"),
                ("1", "22112", "Two", 1, "2011-02-01", 300, "10", "A"),
                ("2", "22112", "Two", 1, "2011-02-02", 200, None, "A"),
                ("C3", "22112", "Two", -1, "2011-02-03", -300, "10", "A"),
                ("3", "POST", "Postage", 1, "2011-02-05", 900, "10", "A"),
                ("4", "22111", "One", 1, "2011-02-04", 400, "10", "B"),
                ("5", "22111", "One", 1, "2011-03-05", 400, "10", "B"),
                ("6", "22111", "One", 1, "2011-12-01", 700, "10", "B"),
            ],
        )
        db.executescript((ROOT / "sales.sql").read_text(encoding="utf-8"))
        self.assertEqual(
            db.execute(
                "SELECT gross,credits,net,orders,buyers,anonymous FROM monthly WHERE market='A'"
            ).fetchone(),
            (600, 300, 300, 2, 1, 200),
        )
        self.assertEqual(
            db.execute(
                "SELECT buyers FROM monthly WHERE market='All' AND month='2011-02'"
            ).fetchone()[0],
            1,
        )
        self.assertEqual(
            db.execute(
                "SELECT active FROM cohorts WHERE market='All' AND cohort='2011-02' AND month='2011-03'"
            ).fetchone()[0],
            1,
        )
        self.assertEqual(db.execute("SELECT MAX(month) FROM monthly").fetchone()[0], "2011-03")

    def test_sales_reconcile(self):
        rows = read("monthly.csv")
        totals = [r for r in rows if r["market"] == "All"]
        self.assertEqual(len(totals), 12)
        self.assertEqual(sum(int(r["net"]) for r in totals), 935094721)
        for total in totals:
            month = total["month"]
            for field in ("gross", "credits", "net", "orders"):
                self.assertEqual(
                    int(total[field]),
                    sum(
                        int(r[field]) for r in rows if r["month"] == month and r["market"] != "All"
                    ),
                )

    def test_daily_mart(self):
        daily = read("daily.csv")
        for r in read("monthly.csv"):
            days = [
                d for d in daily if d["market"] == r["market"] and d["day"].startswith(r["month"])
            ]
            for key in ("net", "gross", "credits", "orders"):
                self.assertEqual(sum(int(d[key]) for d in days), int(r[key]))

    def test_cohort_denominators(self):
        cohorts = read("cohorts.csv")
        counts = {
            (r["market"], r["month"]): int(r["active"])
            for r in cohorts
            if r["cohort"] == r["month"]
        }
        self.assertEqual(sum(n for (market, _), n in counts.items() if market == "All"), 4293)
        for r in cohorts:
            self.assertLessEqual(int(r["active"]), counts[r["market"], r["cohort"]])
            self.assertLessEqual(r["cohort"], r["month"])

    def test_dashboard_has_no_customer_column(self):
        text = (ROOT / "docs/index.html").read_text(encoding="utf-8")
        self.assertNotIn("__RETAIL__", text)
        self.assertNotIn('"customer":', text)
        self.assertNotIn("<script src=", text)

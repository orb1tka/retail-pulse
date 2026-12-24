"""Cache the spreadsheet locally. The dashboard reads anonymized aggregates only."""

import sqlite3
from decimal import ROUND_HALF_UP, Decimal
from io import BytesIO
from zipfile import ZipFile

from openpyxl import load_workbook

from source import ROOT, archive

DB = ROOT / "data" / "retail.sqlite"


def read_rows(book):
    for invoice, code, name, qty, time, price, buyer, market in book.active.iter_rows(
        min_row=2, values_only=True
    ):
        # Some unit prices have three decimals. Only round after multiplying by quantity.
        amount = Decimal(str(price)) * qty * 100
        pence = int(amount.to_integral_value(rounding=ROUND_HALF_UP))
        yield (
            str(invoice),
            str(code),
            name,
            qty,
            time.date().isoformat(),
            pence,
            str(buyer) if buyer is not None else None,
            market,
        )


def load():
    path = archive()
    if DB.is_file():
        return DB
    with ZipFile(path) as src:
        book = load_workbook(
            BytesIO(src.read("Online Retail.xlsx")), read_only=True, data_only=True
        )
    temp = DB.with_suffix(".tmp")
    db = sqlite3.connect(temp)
    try:
        db.execute("DROP TABLE IF EXISTS lines")
        db.execute("""CREATE TABLE lines (
            invoice TEXT, sku TEXT, label TEXT, qty INTEGER, day TEXT,
            pence INTEGER, customer TEXT, country TEXT)""")
        db.executemany("INSERT INTO lines VALUES (?,?,?,?,?,?,?,?)", read_rows(book))
        if db.execute("SELECT COUNT(*) FROM lines").fetchone()[0] != 541_909:
            raise ValueError("Incomplete spreadsheet")
        db.commit()
    finally:
        db.close()
        book.close()
    temp.replace(DB)
    return DB


if __name__ == "__main__":
    print(load())

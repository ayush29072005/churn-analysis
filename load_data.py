"""Read the Excel file, clean it, and load it into MySQL. Run this once."""
from concurrent.futures import ProcessPoolExecutor

import pandas as pd
from sqlalchemy import text

from db import DB_NAME, FOLDER, get_engine

EXCEL_FILE = FOLDER / "online_retail_II.xlsx"


def read_sheet(number):
    return pd.read_excel(EXCEL_FILE, sheet_name=number)


def clean(df):
    df = df.copy()
    df.columns = ["invoice", "stock_code", "description", "quantity",
                  "invoice_date", "price", "customer_id", "country"]
    df = df.drop_duplicates()
    # Without a customer ID we cannot tell who came back
    df = df.dropna(subset=["customer_id"])
    df = df[df["price"] > 0]

    df["customer_id"] = df["customer_id"].astype(int)
    df["invoice"] = df["invoice"].astype(str)
    df["stock_code"] = df["stock_code"].astype(str)
    return df


def main():
    if not EXCEL_FILE.exists():
        raise SystemExit(f"Dataset not found: {EXCEL_FILE}")

    # Connect first, so a wrong password fails before the slow Excel read
    with get_engine(database=None).begin() as conn:
        conn.execute(text(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}"))

    print("Reading Excel (this takes a few minutes)...")
    # The file has two sheets, one per year. Read both at the same time.
    with ProcessPoolExecutor(2) as pool:
        sheets = list(pool.map(read_sheet, [0, 1]))
    raw = pd.concat(sheets, ignore_index=True)
    df = clean(raw)
    print(f"Rows before cleaning: {len(raw):,}")
    print(f"Rows after cleaning:  {len(df):,}")

    # Replaces the transactions table if it already exists
    df.to_sql("transactions", get_engine(), if_exists="replace",
              index=False, chunksize=10000)
    print("Loaded into MySQL table: transactions")


if __name__ == "__main__":
    main()

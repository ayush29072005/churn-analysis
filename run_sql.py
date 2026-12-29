"""Run a .sql file in MySQL and bring the result back into Python.

python run_sql.py                   runs features.sql
python run_sql.py churn_label.sql   runs churn_label.sql
"""
import sys

import pandas as pd
from sqlalchemy import text

from db import FOLDER, get_engine

pd.set_option("display.width", 200, "display.max_columns", None)

file_name = sys.argv[1] if len(sys.argv) > 1 else "features.sql"
query = (FOLDER / file_name).read_text(encoding="utf-8")

with get_engine().connect() as conn:
    result = pd.read_sql(text(query), conn)

print("Rows, columns:", result.shape)
print(result.head())

if "churned" in result.columns:
    print(f"\nChurned: {result['churned'].mean():.1%}")
    print("\nAverages (0 = came back, 1 = churned):")
    print(result.drop(columns="customer_id").groupby("churned").mean().round(1))

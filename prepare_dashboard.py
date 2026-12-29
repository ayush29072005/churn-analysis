"""Create the CSV files that the Power BI dashboard reads."""
import pandas as pd
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sqlalchemy import text

from db import FOLDER, get_engine
from model import load_customers, make_models, split_columns

OUTPUT = FOLDER / "dashboard_data"

# Page 1: sales and cancellations per month
MONTHLY_SQL = """
SELECT
    CAST(DATE_FORMAT(invoice_date, '%Y-%m-01') AS DATE) AS month_start,
    SUM(CASE WHEN invoice NOT LIKE 'C%' THEN quantity * price ELSE 0 END) AS sales,
    SUM(CASE WHEN invoice LIKE 'C%' THEN -quantity * price ELSE 0 END) AS cancelled_value,
    COUNT(DISTINCT CASE WHEN invoice NOT LIKE 'C%' THEN invoice END) AS orders,
    COUNT(DISTINCT CASE WHEN invoice NOT LIKE 'C%' THEN customer_id END) AS active_customers
FROM transactions
GROUP BY month_start
ORDER BY month_start
"""

# Page 3: cancellations per product.
# Real products start with 5 digits. Others are postage, fees and manual entries.
PRODUCTS_SQL = """
SELECT
    stock_code,
    MAX(description) AS product,
    SUM(CASE WHEN invoice NOT LIKE 'C%' THEN quantity ELSE 0 END) AS units_sold,
    SUM(CASE WHEN invoice LIKE 'C%' THEN -quantity ELSE 0 END) AS units_cancelled,
    SUM(CASE WHEN invoice NOT LIKE 'C%' THEN quantity * price ELSE 0 END) AS sales,
    SUM(CASE WHEN invoice LIKE 'C%' THEN -quantity * price ELSE 0 END) AS cancelled_value
FROM transactions
WHERE stock_code REGEXP '^[0-9]{5}'
GROUP BY stock_code
"""


def risk_group(chance):
    if chance >= 0.7:
        return "High"
    if chance >= 0.4:
        return "Medium"
    return "Low"


def score_customers():
    customers = load_customers()
    X, y = split_columns(customers)

    # Split customers into 5 parts. Each part is scored by a model trained
    # on the other 4, so nobody is scored by a model that saw their answer.
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    model = make_models()["Logistic regression"]
    chance = cross_val_predict(model, X, y, cv=folds, method="predict_proba")[:, 1]

    customers["churn_risk"] = chance.round(3)
    customers["risk_group"] = [risk_group(c) for c in chance]
    customers["one_day_buyer"] = customers["avg_gap_days"].isna().map({True: "Yes", False: "No"})
    return customers.round({"total_spent": 2, "avg_gap_days": 1, "overdue_ratio": 2})


def main():
    OUTPUT.mkdir(exist_ok=True)
    with get_engine().connect() as conn:
        tables = {
            "customers": score_customers(),
            "monthly_sales": pd.read_sql(text(MONTHLY_SQL), conn).round(2),
            "product_cancellations": pd.read_sql(text(PRODUCTS_SQL), conn).round(2),
        }
    for name, table in tables.items():
        # utf-8-sig helps Excel and Power BI read special characters
        table.to_csv(OUTPUT / f"{name}.csv", index=False, encoding="utf-8-sig")
        print(f"{name}.csv: {len(table):,} rows")


if __name__ == "__main__":
    main()

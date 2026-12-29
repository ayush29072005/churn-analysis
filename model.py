"""Predict churn and compare two models with a simple 90-day rule."""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from sqlalchemy import text

from db import FOLDER, get_engine


def load_customers():
    query = (FOLDER / "churn_label.sql").read_text(encoding="utf-8")
    with get_engine().connect() as conn:
        customers = pd.read_sql(text(query), conn)
    # Above 1 means they have been silent longer than their usual gap
    customers["overdue_ratio"] = customers["days_since_last_purchase"] / customers["avg_gap_days"]
    return customers


def split_columns(data):
    # customer_id is only a name tag, and churned is the answer,
    # so neither may be used as an input
    return data.drop(columns=["customer_id", "churned"]).astype(float), data["churned"]


def log_positive(values):
    # Net spending can be slightly below zero after cancellations.
    # A log needs zero or more, so treat those as zero.
    return np.log1p(np.clip(values, 0, None))


def make_models():
    return {
        # log_positive shrinks huge values (a few customers spend far more than most),
        # SimpleImputer fills the missing gap of one-time buyers with the middle value,
        # StandardScaler puts all columns on the same scale
        "Logistic regression": make_pipeline(
            FunctionTransformer(log_positive, feature_names_out="one-to-one"),
            SimpleImputer(strategy="median"),
            StandardScaler(),
            LogisticRegression(),
        ),
        # min_samples_leaf stops the trees memorising single customers
        "Random forest": make_pipeline(
            SimpleImputer(strategy="median"),
            RandomForestClassifier(
                n_estimators=300, min_samples_leaf=20, random_state=42, n_jobs=2
            ),
        ),
    }


def score(actual, predicted, ranking):
    return {
        "precision": precision_score(actual, predicted),
        "recall": recall_score(actual, predicted),
        "accuracy": accuracy_score(actual, predicted),
        # AUC: how well it ranks churners above non-churners (0.5 = guessing)
        "auc": roc_auc_score(actual, ranking),
    }


def main():
    X, y = split_columns(load_customers())

    # Hide 25% of customers. The models never see them during training.
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=42
    )
    print(f"Training customers: {len(X_train):,} | Test customers: {len(X_test):,}")

    days = X_test["days_since_last_purchase"]
    results = {"90-day rule": score(y_test, (days > 90).astype(int), days)}

    models = make_models()
    for name, model in models.items():
        model.fit(X_train, y_train)
        chance = model.predict_proba(X_test)[:, 1]
        results[name] = score(y_test, (chance >= 0.5).astype(int), chance)

    print("\nResults on test customers:")
    print(pd.DataFrame(results).T.round(3))

    weights = models["Logistic regression"][-1].coef_[0]
    print("\nLogistic regression weights (+ raises churn risk, - lowers it):")
    print(pd.Series(weights, index=X.columns).round(2).sort_values())


if __name__ == "__main__":
    main()

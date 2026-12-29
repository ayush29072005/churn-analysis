"""Connection to MySQL. The password is read from the .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine

FOLDER = Path(__file__).parent
DB_NAME = "churn_db"

load_dotenv(FOLDER / ".env")


def get_engine(database=DB_NAME):
    password = os.getenv("DB_PASSWORD")
    if not password:
        raise SystemExit("Open the .env file and type your MySQL password after DB_PASSWORD=")
    return create_engine(URL.create(
        "mysql+pymysql",
        username=os.getenv("DB_USER", "root"),
        password=password,
        host="localhost",
        port=3306,
        database=database,
    ))

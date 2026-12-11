
import os
from pathlib import Path

import pg8000
from dotenv import load_dotenv

PROJECT_FOLDER = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_FOLDER / ".env"

load_dotenv(ENV_FILE, override=True)


def get_connection():

    db_user = os.getenv("DB_USER")
    db_password = os.getenv("DB_PASSWORD")

    print("ENV FILE FOUND:", ENV_FILE.exists())
    print("DATABASE USER:", repr(db_user))
    print("PASSWORD LOADED:", bool(db_password))

    if not db_user:
        raise ValueError("DB_USER is missing from the .env file")

    if not db_password:
        raise ValueError("DB_PASSWORD is missing from the .env file")

    return pg8000.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME"),
        user=db_user,
        password=db_password
    )

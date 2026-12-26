
from sqlalchemy import text
from src.db_connection import engine


def test_database_connection():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, "MySQL database connected successfully."

    except Exception as error:
        return False, str(error)


def run_query(query, params=None):
    with engine.connect() as connection:
        result = connection.execute(
            text(query),
            params or {}
        )
        return result.fetchall()

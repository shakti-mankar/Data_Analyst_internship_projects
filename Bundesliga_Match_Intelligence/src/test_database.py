
from sqlalchemy import text

from src.db_connection import engine


def check_database():

    with engine.connect() as connection:

        # Check existing leagues
        result = connection.execute(
            text("SELECT * FROM dim_league")
        )

        rows = result.fetchall()

        print("\nLEAGUE RECORDS:")

        for row in rows:
            print(row)

        # Check total tables
        result = connection.execute(
            text("SHOW TABLES")
        )

        print("\nDATABASE TABLES:")

        for row in result:
            print(row[0])


if __name__ == "__main__":
    check_database()

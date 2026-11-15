
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

# Load environment variables
load_dotenv()

# Read database configuration
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "bundesliga_intelligence")

# Build database URL safely
database_url = URL.create(
    drivername="mysql+mysqlconnector",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=DB_PORT,
    database=DB_NAME
)

# Create SQLAlchemy engine
engine = create_engine(
    database_url,
    pool_pre_ping=True,
    echo=False
)


def test_connection():

    try:
        with engine.connect() as connection:

            result = connection.execute(
                text("SELECT DATABASE(), VERSION()")
            )

            database, version = result.fetchone()

            print("MYSQL CONNECTION SUCCESSFUL!")
            print("Database:", database)
            print("MySQL Version:", version)

            return True

    except Exception as error:

        print("MYSQL CONNECTION FAILED!")
        print("Error:", error)

        return False


if __name__ == "__main__":
    test_connection()

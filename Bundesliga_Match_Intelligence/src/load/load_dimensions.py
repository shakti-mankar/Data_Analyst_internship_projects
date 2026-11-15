
import pandas as pd
from pathlib import Path
from sqlalchemy import text

from src.db_connection import engine

DATA_DIR = Path("data/processed")

teams = pd.read_csv(DATA_DIR / "teams_preview.csv")
venues = pd.read_csv(DATA_DIR / "venues_preview.csv")

# Convert pandas missing values to Python None
def clean_records(dataframe):
    dataframe = dataframe.astype(object)
    dataframe = dataframe.where(pd.notna(dataframe), None)
    return dataframe.to_dict(orient="records")


team_records = clean_records(teams)
venue_records = clean_records(venues)

with engine.begin() as connection:

    # 1. Insert leagues
    connection.execute(
        text("""
            INSERT INTO dim_league
                (league_shortcut, league_name, tier)
            VALUES
                ('bl1', 'Bundesliga', 1),
                ('bl2', '2. Bundesliga', 2)
            ON DUPLICATE KEY UPDATE
                league_name = VALUES(league_name),
                tier = VALUES(tier)
        """)
    )

    # 2. Insert or update teams
    if team_records:
        connection.execute(
            text("""
                INSERT INTO dim_team
                    (team_id, team_name, short_name, icon_url)
                VALUES
                    (:team_id, :team_name, :short_name, :icon_url)
                ON DUPLICATE KEY UPDATE
                    team_name = VALUES(team_name),
                    short_name = VALUES(short_name),
                    icon_url = VALUES(icon_url)
            """),
            team_records
        )

    # 3. Insert or update venues
    if venue_records:
        connection.execute(
            text("""
                INSERT INTO dim_venue
                    (venue_id, city, stadium)
                VALUES
                    (:venue_id, :city, :stadium)
                ON DUPLICATE KEY UPDATE
                    city = VALUES(city),
                    stadium = VALUES(stadium)
            """),
            venue_records
        )

    # 4. Verify inserted records
    for table in ["dim_league", "dim_team", "dim_venue"]:
        result = connection.execute(
            text(f"SELECT COUNT(*) FROM {table}")
        )
        print(f"{table}: {result.scalar()} records")


print("\nDimension tables loaded successfully!")

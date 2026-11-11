
import pandas as pd
from pathlib import Path
from sqlalchemy import text

from src.db_connection import engine

DATA_DIR = Path("data/processed")

matches = pd.read_csv(DATA_DIR / "matches_preview.csv")

# Convert pandas missing values into Python None
matches = matches.astype(object)
matches = matches.where(pd.notna(matches), None)

match_records = matches.to_dict(orient="records")

insert_query = text("""
    INSERT INTO fact_match (
        match_id,
        league_shortcut,
        season_start_year,
        matchday,
        kickoff_utc,
        home_team_id,
        away_team_id,
        home_goals_ht,
        away_goals_ht,
        home_goals_ft,
        away_goals_ft,
        is_finished,
        attendance,
        venue_id,
        last_update_utc
    )
    VALUES (
        :match_id,
        :league_shortcut,
        :season_start_year,
        :matchday,
        :kickoff_utc,
        :home_team_id,
        :away_team_id,
        :home_goals_ht,
        :away_goals_ht,
        :home_goals_ft,
        :away_goals_ft,
        :is_finished,
        :attendance,
        :venue_id,
        :last_update_utc
    )
    ON DUPLICATE KEY UPDATE
        matchday = VALUES(matchday),
        kickoff_utc = VALUES(kickoff_utc),
        home_goals_ht = VALUES(home_goals_ht),
        away_goals_ht = VALUES(away_goals_ht),
        home_goals_ft = VALUES(home_goals_ft),
        away_goals_ft = VALUES(away_goals_ft),
        is_finished = VALUES(is_finished),
        attendance = VALUES(attendance),
        venue_id = VALUES(venue_id),
        last_update_utc = VALUES(last_update_utc)
""")

with engine.begin() as connection:

    connection.execute(insert_query, match_records)

    result = connection.execute(
        text("""
            SELECT COUNT(*)
            FROM fact_match
            WHERE league_shortcut = 'bl1'
              AND season_start_year = 2024
        """)
    )

    print("Bundesliga 2024/25 matches in MySQL:", result.scalar())

print("\nMatch records loaded successfully!")


import pandas as pd
from pathlib import Path
from sqlalchemy import text, bindparam

from src.db_connection import engine

DATA_DIR = Path("data/processed")

goals = pd.read_csv(DATA_DIR / "goals_preview.csv")

# Convert missing values and numeric fields safely
integer_columns = [
    "goal_id",
    "match_id",
    "minute",
    "scorer_id",
    "score_home_after",
    "score_away_after"
]

records = []

for row in goals.to_dict(orient="records"):
    clean_row = {}

    for column, value in row.items():
        if pd.isna(value):
            clean_row[column] = None
        elif column in integer_columns:
            clean_row[column] = int(value)
        else:
            clean_row[column] = value

    records.append(clean_row)

# SQL query for inserting goals
insert_query = text("""
    INSERT INTO fact_goal (
        goal_id,
        match_id,
        minute,
        scorer_id,
        scorer_name,
        score_home_after,
        score_away_after,
        is_penalty,
        is_own_goal,
        is_overtime
    )
    VALUES (
        :goal_id,
        :match_id,
        :minute,
        :scorer_id,
        :scorer_name,
        :score_home_after,
        :score_away_after,
        :is_penalty,
        :is_own_goal,
        :is_overtime
    )
""")

# Get the match IDs represented in this file
match_ids = goals["match_id"].dropna().astype(int).unique().tolist()

with engine.begin() as connection:

    # Remove previous goal records for these matches.
    # This makes repeated runs safe.
    if match_ids:
        delete_query = text("""
            DELETE FROM fact_goal
            WHERE match_id IN :match_ids
        """).bindparams(bindparam("match_ids", expanding=True))

        connection.execute(
            delete_query,
            {"match_ids": match_ids}
        )

    # Insert the current goal records
    if records:
        connection.execute(insert_query, records)

    result = connection.execute(
        text("""
            SELECT COUNT(*)
            FROM fact_goal
            WHERE match_id IN :match_ids
        """).bindparams(bindparam("match_ids", expanding=True)),
        {"match_ids": match_ids}
    )

    print("Goals stored in MySQL:", result.scalar())

print("\nGoal records loaded successfully!")

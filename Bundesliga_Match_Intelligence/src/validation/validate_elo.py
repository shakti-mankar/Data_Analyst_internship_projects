
import pandas as pd
from sqlalchemy import text

from src.db_connection import engine


def validate_elo():

    query = """
        SELECT
            e.team_id,
            e.match_id,
            e.rating_before,
            e.rating_after,
            e.k_factor,
            m.kickoff_utc
        FROM elo_rating e
        JOIN fact_match m
            ON e.match_id = m.match_id
        ORDER BY e.team_id, m.kickoff_utc, e.match_id
    """

    with engine.connect() as connection:
        df = pd.read_sql(text(query), connection)

    if df.empty:
        print("No Elo records found.")
        return

    # Check 1: Every match should have two Elo records
    records_per_match = df.groupby("match_id").size()
    invalid_matches = records_per_match[records_per_match != 2]

    # Check 2: Missing ratings
    missing_ratings = df[
        df[["rating_before", "rating_after", "k_factor"]]
        .isnull()
        .any(axis=1)
    ]

    # Check 3: Rating continuity for each team
    continuity_errors = 0

    for team_id, team_data in df.groupby("team_id"):

        team_data = team_data.sort_values(
            ["kickoff_utc", "match_id"]
        ).reset_index(drop=True)

        for i in range(1, len(team_data)):

            previous_rating = team_data.loc[i - 1, "rating_after"]
            current_rating = team_data.loc[i, "rating_before"]

            if abs(previous_rating - current_rating) > 0.01:
                continuity_errors += 1

    print("\n========== ELO VALIDATION ==========")

    print("Total Elo records:", len(df))
    print("Unique matches:", df["match_id"].nunique())

    print("Matches without exactly two records:", len(invalid_matches))
    print("Records with missing ratings:", len(missing_ratings))
    print("Rating continuity errors:", continuity_errors)

    if (
        len(invalid_matches) == 0
        and len(missing_ratings) == 0
        and continuity_errors == 0
    ):
        print("\nELO VALIDATION PASSED")
    else:
        print("\nELO VALIDATION NEEDS INVESTIGATION")


if __name__ == "__main__":
    validate_elo()

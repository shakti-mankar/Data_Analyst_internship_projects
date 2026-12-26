
# import pandas as pd
# from sqlalchemy import text

# from src.db_connection import engine


# # Initial model parameters (provisional)
# INITIAL_RATING = 1500
# K_FACTOR = 20
# HOME_ADVANTAGE = 60


# def expected_score(rating_a, rating_b):
#     """Calculate expected result for team A."""
#     return 1 / (1 + 10 ** ((rating_b - rating_a) / 400))


# def goal_difference_multiplier(goal_difference):
#     """Give more rating weight to bigger victories."""
#     if goal_difference <= 1:
#         return 1

#     return (11 + goal_difference) / 8


# def get_matches():
#     """Fetch completed matches in chronological order."""

#     query = """
#         SELECT
#             match_id,
#             league_shortcut,
#             season_start_year,
#             kickoff_utc,
#             home_team_id,
#             away_team_id,
#             home_goals_ft,
#             away_goals_ft
#         FROM fact_match
#         WHERE home_goals_ft IS NOT NULL
#           AND away_goals_ft IS NOT NULL
#         ORDER BY kickoff_utc, match_id
#     """

#     with engine.connect() as connection:
#         matches = pd.read_sql(text(query), connection)

#     return matches


# def calculate_elo():
#     matches = get_matches()

#     if matches.empty:
#         print("No completed matches found.")
#         return

#     ratings = {}
#     elo_records = []

#     for _, match in matches.iterrows():

#         home_id = int(match["home_team_id"])
#         away_id = int(match["away_team_id"])

#         home_goals = int(match["home_goals_ft"])
#         away_goals = int(match["away_goals_ft"])

#         # New teams start at 1500
#         home_rating = ratings.get(home_id, INITIAL_RATING)
#         away_rating = ratings.get(away_id, INITIAL_RATING)

#         # Add home advantage before calculating expectations
#         expected_home = expected_score(
#             home_rating + HOME_ADVANTAGE,
#             away_rating
#         )

#         expected_away = 1 - expected_home

#         # Actual match result
#         if home_goals > away_goals:
#             actual_home = 1
#             actual_away = 0

#         elif home_goals < away_goals:
#             actual_home = 0
#             actual_away = 1

#         else:
#             actual_home = 0.5
#             actual_away = 0.5

#         # Goal difference multiplier
#         goal_difference = abs(home_goals - away_goals)
#         multiplier = goal_difference_multiplier(goal_difference)

#         # Calculate new ratings
#         home_new = (
#             home_rating
#             + K_FACTOR * multiplier * (actual_home - expected_home)
#         )

#         away_new = (
#             away_rating
#             + K_FACTOR * multiplier * (actual_away - expected_away)
#         )

#         # Save ratings for both teams
#         elo_records.append({
#             "team_id": home_id,
#             "match_id": int(match["match_id"]),
#             "rating_before": home_rating,
#             "rating_after": home_new,
#             "k_factor": K_FACTOR
#         })

#         elo_records.append({
#             "team_id": away_id,
#             "match_id": int(match["match_id"]),
#             "rating_before": away_rating,
#             "rating_after": away_new,
#             "k_factor": K_FACTOR
#         })

#         # Update ratings for the next match
#         ratings[home_id] = home_new
#         ratings[away_id] = away_new

#     # Replace previous Elo calculations
#     with engine.begin() as connection:
#         connection.execute(text("DELETE FROM elo_rating"))

#         connection.execute(
#             text("""
#                 INSERT INTO elo_rating
#                 (team_id, match_id, rating_before, rating_after, k_factor)
#                 VALUES
#                 (:team_id, :match_id, :rating_before,
#                  :rating_after, :k_factor)
#             """),
#             elo_records
#         )

#     print("Elo calculation completed!")
#     print(f"Matches processed: {len(matches)}")
#     print(f"Rating records inserted: {len(elo_records)}")
#     print(f"Teams rated: {len(ratings)}")


# if __name__ == "__main__":
#     calculate_elo()



import json
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from src.db_connection import engine


PARAMETER_FILE = Path("data/processed/elo_parameters.json")


def load_parameters():

    if not PARAMETER_FILE.exists():
        raise FileNotFoundError(
            "Run the Elo tuning script first."
        )

    with open(PARAMETER_FILE, "r") as file:
        params = json.load(file)

    return params


def expected_score(rating_a, rating_b):

    return 1 / (
        1 + 10 ** ((rating_b - rating_a) / 400)
    )


def goal_difference_multiplier(goal_difference):

    if goal_difference <= 1:
        return 1

    return (11 + goal_difference) / 8


def get_matches():

    query = """
        SELECT
            match_id,
            kickoff_utc,
            home_team_id,
            away_team_id,
            home_goals_ft,
            away_goals_ft
        FROM fact_match
        WHERE home_goals_ft IS NOT NULL
          AND away_goals_ft IS NOT NULL
        ORDER BY kickoff_utc, match_id
    """

    with engine.connect() as connection:
        return pd.read_sql(text(query), connection)


def calculate_elo():

    params = load_parameters()

    initial_rating = params["initial_rating"]
    k_factor = params["k_factor"]
    home_advantage = params["home_advantage"]

    matches = get_matches()

    if matches.empty:
        print("No completed matches found.")
        return

    ratings = {}
    records = []

    for match in matches.itertuples(index=False):

        home_id = int(match.home_team_id)
        away_id = int(match.away_team_id)

        home_goals = int(match.home_goals_ft)
        away_goals = int(match.away_goals_ft)

        home_rating = ratings.get(home_id, initial_rating)
        away_rating = ratings.get(away_id, initial_rating)

        expected_home = expected_score(
            home_rating + home_advantage,
            away_rating
        )

        expected_away = 1 - expected_home

        if home_goals > away_goals:
            actual_home = 1
            actual_away = 0

        elif home_goals < away_goals:
            actual_home = 0
            actual_away = 1

        else:
            actual_home = 0.5
            actual_away = 0.5

        multiplier = goal_difference_multiplier(
            abs(home_goals - away_goals)
        )

        home_new = (
            home_rating
            + k_factor * multiplier
            * (actual_home - expected_home)
        )

        away_new = (
            away_rating
            + k_factor * multiplier
            * (actual_away - expected_away)
        )

        records.append({
            "team_id": home_id,
            "match_id": int(match.match_id),
            "rating_before": home_rating,
            "rating_after": home_new,
            "k_factor": k_factor
        })

        records.append({
            "team_id": away_id,
            "match_id": int(match.match_id),
            "rating_before": away_rating,
            "rating_after": away_new,
            "k_factor": k_factor
        })

        ratings[home_id] = home_new
        ratings[away_id] = away_new

    with engine.begin() as connection:

        connection.execute(
            text("DELETE FROM elo_rating")
        )

        connection.execute(
            text("""
                INSERT INTO elo_rating (
                    team_id,
                    match_id,
                    rating_before,
                    rating_after,
                    k_factor
                )
                VALUES (
                    :team_id,
                    :match_id,
                    :rating_before,
                    :rating_after,
                    :k_factor
                )
            """),
            records
        )

    print("\n========== TUNED ELO MODEL ==========")
    print("Matches processed:", len(matches))
    print("Elo records inserted:", len(records))
    print("Teams rated:", len(ratings))
    print("K-factor:", k_factor)
    print("Home advantage:", home_advantage)
    print("Initial rating:", initial_rating)


if __name__ == "__main__":
    calculate_elo()

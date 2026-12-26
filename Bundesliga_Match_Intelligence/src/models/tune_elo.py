
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import text

from src.db_connection import engine


INITIAL_RATING = 1500

# Values to test
K_FACTORS = [10, 15, 20, 25, 30, 35, 40]
HOME_BONUSES = [0, 20, 40, 60, 80, 100, 120]


def get_training_matches():

    query = """
        SELECT
            match_id,
            league_shortcut,
            season_start_year,
            kickoff_utc,
            home_team_id,
            away_team_id,
            home_goals_ft,
            away_goals_ft
        FROM fact_match
        WHERE season_start_year BETWEEN 2010 AND 2018
          AND home_goals_ft IS NOT NULL
          AND away_goals_ft IS NOT NULL
        ORDER BY kickoff_utc, match_id
    """

    with engine.connect() as connection:
        df = pd.read_sql(text(query), connection)

    return df


def goal_difference_multiplier(goal_difference):

    if goal_difference <= 1:
        return 1

    return (11 + goal_difference) / 8


def evaluate_parameters(matches, k_factor, home_bonus):

    ratings = {}
    squared_errors = []

    for match in matches.itertuples(index=False):

        home_id = int(match.home_team_id)
        away_id = int(match.away_team_id)

        home_goals = int(match.home_goals_ft)
        away_goals = int(match.away_goals_ft)

        home_rating = ratings.get(home_id, INITIAL_RATING)
        away_rating = ratings.get(away_id, INITIAL_RATING)

        # Expected home result
        expected_home = 1 / (
            1 + 10 ** (
                (away_rating - (home_rating + home_bonus)) / 400
            )
        )

        # Actual home result
        if home_goals > away_goals:
            actual_home = 1.0
        elif home_goals == away_goals:
            actual_home = 0.5
        else:
            actual_home = 0.0

        # Prediction error
        squared_errors.append(
            (actual_home - expected_home) ** 2
        )

        # Update ratings after the prediction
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
            * ((1 - actual_home) - (1 - expected_home))
        )

        ratings[home_id] = home_new
        ratings[away_id] = away_new

    return float(np.mean(squared_errors))


def main():

    matches = get_training_matches()

    if matches.empty:
        print("No training matches found.")
        return

    print("Training matches:", len(matches))
    print("Training seasons: 2010–2018")
    print("\nTesting parameter combinations...\n")

    results = []

    for k in K_FACTORS:
        for home_bonus in HOME_BONUSES:

            error = evaluate_parameters(
                matches,
                k,
                home_bonus
            )

            results.append({
                "k_factor": k,
                "home_advantage": home_bonus,
                "training_error": error
            })

            print(
                f"K={k}, Home Bonus={home_bonus}, "
                f"Error={error:.6f}"
            )

    results.sort(key=lambda x: x["training_error"])

    best = results[0]

    print("\n========== BEST PARAMETERS ==========")
    print("Best K-factor:", best["k_factor"])
    print("Best Home Advantage:", best["home_advantage"])
    print("Training Error:", round(best["training_error"], 6))

    output_dir = Path("data/processed")
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "elo_parameters.json"

    with open(output_file, "w") as file:
        json.dump({
            "initial_rating": INITIAL_RATING,
            "k_factor": best["k_factor"],
            "home_advantage": best["home_advantage"],
            "training_seasons": "2010-2018",
            "training_error": best["training_error"]
        }, file, indent=4)

    print("\nParameters saved to:", output_file)


if __name__ == "__main__":
    main()

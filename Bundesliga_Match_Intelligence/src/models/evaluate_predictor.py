
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import brier_score_loss
from sqlalchemy import text

from src.db_connection import engine


PARAMS_PATH = Path("data/processed/prediction_parameters.json")
OUTPUT_DIR = Path("data/processed")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def load_parameters():
    with open(PARAMS_PATH, "r") as file:
        return json.load(file)


def load_matches():
    query = """
        SELECT
            fm.match_id,
            fm.league_shortcut,
            fm.season_start_year,
            fm.home_team_id,
            fm.away_team_id,
            fm.home_goals_ft,
            fm.away_goals_ft,
            eh.rating_before AS home_elo,
            ea.rating_before AS away_elo
        FROM fact_match fm
        JOIN elo_rating eh
            ON fm.match_id = eh.match_id
            AND fm.home_team_id = eh.team_id
        JOIN elo_rating ea
            ON fm.match_id = ea.match_id
            AND fm.away_team_id = ea.team_id
        WHERE fm.home_goals_ft IS NOT NULL
          AND fm.away_goals_ft IS NOT NULL
        ORDER BY fm.kickoff_utc, fm.match_id
    """

    with engine.connect() as connection:
        return pd.read_sql(text(query), connection)


def predict_probabilities(home_elo, away_elo, home_adjustment, draw_parameter):
    difference = home_elo - away_elo + home_adjustment

    expected_home = 1 / (1 + 10 ** (-difference / 400))

    draw_probability = draw_parameter * np.exp(
        -abs(difference) / 500
    )

    remaining_probability = 1 - draw_probability

    home_probability = remaining_probability * expected_home
    away_probability = remaining_probability * (1 - expected_home)

    probabilities = np.array([
        home_probability,
        draw_probability,
        away_probability
    ])

    return probabilities / probabilities.sum()


def calculate_brier(actual, probabilities):
    actual_one_hot = np.eye(3)[actual]

    return np.mean(
        np.sum((probabilities - actual_one_hot) ** 2, axis=1)
    )


def calibration_table(df):
    rows = []

    for outcome in ["home", "draw", "away"]:
        probability_column = f"p_{outcome}"

        temporary = df[
            ["actual_result", probability_column]
        ].copy()

        temporary["bucket"] = pd.cut(
            temporary[probability_column],
            bins=np.linspace(0, 1, 11),
            include_lowest=True
        )

        for bucket, group in temporary.groupby(
            "bucket", observed=False
        ):
            if len(group) == 0:
                continue

            actual_frequency = (
                group["actual_result"] == outcome
            ).mean()

            rows.append({
                "outcome": outcome,
                "probability_bucket": str(bucket),
                "matches": len(group),
                "average_predicted_probability":
                    group[probability_column].mean(),
                "actual_frequency": actual_frequency
            })

    return pd.DataFrame(rows)


def main():
    parameters = load_parameters()
    matches = load_matches()

    matches = matches.dropna(
        subset=["home_elo", "away_elo"]
    ).copy()

    matches["actual_result"] = np.select(
        [
            matches["home_goals_ft"] > matches["away_goals_ft"],
            matches["home_goals_ft"] == matches["away_goals_ft"]
        ],
        [0, 1],
        default=2
    )

    matches["split"] = np.where(
        matches["season_start_year"].between(2010, 2018),
        "train",
        np.where(
            matches["season_start_year"].between(2019, 2025),
            "test",
            "exclude"
        )
    )

    matches = matches[matches["split"] != "exclude"].copy()

    probabilities = np.vstack([
        predict_probabilities(
            row.home_elo,
            row.away_elo,
            parameters["home_adjustment"],
            parameters["draw_parameter"]
        )
        for row in matches.itertuples()
    ])

    matches["p_home"] = probabilities[:, 0]
    matches["p_draw"] = probabilities[:, 1]
    matches["p_away"] = probabilities[:, 2]

    # Historical outcome rates from training seasons only.
    train = matches[matches["split"] == "train"]
    test = matches[matches["split"] == "test"]

    baseline_probabilities = np.array([
        (train["actual_result"] == 0).mean(),
        (train["actual_result"] == 1).mean(),
        (train["actual_result"] == 2).mean()
    ])

    model_probabilities = test[
        ["p_home", "p_draw", "p_away"]
    ].to_numpy()

    baseline_matrix = np.tile(
        baseline_probabilities,
        (len(test), 1)
    )

    model_score = calculate_brier(
        test["actual_result"].to_numpy(),
        model_probabilities
    )

    baseline_score = calculate_brier(
        test["actual_result"].to_numpy(),
        baseline_matrix
    )

    print("\n========== TEST RESULTS ==========")
    print("Training matches:", len(train))
    print("Testing matches:", len(test))
    print("Model Brier score:", round(model_score, 5))
    print("Baseline Brier score:", round(baseline_score, 5))

    if model_score < baseline_score:
        print("Result: Elo model performs better than baseline.")
    else:
        print("Result: Baseline performs better or equally well.")

    # Save test predictions.
    test.to_csv(
        OUTPUT_DIR / "test_predictions.csv",
        index=False
    )

    # Build and save calibration table.
    calibration = calibration_table(test)

    calibration.to_csv(
        OUTPUT_DIR / "calibration_table.csv",
        index=False
    )

    print("\nCalibration table:")
    print(calibration.to_string(index=False))

    print("\nSaved:")
    print("- data/processed/test_predictions.csv")
    print("- data/processed/calibration_table.csv")


if __name__ == "__main__":
    main()

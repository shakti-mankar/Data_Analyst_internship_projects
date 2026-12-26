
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






# import pandas as pd
# from sqlalchemy import text

# from src.db_connection import engine
# from pathlib import Path


# PREDICTIONS_FILE = Path(
#     "data/processed/all_match_predictions.csv"
# )

# MODEL_NAME = "Elo Match Predictor"

# TRAIN_START = 2010
# TRAIN_END = 2018

# TEST_START = 2019
# TEST_END = 2025


# def calculate_brier_score(df):

#     actual = df["actual_result"].str.lower()

#     actual_home = (actual == "home").astype(int)
#     actual_draw = (actual == "draw").astype(int)
#     actual_away = (actual == "away").astype(int)

#     score = (
#         (df["p_home"] - actual_home) ** 2
#         + (df["p_draw"] - actual_draw) ** 2
#         + (df["p_away"] - actual_away) ** 2
#     )

#     return score.mean()


# def calculate_baseline_brier(df):

#     actual = df["actual_result"].str.lower()

#     actual_home = (actual == "home").astype(int)
#     actual_draw = (actual == "draw").astype(int)
#     actual_away = (actual == "away").astype(int)

#     score = (
#         (1 / 3 - actual_home) ** 2
#         + (1 / 3 - actual_draw) ** 2
#         + (1 / 3 - actual_away) ** 2
#     )

#     return score.mean()


# def main():

#     print("Loading match predictions...")

#     if not PREDICTIONS_FILE.exists():
#         raise FileNotFoundError(
#             f"File not found: {PREDICTIONS_FILE}"
#         )

#     df = pd.read_csv(PREDICTIONS_FILE)

#     required_columns = [
#         "p_home",
#         "p_draw",
#         "p_away",
#         "actual_result",
#         "season_start_year"
#     ]

#     missing = [
#         column for column in required_columns
#         if column not in df.columns
#     ]

#     if missing:
#         raise ValueError(
#             f"Missing columns: {missing}\n"
#             f"Available columns: {list(df.columns)}"
#         )

#     df["season_start_year"] = pd.to_numeric(
#         df["season_start_year"],
#         errors="coerce"
#     )

#     for column in ["p_home", "p_draw", "p_away"]:
#         df[column] = pd.to_numeric(
#             df[column],
#             errors="coerce"
#         )

#     df["actual_result"] = (
#         df["actual_result"].astype(str).str.lower()
#     )

#     df = df.dropna(
#         subset=required_columns
#     ).copy()

#     df = df[
#         df["actual_result"].isin(["home", "draw", "away"])
#     ]

#     df = df[
#         (df["season_start_year"] >= TEST_START)
#         & (df["season_start_year"] <= TEST_END)
#     ].copy()

#     if df.empty:
#         raise ValueError(
#             "No valid test predictions found for 2019–2025."
#         )

#     if (
#         (df[["p_home", "p_draw", "p_away"]] < 0).any().any()
#         or (df[["p_home", "p_draw", "p_away"]] > 1).any().any()
#     ):
#         raise ValueError(
#             "Prediction probabilities must be between 0 and 1."
#         )

#     probability_sum = df[
#         ["p_home", "p_draw", "p_away"]
#     ].sum(axis=1)

#     if not ((probability_sum - 1).abs() < 0.01).all():
#         raise ValueError(
#             "Prediction probabilities do not sum to approximately 1."
#         )

#     print(f"Test matches: {len(df)}")

#     # Calculate model scores

#     brier_score = calculate_brier_score(df)

#     baseline_score = calculate_baseline_brier(df)

#     # Calculate predicted outcome

#     df["predicted_result"] = (
#         df[["p_home", "p_draw", "p_away"]]
#         .idxmax(axis=1)
#         .map({
#             "p_home": "home",
#             "p_draw": "draw",
#             "p_away": "away"
#         })
#     )

#     home_df = df[df["actual_result"] == "home"]
#     draw_df = df[df["actual_result"] == "draw"]
#     away_df = df[df["actual_result"] == "away"]

#     home_accuracy = (
#         (home_df["predicted_result"] == "home").mean()
#         if not home_df.empty else None
#     )

#     draw_accuracy = (
#         (draw_df["predicted_result"] == "draw").mean()
#         if not draw_df.empty else None
#     )

#     away_accuracy = (
#         (away_df["predicted_result"] == "away").mean()
#         if not away_df.empty else None
#     )

#     print("\n========== MODEL REPORT ==========")

#     print("Model:", MODEL_NAME)
#     print("Training period:", TRAIN_START, "-", TRAIN_END)
#     print("Testing period:", TEST_START, "-", TEST_END)
#     print("Test matches:", len(df))
#     print(f"Brier Score: {brier_score:.6f}")
#     print(f"Baseline Brier Score: {baseline_score:.6f}")

#     print("Home accuracy:", home_accuracy)
#     print("Draw accuracy:", draw_accuracy)
#     print("Away accuracy:", away_accuracy)

#     if brier_score < baseline_score:
#         print("Result: Model beats the uniform baseline.")
#     else:
#         print("Result: Model does not beat the uniform baseline.")

#     print("==================================")

#     # Save metrics to MySQL

#     insert_query = text("""
#         INSERT INTO model_evaluation (
#             model_name,
#             train_start_year,
#             train_end_year,
#             test_start_year,
#             test_end_year,
#             test_brier_score,
#             baseline_brier_score,
#             home_accuracy,
#             draw_accuracy,
#             away_accuracy,
#             total_test_matches
#         )
#         VALUES (
#             :model_name,
#             :train_start_year,
#             :train_end_year,
#             :test_start_year,
#             :test_end_year,
#             :test_brier_score,
#             :baseline_brier_score,
#             :home_accuracy,
#             :draw_accuracy,
#             :away_accuracy,
#             :total_test_matches
#         )
#     """)

#     parameters = {
#         "model_name": MODEL_NAME,
#         "train_start_year": TRAIN_START,
#         "train_end_year": TRAIN_END,
#         "test_start_year": TEST_START,
#         "test_end_year": TEST_END,
#         "test_brier_score": float(brier_score),
#         "baseline_brier_score": float(baseline_score),
#         "home_accuracy": (
#             float(home_accuracy)
#             if home_accuracy is not None else None
#         ),
#         "draw_accuracy": (
#             float(draw_accuracy)
#             if draw_accuracy is not None else None
#         ),
#         "away_accuracy": (
#             float(away_accuracy)
#             if away_accuracy is not None else None
#         ),
#         "total_test_matches": len(df)
#     }

#     with engine.begin() as connection:
#         connection.execute(insert_query, parameters)

#     print("\nModel evaluation saved successfully to MySQL!")


# if __name__ == "__main__":
#     main()

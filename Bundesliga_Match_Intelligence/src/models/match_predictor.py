
# import numpy as np
# import pandas as pd

# from scipy.optimize import minimize
# from sqlalchemy import text

# from src.db_connection import engine


# def get_matches():

#     query = """
#         SELECT
#             m.match_id,
#             m.season_start_year,
#             m.home_team_id,
#             m.away_team_id,
#             m.home_goals_ft,
#             m.away_goals_ft,
#             eh.rating_before AS home_elo,
#             ea.rating_before AS away_elo
#         FROM fact_match m
#         JOIN elo_rating eh
#             ON m.match_id = eh.match_id
#            AND m.home_team_id = eh.team_id
#         JOIN elo_rating ea
#             ON m.match_id = ea.match_id
#            AND m.away_team_id = ea.team_id
#         WHERE m.home_goals_ft IS NOT NULL
#           AND m.away_goals_ft IS NOT NULL
#         ORDER BY m.kickoff_utc, m.match_id
#     """

#     with engine.connect() as connection:
#         return pd.read_sql(text(query), connection)


# def predict_probabilities(home_elo, away_elo, params):

#     # Elo difference with home advantage
#     difference = home_elo - away_elo + params[0]

#     # Expected score, not yet a three-outcome probability
#     expected_home = 1 / (
#         1 + 10 ** (-difference / 400)
#     )

#     # Convert expected score into win/draw/loss probabilities
#     draw_probability = (
#         params[1] * np.exp(-abs(difference) / 500)
#     )

#     home_probability = (
#         expected_home - draw_probability / 2
#     )

#     away_probability = (
#         1 - expected_home - draw_probability / 2
#     )

#     probabilities = np.array([
#         home_probability,
#         draw_probability,
#         away_probability
#     ])

#     probabilities = np.clip(probabilities, 0.001, None)

#     return probabilities / probabilities.sum()


# def objective(params, df):

#     errors = []

#     for row in df.itertuples(index=False):

#         probabilities = predict_probabilities(
#             row.home_elo,
#             row.away_elo,
#             params
#         )

#         if row.home_goals_ft > row.away_goals_ft:
#             actual = 0
#         elif row.home_goals_ft == row.away_goals_ft:
#             actual = 1
#         else:
#             actual = 2

#         one_hot = np.zeros(3)
#         one_hot[actual] = 1

#         errors.append(
#             np.sum((probabilities - one_hot) ** 2)
#         )

#     return np.mean(errors)


# def main():

#     df = get_matches()

#     # Train only on 2010–2018
#     train = df[
#         df["season_start_year"].between(2010, 2018)
#     ]

#     # Test only on 2019–2025
#     test = df[
#         df["season_start_year"].between(2019, 2025)
#     ]

#     if train.empty or test.empty:
#         print("Training or testing data is missing.")
#         return

#     result = minimize(
#         objective,
#         x0=[60, 0.25],
#         args=(train,),
#         method="Nelder-Mead",
#         bounds=[(0, 150), (0.01, 0.50)]
#     )

#     best_params = result.x
#     params = result.x

#     print("\nBest prediction parameters:")
#     print("Home adjustment:", round(best_params[0], 3))
#     print("Draw parameter:", round(best_params[1], 3))

#     print("\nTraining Brier Score:",
#           round(objective(best_params, train), 5))

#     print("Testing Brier Score:",
#           round(objective(best_params, test), 5))

#     print("Training matches:", len(train))
#     print("Testing matches:", len(test))


# if __name__ == "__main__":
#     main()



import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sqlalchemy import text

from src.db_connection import engine


ELO_PARAMS_PATH = Path("data/processed/elo_parameters.json")
OUTPUT_PATH = Path("data/processed/prediction_parameters.json")


def load_elo_parameters():
    """Load the K-factor and home bonus fitted on training seasons."""
    if not ELO_PARAMS_PATH.exists():
        raise FileNotFoundError(
            f"Elo parameters not found: {ELO_PARAMS_PATH}. "
            "Run src.models.tune_elo first."
        )

    with open(ELO_PARAMS_PATH, "r") as file:
        return json.load(file)


def load_match_data():
    """Load completed matches and each team's pre-match Elo rating."""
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
        df = pd.read_sql(text(query), connection)

    if df.empty:
        raise ValueError("No completed matches with Elo ratings were found.")

    df = df.dropna(
        subset=["home_elo", "away_elo"]
    ).copy()

    return df


def predict_probabilities(
    home_elo,
    away_elo,
    home_bonus,
    draw_parameter
):
    """
    Convert pre-match Elo ratings into home, draw and away probabilities.

    Outcome order:
    0 = Home win
    1 = Draw
    2 = Away win
    """
    difference = home_elo - away_elo + home_bonus

    expected_home = 1 / (
        1 + 10 ** (-difference / 400)
    )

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


def brier_score(actual_results, predicted_probabilities):
    """Calculate the multiclass Brier score."""
    actual_one_hot = np.eye(3)[actual_results]

    return np.mean(
        np.sum(
            (predicted_probabilities - actual_one_hot) ** 2,
            axis=1
        )
    )


def objective_function(parameters, train_data, home_bonus):
    """Minimize Brier score using training seasons only."""
    draw_parameter = parameters[0]

    probabilities = np.vstack([
        predict_probabilities(
            row.home_elo,
            row.away_elo,
            home_bonus,
            draw_parameter
        )
        for row in train_data.itertuples()
    ])

    return brier_score(
        train_data["actual_result"].to_numpy(),
        probabilities
    )


def main():
    print("Loading Elo parameters...")

    elo_parameters = load_elo_parameters()

    # The tuned home bonus is fixed.
    # Do not optimize it again in this prediction stage.
    home_bonus = float(elo_parameters["home_advantage"])

    print("Home advantage:", home_bonus)

    print("\nLoading match data...")

    df = load_match_data()

    # Actual result:
    # 0 = Home win
    # 1 = Draw
    # 2 = Away win
    df["actual_result"] = np.select(
        [
            df["home_goals_ft"] > df["away_goals_ft"],
            df["home_goals_ft"] == df["away_goals_ft"]
        ],
        [0, 1],
        default=2
    )

    # Strict time-based train/test split.
    train = df[
        df["season_start_year"].between(2010, 2018)
    ].copy()

    test = df[
        df["season_start_year"].between(2019, 2025)
    ].copy()

    if train.empty or test.empty:
        raise ValueError(
            "Training or testing data is empty. "
            "Check the available seasons in fact_match."
        )

    print("Training matches:", len(train))
    print("Testing matches:", len(test))

    print("\nOptimizing draw probability on training data...")

    result = minimize(
        objective_function,
        x0=[0.20],
        args=(train, home_bonus),
        method="Nelder-Mead",
        bounds=[(0.01, 0.50)]
    )

    if not result.success:
        print("Warning: optimizer did not report full convergence.")
        print("Optimizer message:", result.message)

    best_draw_parameter = float(
        np.clip(result.x[0], 0.01, 0.50)
    )

    print("Best draw parameter:", round(best_draw_parameter, 5))
    print("Training Brier score:", round(float(result.fun), 5))

    # Save the calibrated prediction parameters.
    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    saved_parameters = {
        "home_adjustment": home_bonus,
        "draw_parameter": best_draw_parameter,
        "training_start_season": 2010,
        "training_end_season": 2018,
        "test_start_season": 2019,
        "test_end_season": 2025
    }

    with open(OUTPUT_PATH, "w") as file:
        json.dump(
            saved_parameters,
            file,
            indent=4
        )

    print("\nPrediction parameters saved:")
    print(OUTPUT_PATH)

    # Generate predictions for all available matches.
    all_probabilities = np.vstack([
        predict_probabilities(
            row.home_elo,
            row.away_elo,
            home_bonus,
            best_draw_parameter
        )
        for row in df.itertuples()
    ])

    df["p_home"] = all_probabilities[:, 0]
    df["p_draw"] = all_probabilities[:, 1]
    df["p_away"] = all_probabilities[:, 2]

    train_predictions = df[
        df["season_start_year"].between(2010, 2018)
    ]

    test_predictions = df[
        df["season_start_year"].between(2019, 2025)
    ]

    train_score = brier_score(
        train_predictions["actual_result"].to_numpy(),
        train_predictions[
            ["p_home", "p_draw", "p_away"]
        ].to_numpy()
    )

    test_score = brier_score(
        test_predictions["actual_result"].to_numpy(),
        test_predictions[
            ["p_home", "p_draw", "p_away"]
        ].to_numpy()
    )

    print("\n========== MODEL RESULTS ==========")
    print("Training Brier score:", round(train_score, 5))
    print("Testing Brier score:", round(test_score, 5))

    print("\nSample test predictions:")

    print(
        test_predictions[
            [
                "league_shortcut",
                "season_start_year",
                "home_team_id",
                "away_team_id",
                "p_home",
                "p_draw",
                "p_away",
                "actual_result"
            ]
        ].head(10).to_string(index=False)
    )

    # Save predictions for later evaluation and dashboard use.
    prediction_output = Path(
        "data/processed/all_match_predictions.csv"
    )

    df.to_csv(
        prediction_output,
        index=False
    )

    print("\nPredictions saved:")
    print(prediction_output)


if __name__ == "__main__":
    main()

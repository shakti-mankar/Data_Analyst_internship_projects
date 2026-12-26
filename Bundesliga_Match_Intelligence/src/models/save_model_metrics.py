
import pandas as pd
from sqlalchemy import text

from src.db_connection import engine

PREDICTIONS_FILE = "data/processed/test_predictions.csv"


def main():

    df = pd.read_csv(PREDICTIONS_FILE)

    if df.empty:
        raise ValueError("Test predictions file is empty.")

    actual = df["actual_result"].astype(int)

    probabilities = df[
        ["p_home", "p_draw", "p_away"]
    ].to_numpy()

    actual_one_hot = pd.get_dummies(actual).reindex(
        columns=[0, 1, 2],
        fill_value=0
    ).to_numpy()

    model_brier = (
        ((probabilities - actual_one_hot) ** 2)
        .sum(axis=1)
        .mean()
    )

    # Training-period outcome proportions as baseline
    # are not stored in test_predictions.csv.
    # Use a uniform baseline for this separate report.

    baseline_probabilities = [1 / 3, 1 / 3, 1 / 3]

    baseline_matrix = [
        baseline_probabilities
    ] * len(df)

    baseline_brier = (
        ((baseline_matrix - actual_one_hot) ** 2)
        .sum(axis=1)
        .mean()
    )

    predicted = probabilities.argmax(axis=1)

    home_accuracy = (
        (predicted[actual == 0] == 0).mean()
        if (actual == 0).any() else None
    )

    draw_accuracy = (
        (predicted[actual == 1] == 1).mean()
        if (actual == 1).any() else None
    )

    away_accuracy = (
        (predicted[actual == 2] == 2).mean()
        if (actual == 2).any() else None
    )

    query = text("""
        INSERT INTO model_evaluation (
            model_name,
            train_start_year,
            train_end_year,
            test_start_year,
            test_end_year,
            test_brier_score,
            baseline_brier_score,
            home_accuracy,
            draw_accuracy,
            away_accuracy,
            total_test_matches
        )
        VALUES (
            :model_name, 2010, 2018, 2019, 2025,
            :model_brier, :baseline_brier,
            :home_accuracy, :draw_accuracy,
            :away_accuracy, :total_matches
        )
    """)

    with engine.begin() as connection:
        connection.execute(query, {
            "model_name": "Elo Match Predictor",
            "model_brier": float(model_brier),
            "baseline_brier": float(baseline_brier),
            "home_accuracy": home_accuracy,
            "draw_accuracy": draw_accuracy,
            "away_accuracy": away_accuracy,
            "total_matches": len(df)
        })

    print("Model evaluation saved successfully.")
    print("Model Brier:", round(model_brier, 5))
    print("Uniform baseline Brier:", round(baseline_brier, 5))
    print("Test matches:", len(df))


if __name__ == "__main__":
    main()

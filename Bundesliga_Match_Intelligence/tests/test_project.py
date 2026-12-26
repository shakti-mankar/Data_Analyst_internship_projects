
import numpy as np
import pandas as pd
import pytest

from src.models.elo_model import (
    expected_score,
    goal_difference_multiplier
)

from src.models.match_predictor import (
    predict_probabilities,
    brier_score
)

from src.models.season_simulator import (
    calculate_current_points,
    expected_goals,
    run_simulations
)


# ============================================================
# 1. ELO MODEL TESTS
# ============================================================

def test_equal_elo_ratings():
    """Equal ratings should produce an expected score of 0.5."""

    result = expected_score(1500, 1500)

    assert result == pytest.approx(0.5)


def test_higher_elo_rating():
    """A stronger team should have a higher expected score."""

    result = expected_score(1700, 1500)

    assert result > 0.5


def test_goal_difference_multiplier():
    """A one-goal victory should have a multiplier of 1."""

    result = goal_difference_multiplier(1)

    assert result == 1


def test_large_goal_difference_multiplier():
    """A larger victory should increase the multiplier."""

    result = goal_difference_multiplier(3)

    assert result == pytest.approx(14 / 8)


# ============================================================
# 2. MATCH PREDICTOR TESTS
# ============================================================

def test_prediction_probabilities_sum_to_one():
    """Home, draw and away probabilities must total 1."""

    probabilities = predict_probabilities(
        1600,
        1500,
        60,
        0.20
    )

    assert np.sum(probabilities) == pytest.approx(1.0)


def test_prediction_probabilities_are_valid():
    """Every probability must be between 0 and 1."""

    probabilities = predict_probabilities(
        1600,
        1500,
        60,
        0.20
    )

    assert np.all(probabilities >= 0)
    assert np.all(probabilities <= 1)


def test_equal_ratings_without_home_advantage():
    """Equal ratings and zero home advantage should give equal win probabilities."""

    probabilities = predict_probabilities(
        1500,
        1500,
        0,
        0.20
    )

    assert probabilities[0] == pytest.approx(
        probabilities[2]
    )


def test_home_advantage_increases_home_probability():
    """A positive home bonus should increase home-win probability."""

    without_bonus = predict_probabilities(
        1500,
        1500,
        0,
        0.20
    )

    with_bonus = predict_probabilities(
        1500,
        1500,
        100,
        0.20
    )

    assert with_bonus[0] > without_bonus[0]


def test_brier_score_for_perfect_prediction():
    """Perfect predictions should have a Brier score of zero."""

    actual_results = np.array([0, 1, 2])

    predicted_probabilities = np.array([
        [1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0]
    ])

    result = brier_score(
        actual_results,
        predicted_probabilities
    )

    assert result == pytest.approx(0.0)


# ============================================================
# 3. SEASON SIMULATOR TESTS
# ============================================================

def test_expected_goals_are_positive():
    """Expected goals must be positive."""

    home_goals, away_goals = expected_goals(
        1600,
        1500,
        1.6,
        1.2,
        60
    )

    assert home_goals > 0
    assert away_goals > 0


def test_stronger_home_team_has_higher_expected_goals():
    """A stronger home team should receive a higher expected goal value."""

    strong_home, weak_away = expected_goals(
        1800,
        1400,
        1.6,
        1.2,
        60
    )

    weak_home, strong_away = expected_goals(
        1400,
        1800,
        1.6,
        1.2,
        60
    )

    assert strong_home > weak_home


def test_current_points_calculation():
    """Verify points from a win, draw and loss."""

    matches = pd.DataFrame([
        {
            "home_team_id": 1,
            "away_team_id": 2,
            "home_goals_ft": 2,
            "away_goals_ft": 0
        },
        {
            "home_team_id": 2,
            "away_team_id": 3,
            "home_goals_ft": 1,
            "away_goals_ft": 1
        },
        {
            "home_team_id": 3,
            "away_team_id": 1,
            "home_goals_ft": 2,
            "away_goals_ft": 1
        }
    ])

    teams = pd.DataFrame({
        "team_id": [1, 2, 3]
    })

    points = calculate_current_points(
        matches,
        teams
    )

    assert points[1] == 3
    assert points[2] == 1
    assert points[3] == 4


# ============================================================
# 4. MONTE CARLO SIMULATION TEST
# ============================================================

def test_simulation_probabilities_are_valid(monkeypatch):
    """Simulation probabilities should be valid and sum correctly."""

    import src.models.season_simulator as simulator

    # Use fewer simulations to keep the test fast.
    monkeypatch.setattr(
        simulator,
        "N_SIMULATIONS",
        200
    )

    teams = pd.DataFrame({
        "team_id": [1, 2, 3, 4, 5, 6],
        "team_name": [
            "Team A",
            "Team B",
            "Team C",
            "Team D",
            "Team E",
            "Team F"
        ]
    })

    remaining_matches = pd.DataFrame([
        {
            "home_team_id": 1,
            "away_team_id": 2
        },
        {
            "home_team_id": 3,
            "away_team_id": 4
        },
        {
            "home_team_id": 5,
            "away_team_id": 6
        }
    ])

    current_points = {
        1: 20,
        2: 18,
        3: 16,
        4: 14,
        5: 12,
        6: 10
    }

    current_elo = {
        1: 1600,
        2: 1550,
        3: 1500,
        4: 1500,
        5: 1450,
        6: 1400
    }

    results = run_simulations(
        teams,
        remaining_matches,
        current_points,
        current_elo,
        1.6,
        1.2,
        60
    )

    assert len(results) == 6

    assert results["p_title"].between(0, 1).all()
    assert results["p_top4"].between(0, 1).all()
    assert results["p_relegation"].between(0, 1).all()

    assert results["p_title"].sum() == pytest.approx(
        1.0,
        abs=0.001
    )

    assert results["p_top4"].sum() == pytest.approx(
        4.0,
        abs=0.001
    )

    assert results["p_relegation"].sum() == pytest.approx(
        3.0,
        abs=0.001
    )

    assert (results["n_sims"] == 200).all()

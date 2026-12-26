
# import json
# from pathlib import Path

# import numpy as np
# import pandas as pd
# from sqlalchemy import text

# from src.db_connection import engine


# # ============================================================
# # 1. PROJECT CONFIGURATION
# # ============================================================

# PROJECT_ROOT = Path(__file__).resolve().parents[2]

# LEAGUE = "bl1"
# SEASON = 2024
# AS_OF_MATCHDAY = 20

# N_SIMULATIONS = 10000
# RANDOM_SEED = 42

# PARAMETERS_FILE = (
#     PROJECT_ROOT
#     / "data"
#     / "processed"
#     / "elo_parameters.json"
# )

# OUTPUT_FILE = (
#     PROJECT_ROOT
#     / "data"
#     / "processed"
#     / "simulation_results.csv"
# )


# # ============================================================
# # 2. LOAD TUNED ELO PARAMETERS
# # ============================================================

# def load_elo_parameters():

#     if not PARAMETERS_FILE.exists():
#         raise FileNotFoundError(
#             f"Elo parameters file not found: {PARAMETERS_FILE}"
#         )

#     with open(PARAMETERS_FILE, "r", encoding="utf-8") as file:
#         parameters = json.load(file)

#     home_bonus = float(parameters["home_advantage"])

#     print(f"Tuned Elo home advantage: {home_bonus}")

#     return home_bonus


# # ============================================================
# # 3. LOAD SEASON MATCHES
# # ============================================================

# def load_current_matches():

#     query = text("""
#         SELECT
#             match_id,
#             home_team_id,
#             away_team_id,
#             home_goals_ft,
#             away_goals_ft,
#             matchday,
#             kickoff_utc
#         FROM fact_match
#         WHERE league_shortcut = :league
#           AND season_start_year = :season
#         ORDER BY matchday, kickoff_utc, match_id
#     """)

#     with engine.connect() as connection:
#         matches = pd.read_sql(
#             query,
#             connection,
#             params={
#                 "league": LEAGUE,
#                 "season": SEASON
#             }
#         )

#     return matches


# # ============================================================
# # 4. LOAD TEAMS
# # ============================================================

# def load_teams():

#     query = text("""
#         SELECT DISTINCT
#             dt.team_id,
#             dt.team_name
#         FROM dim_team dt
#         JOIN fact_match fm
#             ON dt.team_id = fm.home_team_id
#             OR dt.team_id = fm.away_team_id
#         WHERE fm.league_shortcut = :league
#           AND fm.season_start_year = :season
#         ORDER BY dt.team_name
#     """)

#     with engine.connect() as connection:
#         teams = pd.read_sql(
#             query,
#             connection,
#             params={
#                 "league": LEAGUE,
#                 "season": SEASON
#             }
#         )

#     return teams


# # ============================================================
# # 5. LOAD ELO RATINGS AS OF SELECTED MATCHDAY
# # ============================================================

# def load_current_elo():

#     query = text("""
#         SELECT
#             team_id,
#             rating_after
#         FROM (
#             SELECT
#                 er.team_id,
#                 er.rating_after,
#                 ROW_NUMBER() OVER (
#                     PARTITION BY er.team_id
#                     ORDER BY fm.kickoff_utc DESC, fm.match_id DESC
#                 ) AS rn
#             FROM elo_rating er
#             JOIN fact_match fm
#                 ON er.match_id = fm.match_id
#             WHERE fm.league_shortcut = :league
#               AND fm.season_start_year = :season
#               AND fm.home_goals_ft IS NOT NULL
#               AND fm.away_goals_ft IS NOT NULL
#               AND fm.matchday <= :matchday
#         ) ranked
#         WHERE rn = 1
#     """)

#     with engine.connect() as connection:
#         elo = pd.read_sql(
#             query,
#             connection,
#             params={
#                 "league": LEAGUE,
#                 "season": SEASON,
#                 "matchday": AS_OF_MATCHDAY
#             }
#         )

#     return dict(
#         zip(elo["team_id"], elo["rating_after"])
#     )


# # ============================================================
# # 6. CALCULATE HISTORICAL GOAL AVERAGES
# # ============================================================

# def load_goal_averages():

#     query = text("""
#         SELECT
#             AVG(home_goals_ft) AS avg_home_goals,
#             AVG(away_goals_ft) AS avg_away_goals
#         FROM fact_match
#         WHERE league_shortcut = :league
#           AND season_start_year < :season
#           AND home_goals_ft IS NOT NULL
#           AND away_goals_ft IS NOT NULL
#     """)

#     with engine.connect() as connection:
#         averages = pd.read_sql(
#             query,
#             connection,
#             params={
#                 "league": LEAGUE,
#                 "season": SEASON
#             }
#         )

#     avg_home = averages.iloc[0]["avg_home_goals"]
#     avg_away = averages.iloc[0]["avg_away_goals"]

#     if pd.isna(avg_home) or pd.isna(avg_away):

#         fallback_query = text("""
#             SELECT
#                 AVG(home_goals_ft) AS avg_home_goals,
#                 AVG(away_goals_ft) AS avg_away_goals
#             FROM fact_match
#             WHERE league_shortcut = :league
#               AND season_start_year = :season
#               AND matchday <= :matchday
#               AND home_goals_ft IS NOT NULL
#               AND away_goals_ft IS NOT NULL
#         """)

#         with engine.connect() as connection:
#             averages = pd.read_sql(
#                 fallback_query,
#                 connection,
#                 params={
#                     "league": LEAGUE,
#                     "season": SEASON,
#                     "matchday": AS_OF_MATCHDAY
#                 }
#             )

#         avg_home = averages.iloc[0]["avg_home_goals"]
#         avg_away = averages.iloc[0]["avg_away_goals"]

#     if pd.isna(avg_home) or pd.isna(avg_away):
#         raise ValueError(
#             "Unable to calculate historical goal averages."
#         )

#     return float(avg_home), float(avg_away)


# # ============================================================
# # 7. CALCULATE CURRENT POINTS
# # ============================================================

# def calculate_current_points(completed_matches, teams):

#     points = {
#         int(team_id): 0
#         for team_id in teams["team_id"]
#     }

#     for _, match in completed_matches.iterrows():

#         home_id = int(match["home_team_id"])
#         away_id = int(match["away_team_id"])

#         home_goals = int(match["home_goals_ft"])
#         away_goals = int(match["away_goals_ft"])

#         if home_goals > away_goals:
#             points[home_id] += 3

#         elif home_goals < away_goals:
#             points[away_id] += 3

#         else:
#             points[home_id] += 1
#             points[away_id] += 1

#     return points


# # ============================================================
# # 8. CALCULATE EXPECTED GOALS
# # ============================================================

# def expected_goals(
#     home_elo,
#     away_elo,
#     avg_home_goals,
#     avg_away_goals,
#     home_bonus
# ):

#     elo_difference = (
#         home_elo - away_elo + home_bonus
#     )

#     strength_factor = 10 ** (elo_difference / 800)

#     home_lambda = (
#         avg_home_goals * np.sqrt(strength_factor)
#     )

#     away_lambda = (
#         avg_away_goals / np.sqrt(strength_factor)
#     )

#     home_lambda = np.clip(home_lambda, 0.2, 4.5)
#     away_lambda = np.clip(away_lambda, 0.2, 4.5)

#     return float(home_lambda), float(away_lambda)


# # ============================================================
# # 9. RUN MONTE CARLO SIMULATIONS
# # ============================================================

# def run_simulations(
#     teams,
#     remaining_matches,
#     current_points,
#     current_elo,
#     avg_home_goals,
#     avg_away_goals,
#     home_bonus
# ):

#     rng = np.random.default_rng(RANDOM_SEED)

#     team_ids = teams["team_id"].astype(int).tolist()

#     team_names = dict(
#         zip(
#             teams["team_id"].astype(int),
#             teams["team_name"]
#         )
#     )

#     team_index = {
#         team_id: index
#         for index, team_id in enumerate(team_ids)
#     }

#     team_count = len(team_ids)

#     # Each row represents one simulated season.
#     points_array = np.zeros(
#         (N_SIMULATIONS, team_count),
#         dtype=np.int16
#     )

#     # Start each simulation with actual points
#     # earned up to the selected matchday.
#     for team_id, points in current_points.items():

#         points_array[:, team_index[team_id]] = points

#     # Simulate all fixtures after the cutoff.
#     for _, match in remaining_matches.iterrows():

#         home_id = int(match["home_team_id"])
#         away_id = int(match["away_team_id"])

#         home_elo = float(
#             current_elo.get(home_id, 1500)
#         )

#         away_elo = float(
#             current_elo.get(away_id, 1500)
#         )

#         home_lambda, away_lambda = expected_goals(
#             home_elo,
#             away_elo,
#             avg_home_goals,
#             avg_away_goals,
#             home_bonus
#         )

#         simulated_home_goals = rng.poisson(
#             home_lambda,
#             N_SIMULATIONS
#         )

#         simulated_away_goals = rng.poisson(
#             away_lambda,
#             N_SIMULATIONS
#         )

#         home_wins = (
#             simulated_home_goals > simulated_away_goals
#         )

#         away_wins = (
#             simulated_home_goals < simulated_away_goals
#         )

#         draws = (
#             simulated_home_goals == simulated_away_goals
#         )

#         points_array[:, team_index[home_id]] += (
#             home_wins * 3 + draws
#         )

#         points_array[:, team_index[away_id]] += (
#             away_wins * 3 + draws
#         )

#     # ========================================================
#     # TITLE PROBABILITY
#     # ========================================================

#     first_place_points = points_array.max(axis=1)

#     tied_winners = (
#         points_array == first_place_points[:, None]
#     ).sum(axis=1)

#     title_probabilities = (
#         (
#             points_array == first_place_points[:, None]
#         ) / tied_winners[:, None]
#     ).mean(axis=0)

#     # ========================================================
#     # TOP FOUR AND RELEGATION PROBABILITIES
#     # ========================================================

#     ranking = np.argsort(
#         -points_array,
#         axis=1,
#         kind="stable"
#     )

#     top4_counts = np.zeros(team_count)
#     relegation_counts = np.zeros(team_count)

#     for position in range(min(4, team_count)):

#         np.add.at(
#             top4_counts,
#             ranking[:, position],
#             1
#         )

#     for position in range(max(0, team_count - 3), team_count):

#         np.add.at(
#             relegation_counts,
#             ranking[:, position],
#             1
#         )

#     # ========================================================
#     # PREPARE RESULTS
#     # ========================================================

#     results = []

#     for index, team_id in enumerate(team_ids):

#         results.append({

#             "league_shortcut": LEAGUE,

#             "season_start_year": SEASON,

#             "as_of_matchday": AS_OF_MATCHDAY,

#             "team_id": team_id,

#             "team_name": team_names[team_id],

#             "expected_points": round(
#                 float(points_array[:, index].mean()),
#                 2
#             ),

#             "p_title": round(
#                 float(title_probabilities[index]),
#                 4
#             ),

#             "p_top4": round(
#                 float(top4_counts[index] / N_SIMULATIONS),
#                 4
#             ),

#             "p_relegation": round(
#                 float(relegation_counts[index] / N_SIMULATIONS),
#                 4
#             ),

#             "n_sims": N_SIMULATIONS

#         })

#     return pd.DataFrame(results)


# # ============================================================
# # 10. SAVE RESULTS TO MYSQL
# # ============================================================

# def save_results(results):

#     query = text("""
#         INSERT INTO sim_results (
#             league_shortcut,
#             season_start_year,
#             as_of_matchday,
#             team_id,
#             expected_points,
#             p_title,
#             p_top4,
#             p_relegation,
#             n_sims,
#             run_at
#         )
#         VALUES (
#             :league_shortcut,
#             :season_start_year,
#             :as_of_matchday,
#             :team_id,
#             :expected_points,
#             :p_title,
#             :p_top4,
#             :p_relegation,
#             :n_sims,
#             NOW()
#         )
#         ON DUPLICATE KEY UPDATE
#             expected_points = VALUES(expected_points),
#             p_title = VALUES(p_title),
#             p_top4 = VALUES(p_top4),
#             p_relegation = VALUES(p_relegation),
#             n_sims = VALUES(n_sims),
#             run_at = NOW()
#     """)

#     records = results.drop(
#         columns=["team_name"]
#     ).to_dict(orient="records")

#     with engine.begin() as connection:

#         connection.execute(query, records)

#     print("Simulation results saved to MySQL.")


# # ============================================================
# # 11. MAIN EXECUTION
# # ============================================================

# def main():

#     print("\n====================================")
#     print(" BUNDESLIGA MONTE CARLO SIMULATOR")
#     print(" HISTORICAL BACKTESTING MODE")
#     print("====================================\n")

#     home_bonus = load_elo_parameters()

#     print("\nLoading match data...")

#     matches = load_current_matches()
#     teams = load_teams()

#     if matches.empty or teams.empty:
#         raise ValueError(
#             "No match or team data found."
#         )

#     # Actual results through the selected matchday.
#     completed_matches = matches[
#         (matches["matchday"] <= AS_OF_MATCHDAY)
#         & matches["home_goals_ft"].notna()
#         & matches["away_goals_ft"].notna()
#     ].copy()

#     # Check that every match through the cutoff is finished.
#     unfinished_before_cutoff = matches[
#         (matches["matchday"] <= AS_OF_MATCHDAY)
#         & (
#             matches["home_goals_ft"].isna()
#             | matches["away_goals_ft"].isna()
#         )
#     ]

#     if not unfinished_before_cutoff.empty:

#         raise ValueError(
#             "Some matches up to the selected matchday "
#             "are unfinished. Choose a fully completed matchday."
#         )

#     # Historical backtesting:
#     # All fixtures after the cutoff are simulated,
#     # even if their real-world results are already available.
#     remaining_matches = matches[
#         matches["matchday"] > AS_OF_MATCHDAY
#     ].copy()

#     print(f"Teams: {len(teams)}")

#     print(
#         f"Completed matches used: {len(completed_matches)}"
#     )

#     print(
#         f"Fixtures to simulate: {len(remaining_matches)}"
#     )

#     if remaining_matches.empty:

#         raise ValueError(
#             "No fixtures exist after the selected matchday."
#         )

#     print("\nLoading Elo ratings...")

#     current_elo = load_current_elo()

#     print("\nCalculating historical goal averages...")

#     avg_home_goals, avg_away_goals = load_goal_averages()

#     print(
#         f"Average home goals: {avg_home_goals:.3f}"
#     )

#     print(
#         f"Average away goals: {avg_away_goals:.3f}"
#     )

#     current_points = calculate_current_points(
#         completed_matches,
#         teams
#     )

#     print("\nRunning simulations...")

#     results = run_simulations(
#         teams,
#         remaining_matches,
#         current_points,
#         current_elo,
#         avg_home_goals,
#         avg_away_goals,
#         home_bonus
#     )

#     print("\nSimulation completed successfully.")

#     print("\nProjected standings:")

#     print(
#         results.sort_values(
#             "expected_points",
#             ascending=False
#         ).to_string(index=False)
#     )

#     # Save CSV.
#     OUTPUT_FILE.parent.mkdir(
#         parents=True,
#         exist_ok=True
#     )

#     results.to_csv(
#         OUTPUT_FILE,
#         index=False
#     )

#     print(f"\nCSV saved: {OUTPUT_FILE}")

#     # Save MySQL.
#     save_results(results)

#     print("\n====================================")
#     print(" SIMULATION PROCESS COMPLETED")
#     print("====================================")


# if __name__ == "__main__":
#     main()



import json
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import text

from src.db_connection import engine


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

N_SIMULATIONS = 10000
RANDOM_SEED = 42
SNAPSHOT_INTERVAL = 5

LEAGUES = ["bl1", "bl2"]

PARAMETERS_FILE = (
    PROJECT_ROOT / "data" / "processed" / "elo_parameters.json"
)

OUTPUT_FILE = (
    PROJECT_ROOT / "data" / "processed" / "simulation_results.csv"
)


# ============================================================
# 2. LOAD ELO PARAMETERS
# ============================================================

def load_elo_parameters():
    if not PARAMETERS_FILE.exists():
        raise FileNotFoundError(
            f"Elo parameters file not found: {PARAMETERS_FILE}"
        )

    with open(PARAMETERS_FILE, "r", encoding="utf-8") as file:
        parameters = json.load(file)

    home_bonus = float(parameters["home_advantage"])

    print(f"Elo home advantage: {home_bonus}")

    return home_bonus


# ============================================================
# 3. LOAD AVAILABLE LEAGUE-SEASON COMBINATIONS
# ============================================================

def load_available_seasons():

    query = text("""
        SELECT DISTINCT
            league_shortcut,
            season_start_year
        FROM fact_match
        WHERE league_shortcut IN ('bl1', 'bl2')
        ORDER BY season_start_year, league_shortcut
    """)

    with engine.connect() as connection:
        seasons = pd.read_sql(query, connection)

    return seasons


# ============================================================
# 4. LOAD MATCHES
# ============================================================

def load_matches(league, season):

    query = text("""
        SELECT
            match_id,
            home_team_id,
            away_team_id,
            home_goals_ft,
            away_goals_ft,
            matchday,
            kickoff_utc
        FROM fact_match
        WHERE league_shortcut = :league
          AND season_start_year = :season
        ORDER BY matchday, kickoff_utc, match_id
    """)

    with engine.connect() as connection:
        matches = pd.read_sql(
            query,
            connection,
            params={
                "league": league,
                "season": int(season)
            }
        )

    return matches


# ============================================================
# 5. LOAD TEAMS
# ============================================================

def load_teams(league, season):

    query = text("""
        SELECT DISTINCT
            dt.team_id,
            dt.team_name
        FROM dim_team dt
        JOIN fact_match fm
            ON dt.team_id = fm.home_team_id
            OR dt.team_id = fm.away_team_id
        WHERE fm.league_shortcut = :league
          AND fm.season_start_year = :season
        ORDER BY dt.team_name
    """)

    with engine.connect() as connection:
        teams = pd.read_sql(
            query,
            connection,
            params={
                "league": league,
                "season": int(season)
            }
        )

    return teams


# ============================================================
# 6. FIND ELIGIBLE MATCHDAY SNAPSHOTS
# ============================================================

def get_snapshot_matchdays(matches):

    available_matchdays = sorted(
        matches["matchday"].dropna().astype(int).unique()
    )

    eligible = []

    for matchday in available_matchdays:

        completed_before_cutoff = matches[
            matches["matchday"] <= matchday
        ]

        remaining_after_cutoff = matches[
            matches["matchday"] > matchday
        ]

        # Every match up to the cutoff must be completed.
        all_completed = (
            completed_before_cutoff["home_goals_ft"].notna().all()
            and completed_before_cutoff["away_goals_ft"].notna().all()
        )

        # There must be fixtures remaining to simulate.
        has_remaining_fixtures = not remaining_after_cutoff.empty

        if all_completed and has_remaining_fixtures:
            eligible.append(matchday)

    if not eligible:
        return []

    selected = [
        matchday
        for matchday in eligible
        if matchday % SNAPSHOT_INTERVAL == 0
    ]

    # Always include the latest eligible matchday.
    latest_matchday = eligible[-1]

    if latest_matchday not in selected:
        selected.append(latest_matchday)

    return sorted(set(selected))


# ============================================================
# 7. LOAD ELO RATINGS AT CUTOFF
# ============================================================

def load_current_elo(league, season, matchday):

    query = text("""
        SELECT
            team_id,
            rating_after
        FROM (
            SELECT
                er.team_id,
                er.rating_after,
                ROW_NUMBER() OVER (
                    PARTITION BY er.team_id
                    ORDER BY fm.kickoff_utc DESC, fm.match_id DESC
                ) AS rn
            FROM elo_rating er
            JOIN fact_match fm
                ON er.match_id = fm.match_id
            WHERE fm.league_shortcut = :league
              AND fm.season_start_year = :season
              AND fm.home_goals_ft IS NOT NULL
              AND fm.away_goals_ft IS NOT NULL
              AND fm.matchday <= :matchday
        ) ranked
        WHERE rn = 1
    """)

    with engine.connect() as connection:
        elo = pd.read_sql(
            query,
            connection,
            params={
                "league": league,
                "season": int(season),
                "matchday": int(matchday)
            }
        )

    return dict(zip(elo["team_id"], elo["rating_after"]))


# ============================================================
# 8. HISTORICAL GOAL AVERAGES
# ============================================================

def load_goal_averages(league, season, matchday):

    query = text("""
        SELECT
            AVG(home_goals_ft) AS avg_home_goals,
            AVG(away_goals_ft) AS avg_away_goals
        FROM fact_match
        WHERE league_shortcut = :league
          AND season_start_year < :season
          AND home_goals_ft IS NOT NULL
          AND away_goals_ft IS NOT NULL
    """)

    with engine.connect() as connection:
        averages = pd.read_sql(
            query,
            connection,
            params={
                "league": league,
                "season": int(season)
            }
        )

    avg_home = averages.iloc[0]["avg_home_goals"]
    avg_away = averages.iloc[0]["avg_away_goals"]

    # Fallback for the earliest available season.
    if pd.isna(avg_home) or pd.isna(avg_away):

        fallback_query = text("""
            SELECT
                AVG(home_goals_ft) AS avg_home_goals,
                AVG(away_goals_ft) AS avg_away_goals
            FROM fact_match
            WHERE league_shortcut = :league
              AND season_start_year = :season
              AND matchday <= :matchday
              AND home_goals_ft IS NOT NULL
              AND away_goals_ft IS NOT NULL
        """)

        with engine.connect() as connection:
            averages = pd.read_sql(
                fallback_query,
                connection,
                params={
                    "league": league,
                    "season": int(season),
                    "matchday": int(matchday)
                }
            )

        avg_home = averages.iloc[0]["avg_home_goals"]
        avg_away = averages.iloc[0]["avg_away_goals"]

    if pd.isna(avg_home) or pd.isna(avg_away):
        raise ValueError("Unable to calculate historical goal averages.")

    return float(avg_home), float(avg_away)


# ============================================================
# 9. CALCULATE CURRENT POINTS
# ============================================================

def calculate_current_points(completed_matches, teams):

    points = {
        int(team_id): 0
        for team_id in teams["team_id"]
    }

    for _, match in completed_matches.iterrows():

        home_id = int(match["home_team_id"])
        away_id = int(match["away_team_id"])

        home_goals = int(match["home_goals_ft"])
        away_goals = int(match["away_goals_ft"])

        if home_goals > away_goals:
            points[home_id] += 3

        elif home_goals < away_goals:
            points[away_id] += 3

        else:
            points[home_id] += 1
            points[away_id] += 1

    return points


# ============================================================
# 10. CALCULATE EXPECTED GOALS
# ============================================================

def expected_goals(
    home_elo,
    away_elo,
    avg_home_goals,
    avg_away_goals,
    home_bonus
):

    elo_difference = home_elo - away_elo + home_bonus

    strength_factor = 10 ** (elo_difference / 800)

    home_lambda = avg_home_goals * np.sqrt(strength_factor)
    away_lambda = avg_away_goals / np.sqrt(strength_factor)

    home_lambda = np.clip(home_lambda, 0.2, 4.5)
    away_lambda = np.clip(away_lambda, 0.2, 4.5)

    return float(home_lambda), float(away_lambda)


# ============================================================
# 11. RUN MONTE CARLO SIMULATIONS
# ============================================================

def run_simulations(
    league,
    season,
    matchday,
    teams,
    remaining_matches,
    current_points,
    current_elo,
    avg_home_goals,
    avg_away_goals,
    home_bonus
):

    seed = (
        RANDOM_SEED
        + int(season) * 100
        + int(matchday)
        + (1 if league == "bl2" else 0)
    )

    rng = np.random.default_rng(seed)

    team_ids = teams["team_id"].astype(int).tolist()

    team_names = dict(
        zip(
            teams["team_id"].astype(int),
            teams["team_name"]
        )
    )

    team_index = {
        team_id: index
        for index, team_id in enumerate(team_ids)
    }

    team_count = len(team_ids)

    points_array = np.zeros(
        (N_SIMULATIONS, team_count),
        dtype=np.int16
    )

    # Actual points earned up to the selected matchday.
    for team_id, points in current_points.items():
        points_array[:, team_index[team_id]] = points

    # Simulate all remaining fixtures.
    for _, match in remaining_matches.iterrows():

        home_id = int(match["home_team_id"])
        away_id = int(match["away_team_id"])

        home_elo = float(current_elo.get(home_id, 1500))
        away_elo = float(current_elo.get(away_id, 1500))

        home_lambda, away_lambda = expected_goals(
            home_elo,
            away_elo,
            avg_home_goals,
            avg_away_goals,
            home_bonus
        )

        simulated_home_goals = rng.poisson(
            home_lambda,
            N_SIMULATIONS
        )

        simulated_away_goals = rng.poisson(
            away_lambda,
            N_SIMULATIONS
        )

        home_wins = simulated_home_goals > simulated_away_goals
        away_wins = simulated_home_goals < simulated_away_goals
        draws = simulated_home_goals == simulated_away_goals

        points_array[:, team_index[home_id]] += (
            home_wins * 3 + draws
        )

        points_array[:, team_index[away_id]] += (
            away_wins * 3 + draws
        )

    # Championship probability, splitting tied winners equally.
    first_place_points = points_array.max(axis=1)

    tied_winners = (
        points_array == first_place_points[:, None]
    ).sum(axis=1)

    title_probabilities = (
        (
            points_array == first_place_points[:, None]
        ) / tied_winners[:, None]
    ).mean(axis=0)

    # Ranking based on simulated points.
    ranking = np.argsort(
        -points_array,
        axis=1,
        kind="stable"
    )

    top4_counts = np.zeros(team_count)
    relegation_counts = np.zeros(team_count)

    for position in range(min(4, team_count)):
        np.add.at(
            top4_counts,
            ranking[:, position],
            1
        )

    for position in range(max(0, team_count - 3), team_count):
        np.add.at(
            relegation_counts,
            ranking[:, position],
            1
        )

    # Prepare results.
    results = []

    for index, team_id in enumerate(team_ids):

        results.append({
            "league_shortcut": league,
            "season_start_year": int(season),
            "as_of_matchday": int(matchday),
            "team_id": team_id,
            "team_name": team_names[team_id],

            "expected_points": round(
                float(points_array[:, index].mean()), 2
            ),

            "p_title": round(
                float(title_probabilities[index]), 4
            ),

            "p_top4": round(
                float(top4_counts[index] / N_SIMULATIONS), 4
            ),

            "p_relegation": round(
                float(relegation_counts[index] / N_SIMULATIONS), 4
            ),

            "n_sims": N_SIMULATIONS
        })

    return pd.DataFrame(results)


# ============================================================
# 12. SAVE RESULTS TO MYSQL
# ============================================================

def save_results(results):

    query = text("""
        INSERT INTO sim_results (
            league_shortcut,
            season_start_year,
            as_of_matchday,
            team_id,
            expected_points,
            p_title,
            p_top4,
            p_relegation,
            n_sims,
            run_at
        )
        VALUES (
            :league_shortcut,
            :season_start_year,
            :as_of_matchday,
            :team_id,
            :expected_points,
            :p_title,
            :p_top4,
            :p_relegation,
            :n_sims,
            NOW()
        )
        ON DUPLICATE KEY UPDATE
            expected_points = VALUES(expected_points),
            p_title = VALUES(p_title),
            p_top4 = VALUES(p_top4),
            p_relegation = VALUES(p_relegation),
            n_sims = VALUES(n_sims),
            run_at = NOW()
    """)

    records = results.drop(
        columns=["team_name"]
    ).to_dict(orient="records")

    with engine.begin() as connection:
        connection.execute(query, records)


# ============================================================
# 13. PROCESS ONE LEAGUE AND SEASON
# ============================================================

def process_season(
    league,
    season,
    home_bonus,
    all_results
):

    print("\n" + "=" * 55)
    print(f"LEAGUE: {league.upper()} | SEASON: {season}")
    print("=" * 55)

    matches = load_matches(league, season)
    teams = load_teams(league, season)

    if matches.empty or teams.empty:
        print("No matches or teams found. Skipping.")
        return

    snapshot_matchdays = get_snapshot_matchdays(matches)

    if not snapshot_matchdays:
        print("No eligible matchday snapshots. Skipping.")
        return

    print(f"Teams found: {len(teams)}")
    print(f"Snapshots available: {snapshot_matchdays}")

    for matchday in snapshot_matchdays:

        print(f"\nProcessing matchday {matchday}...")

        completed_matches = matches[
            (matches["matchday"] <= matchday)
            & matches["home_goals_ft"].notna()
            & matches["away_goals_ft"].notna()
        ].copy()

        remaining_matches = matches[
            matches["matchday"] > matchday
        ].copy()

        if remaining_matches.empty:
            print("No remaining fixtures. Skipping.")
            continue

        current_points = calculate_current_points(
            completed_matches,
            teams
        )

        current_elo = load_current_elo(
            league,
            season,
            matchday
        )

        avg_home_goals, avg_away_goals = load_goal_averages(
            league,
            season,
            matchday
        )

        results = run_simulations(
            league,
            season,
            matchday,
            teams,
            remaining_matches,
            current_points,
            current_elo,
            avg_home_goals,
            avg_away_goals,
            home_bonus
        )

        save_results(results)

        all_results.append(results)

        print(
            f"Saved {len(results)} teams | "
            f"{N_SIMULATIONS:,} simulations | "
            f"Matchday {matchday}"
        )


# ============================================================
# 14. MAIN EXECUTION
# ============================================================

def main():

    print("\n==============================================")
    print(" BUNDESLIGA MATCH INTELLIGENCE")
    print(" MULTI-SEASON MONTE CARLO SIMULATOR")
    print("==============================================")

    home_bonus = load_elo_parameters()

    seasons = load_available_seasons()

    if seasons.empty:
        raise ValueError("No Bundesliga seasons found in fact_match.")

    all_results = []

    print(f"\nAvailable league-season combinations: {len(seasons)}")
    print(f"Simulations per snapshot: {N_SIMULATIONS:,}")
    print(f"Snapshot interval: every {SNAPSHOT_INTERVAL} matchdays")

    for _, row in seasons.iterrows():

        league = row["league_shortcut"]
        season = int(row["season_start_year"])

        if league not in LEAGUES:
            continue

        try:
            process_season(
                league,
                season,
                home_bonus,
                all_results
            )

        except Exception as error:
            print(
                f"\nERROR processing {league} {season}: {error}"
            )
            raise

    if all_results:

        combined_results = pd.concat(
            all_results,
            ignore_index=True
        )

        OUTPUT_FILE.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        combined_results.to_csv(
            OUTPUT_FILE,
            index=False
        )

        print(f"\nCSV saved: {OUTPUT_FILE}")

    print("\n==============================================")
    print(" ALL SIMULATION RUNS COMPLETED")
    print("==============================================")


if __name__ == "__main__":
    main()

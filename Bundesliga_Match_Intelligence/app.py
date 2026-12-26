
import streamlit as st
import pandas as pd
import json
import math

from pathlib import Path
from src.dashboard.db import run_query, test_database_connection


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Bundesliga Match Intelligence",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main { background-color: #0e1117; }
    h1, h2, h3 { color: #ffffff; }

    [data-testid="stMetric"] {
        background-color: #1c2333;
        padding: 18px;
        border-radius: 10px;
        border: 1px solid #30394d;
    }

    [data-testid="stSidebar"] {
        background-color: #151b29;
    }
</style>
""", unsafe_allow_html=True)


# =========================================================
# DATABASE AND COMMON FUNCTIONS
# =========================================================

st.title("⚽ Bundesliga Match Intelligence")

st.caption(
    "Football Analytics | Historical Standings | "
    "Team Performance | Elo Predictions | "
    "Season Simulations | Home Advantage"
)

connected, message = test_database_connection()

if not connected:
    st.error("Database connection failed.")
    st.code(message)
    st.stop()

st.sidebar.success("Database Connected")


def load_leagues():
    rows = run_query("""
        SELECT league_shortcut, league_name
        FROM dim_league
        ORDER BY tier
    """)

    return {
        row.league_name: row.league_shortcut
        for row in rows
    }


def rows_to_dataframe(rows):
    return pd.DataFrame([
        dict(row._mapping) for row in rows
    ])


def get_latest_elo(team_id):
    rows = run_query("""
        SELECT
            er.rating_after,
            fm.kickoff_utc,
            fm.season_start_year
        FROM elo_rating AS er
        JOIN fact_match AS fm
            ON fm.match_id = er.match_id
        WHERE er.team_id = :team
        ORDER BY fm.kickoff_utc DESC, fm.match_id DESC
        LIMIT 1
    """, {"team": team_id})

    return dict(rows[0]._mapping) if rows else None


def predict_match(
    home_rating,
    away_rating,
    home_advantage,
    draw_value
):
    difference = (
        home_rating - away_rating + home_advantage
    )

    expected_home = 1 / (
        1 + 10 ** (-difference / 400)
    )

    draw_probability = draw_value * math.exp(
        -abs(difference) / 500
    )

    remaining = 1 - draw_probability

    probabilities = [
        remaining * expected_home,
        draw_probability,
        remaining * (1 - expected_home)
    ]

    total = sum(probabilities)

    return [p / total for p in probabilities]


# =========================================================
# NAVIGATION
# =========================================================

st.sidebar.title("⚽ Navigation")

page = st.sidebar.radio(
    "Select Dashboard Page",
    [
        "Time Machine Table",
        "Team Profile",
        "Match Predictor",
        "Title Race",
        "Home Advantage Lab"
    ]
)


# =========================================================
# PAGE 1: TIME MACHINE TABLE
# =========================================================

if page == "Time Machine Table":

    st.header("🏆 Time Machine Table")

    st.write(
        "Explore historical Bundesliga standings "
        "by selecting a league and season."
    )

    league_options = load_leagues()

    if not league_options:
        st.warning("No leagues found.")
        st.stop()

    selected_league_name = st.selectbox(
        "Select League",
        list(league_options.keys())
    )

    selected_league = league_options[selected_league_name]

    seasons = run_query("""
        SELECT DISTINCT season_start_year
        FROM fact_match
        WHERE league_shortcut = :league
        ORDER BY season_start_year DESC
    """, {"league": selected_league})

    if not seasons:
        st.warning("No seasons found.")
        st.stop()

    season_options = [
        row.season_start_year for row in seasons
    ]

    selected_season = st.selectbox(
        "Select Season",
        season_options
    )

    standings_query = """

        SELECT
            tr.team_id,
            dt.team_name,
            SUM(tr.played) AS played,
            SUM(tr.wins) AS wins,
            SUM(tr.draws) AS draws,
            SUM(tr.losses) AS losses,
            SUM(tr.goals_for) AS goals_for,
            SUM(tr.goals_against) AS goals_against,
            SUM(tr.goals_for - tr.goals_against)
                AS goal_difference,
            SUM(tr.points) AS points

        FROM (

            SELECT
                home_team_id AS team_id,
                COUNT(*) AS played,
                SUM(home_goals_ft > away_goals_ft) AS wins,
                SUM(home_goals_ft = away_goals_ft) AS draws,
                SUM(home_goals_ft < away_goals_ft) AS losses,
                SUM(home_goals_ft) AS goals_for,
                SUM(away_goals_ft) AS goals_against,

                SUM(
                    CASE
                        WHEN home_goals_ft > away_goals_ft THEN 3
                        WHEN home_goals_ft = away_goals_ft THEN 1
                        ELSE 0
                    END
                ) AS points

            FROM fact_match

            WHERE league_shortcut = :league
              AND season_start_year = :season
              AND is_finished = 1
              AND home_goals_ft IS NOT NULL
              AND away_goals_ft IS NOT NULL

            GROUP BY home_team_id

            UNION ALL

            SELECT
                away_team_id AS team_id,
                COUNT(*) AS played,
                SUM(away_goals_ft > home_goals_ft) AS wins,
                SUM(away_goals_ft = home_goals_ft) AS draws,
                SUM(away_goals_ft < home_goals_ft) AS losses,
                SUM(away_goals_ft) AS goals_for,
                SUM(home_goals_ft) AS goals_against,

                SUM(
                    CASE
                        WHEN away_goals_ft > home_goals_ft THEN 3
                        WHEN away_goals_ft = home_goals_ft THEN 1
                        ELSE 0
                    END
                ) AS points

            FROM fact_match

            WHERE league_shortcut = :league
              AND season_start_year = :season
              AND is_finished = 1
              AND home_goals_ft IS NOT NULL
              AND away_goals_ft IS NOT NULL

            GROUP BY away_team_id

        ) AS tr

        JOIN dim_team AS dt
            ON dt.team_id = tr.team_id

        GROUP BY tr.team_id, dt.team_name

        ORDER BY
            points DESC,
            goal_difference DESC,
            goals_for DESC,
            dt.team_name ASC
    """

    rows = run_query(
        standings_query,
        {
            "league": selected_league,
            "season": selected_season
        }
    )

    if not rows:
        st.warning("No completed matches found.")
        st.stop()

    df = rows_to_dataframe(rows)

    leader = df.iloc[0]

    st.success(
        f"🏆 Current Table Leader: {leader['team_name']}"
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Teams", len(df))
    col2.metric("Matches Played", int(df["played"].sum() / 2))
    col3.metric("Total Goals", int(df["goals_for"].sum()))
    col4.metric("Leader Points", int(leader["points"]))

    st.divider()

    st.subheader(
        f"{selected_league_name} — "
        f"{selected_season}/{selected_season + 1}"
    )

    display_df = df.copy()

    display_df.insert(
        0, "Position", range(1, len(display_df) + 1)
    )

    display_df = display_df.rename(columns={
        "team_name": "Team",
        "played": "P",
        "wins": "W",
        "draws": "D",
        "losses": "L",
        "goals_for": "GF",
        "goals_against": "GA",
        "goal_difference": "GD",
        "points": "Pts"
    })

    st.dataframe(
        display_df[
            ["Position", "Team", "P", "W", "D",
             "L", "GF", "GA", "GD", "Pts"]
        ],
        use_container_width=True,
        hide_index=True
    )

    st.divider()
    st.subheader("🥇 Top Three Teams")

    columns = st.columns(3)
    medals = ["🥇", "🥈", "🥉"]

    for index, (_, team) in enumerate(df.head(3).iterrows()):
        with columns[index]:
            st.metric(
                f"{medals[index]} {team['team_name']}",
                f"{int(team['points'])} Points",
                f"GD: {int(team['goal_difference'])}"
            )

    st.caption(
        "Source: OpenLigaDB. Standings are calculated from "
        "completed matches. Tie-breaking uses points, goal "
        "difference, goals scored and team name."
    )


# =========================================================
# PAGE 2: TEAM PROFILE
# =========================================================

elif page == "Team Profile":

    st.header("👤 Team Profile")

    st.write(
        "Explore historical performance and statistics "
        "of individual Bundesliga teams."
    )

    teams = run_query("""
        SELECT DISTINCT
            dt.team_id,
            dt.team_name
        FROM dim_team AS dt
        JOIN fact_match AS fm
            ON dt.team_id = fm.home_team_id
            OR dt.team_id = fm.away_team_id
        ORDER BY dt.team_name
    """)

    if not teams:
        st.warning("No teams found.")
        st.stop()

    team_options = {
        row.team_name: row.team_id for row in teams
    }

    selected_team_name = st.selectbox(
        "Select Team",
        list(team_options.keys())
    )

    selected_team = team_options[selected_team_name]

    seasons = run_query("""
        SELECT DISTINCT season_start_year
        FROM fact_match
        WHERE home_team_id = :team
           OR away_team_id = :team
        ORDER BY season_start_year DESC
    """, {"team": selected_team})

    season_options = ["All Seasons"] + [
        row.season_start_year for row in seasons
    ]

    selected_season = st.selectbox(
        "Select Season",
        season_options
    )

    season_filter = (
        None if selected_season == "All Seasons"
        else selected_season
    )

    performance_query = """

        SELECT
            COUNT(*) AS played,

            SUM(
                CASE
                    WHEN (
                        (home_team_id = :team
                         AND home_goals_ft > away_goals_ft)
                        OR
                        (away_team_id = :team
                         AND away_goals_ft > home_goals_ft)
                    )
                    THEN 1 ELSE 0
                END
            ) AS wins,

            SUM(
                CASE
                    WHEN home_goals_ft = away_goals_ft
                    THEN 1 ELSE 0
                END
            ) AS draws,

            SUM(
                CASE
                    WHEN (
                        (home_team_id = :team
                         AND home_goals_ft < away_goals_ft)
                        OR
                        (away_team_id = :team
                         AND away_goals_ft < home_goals_ft)
                    )
                    THEN 1 ELSE 0
                END
            ) AS losses,

            SUM(
                CASE WHEN home_team_id = :team
                THEN home_goals_ft ELSE away_goals_ft END
            ) AS goals_for,

            SUM(
                CASE WHEN home_team_id = :team
                THEN away_goals_ft ELSE home_goals_ft END
            ) AS goals_against,

            SUM(
                CASE WHEN home_team_id = :team
                  AND home_goals_ft > away_goals_ft
                THEN 1 ELSE 0 END
            ) AS home_wins,

            SUM(
                CASE WHEN away_team_id = :team
                  AND away_goals_ft > home_goals_ft
                THEN 1 ELSE 0 END
            ) AS away_wins

        FROM fact_match

        WHERE (home_team_id = :team OR away_team_id = :team)
          AND is_finished = 1
          AND home_goals_ft IS NOT NULL
          AND away_goals_ft IS NOT NULL
          AND (
              :season IS NULL
              OR season_start_year = :season
          )
    """

    performance_rows = run_query(
        performance_query,
        {
            "team": selected_team,
            "season": season_filter
        }
    )

    stats = dict(performance_rows[0]._mapping)

    played = int(stats["played"] or 0)
    wins = int(stats["wins"] or 0)
    draws = int(stats["draws"] or 0)
    losses = int(stats["losses"] or 0)

    goals_for = int(stats["goals_for"] or 0)
    goals_against = int(stats["goals_against"] or 0)

    home_wins = int(stats["home_wins"] or 0)
    away_wins = int(stats["away_wins"] or 0)

    win_percentage = (
        round(wins / played * 100, 2)
        if played else 0
    )

    st.divider()
    st.subheader(f"⚽ {selected_team_name}")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Matches Played", played)
    col2.metric("Wins", wins)
    col3.metric("Draws", draws)
    col4.metric("Losses", losses)

    col5, col6, col7, col8 = st.columns(4)

    col5.metric("Goals Scored", goals_for)
    col6.metric("Goals Conceded", goals_against)
    col7.metric("Win Percentage", f"{win_percentage}%")
    col8.metric("Goal Difference", goals_for - goals_against)

    st.divider()
    st.subheader("🏟️ Home vs Away Performance")

    col1, col2 = st.columns(2)

    col1.metric("Home Wins", home_wins)
    col2.metric("Away Wins", away_wins)

    home_away_df = pd.DataFrame({
        "Match Location": ["Home Wins", "Away Wins"],
        "Wins": [home_wins, away_wins]
    })

    st.bar_chart(
        home_away_df,
        x="Match Location",
        y="Wins",
        use_container_width=True
    )

    st.divider()
    st.subheader("📊 Goals Scored Across Seasons")

    goals_rows = run_query("""
        SELECT
            season_start_year,

            SUM(
                CASE WHEN home_team_id = :team
                THEN home_goals_ft ELSE away_goals_ft END
            ) AS goals_scored,

            SUM(
                CASE WHEN home_team_id = :team
                THEN away_goals_ft ELSE home_goals_ft END
            ) AS goals_conceded

        FROM fact_match

        WHERE (home_team_id = :team OR away_team_id = :team)
          AND is_finished = 1
          AND home_goals_ft IS NOT NULL
          AND away_goals_ft IS NOT NULL
          AND (
              :season IS NULL
              OR season_start_year = :season
          )

        GROUP BY season_start_year
        ORDER BY season_start_year
    """, {
        "team": selected_team,
        "season": season_filter
    })

    if goals_rows:

        goals_df = rows_to_dataframe(goals_rows)

        chart_df = goals_df.set_index("season_start_year")

        st.line_chart(
            chart_df[["goals_scored", "goals_conceded"]],
            use_container_width=True
        )

        st.dataframe(
            goals_df,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No seasonal goal data available.")

    st.divider()
    st.subheader("⚽ Recent Match Results")

    recent_rows = run_query("""
        SELECT
            fm.kickoff_utc,
            fm.season_start_year,
            fm.matchday,
            home.team_name AS home_team,
            away.team_name AS away_team,
            fm.home_goals_ft,
            fm.away_goals_ft,

            CASE
                WHEN fm.home_team_id = :team
                     AND fm.home_goals_ft > fm.away_goals_ft
                    THEN 'Win'

                WHEN fm.away_team_id = :team
                     AND fm.away_goals_ft > fm.home_goals_ft
                    THEN 'Win'

                WHEN fm.home_goals_ft = fm.away_goals_ft
                    THEN 'Draw'

                ELSE 'Loss'
            END AS team_result

        FROM fact_match AS fm

        JOIN dim_team AS home
            ON fm.home_team_id = home.team_id

        JOIN dim_team AS away
            ON fm.away_team_id = away.team_id

        WHERE (fm.home_team_id = :team
               OR fm.away_team_id = :team)
          AND fm.is_finished = 1
          AND fm.home_goals_ft IS NOT NULL
          AND fm.away_goals_ft IS NOT NULL
          AND (
              :season IS NULL
              OR fm.season_start_year = :season
          )

        ORDER BY fm.kickoff_utc DESC
        LIMIT 10
    """, {
        "team": selected_team,
        "season": season_filter
    })

    if recent_rows:
        recent_df = rows_to_dataframe(recent_rows)

        st.dataframe(
            recent_df,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No recent match results available.")


# =========================================================
# PAGE 3: MATCH PREDICTOR
# =========================================================

elif page == "Match Predictor":

    st.header("🔮 Match Predictor")

    st.write(
        "Predict match outcomes using Elo ratings "
        "and your calibrated probability model."
    )

    st.info(
        "Model-based estimates, not guaranteed match outcomes."
    )

    parameter_path = Path(
        "data/processed/prediction_parameters.json"
    )

    if not parameter_path.exists():
        st.error("Prediction parameters were not found.")
        st.stop()

    try:
        with open(parameter_path, "r") as file:
            prediction_parameters = json.load(file)

        home_bonus = float(
            prediction_parameters["home_adjustment"]
        )

        draw_parameter = float(
            prediction_parameters["draw_parameter"]
        )

    except (KeyError, ValueError, json.JSONDecodeError) as error:
        st.error(f"Could not read model parameters: {error}")
        st.stop()

    league_options = load_leagues()

    if not league_options:
        st.warning("No leagues found.")
        st.stop()

    selected_league_name = st.selectbox(
        "Select League",
        list(league_options.keys()),
        key="predictor_league"
    )

    selected_league = league_options[selected_league_name]

    teams = run_query("""
        SELECT DISTINCT
            dt.team_id,
            dt.team_name

        FROM dim_team AS dt

        JOIN fact_match AS fm
            ON dt.team_id = fm.home_team_id
            OR dt.team_id = fm.away_team_id

        WHERE fm.league_shortcut = :league

        ORDER BY dt.team_name
    """, {"league": selected_league})

    if len(teams) < 2:
        st.warning("At least two teams are required.")
        st.stop()

    team_options = {
        row.team_name: row.team_id for row in teams
    }

    team_names = list(team_options.keys())

    col1, col2 = st.columns(2)

    with col1:
        home_team_name = st.selectbox(
            "Home Team",
            team_names,
            key="predictor_home"
        )

    away_team_options = [
        name for name in team_names
        if name != home_team_name
    ]

    with col2:
        away_team_name = st.selectbox(
            "Away Team",
            away_team_options,
            key="predictor_away"
        )

    home_team_id = team_options[home_team_name]
    away_team_id = team_options[away_team_name]

    home_elo_data = get_latest_elo(home_team_id)
    away_elo_data = get_latest_elo(away_team_id)

    if home_elo_data is None or away_elo_data is None:
        st.error(
            "Elo rating data is unavailable for one or both teams."
        )
        st.stop()

    home_elo = float(home_elo_data["rating_after"])
    away_elo = float(away_elo_data["rating_after"])

    st.divider()
    st.subheader("📊 Team Elo Ratings")

    col1, col2 = st.columns(2)

    col1.metric(f"{home_team_name} Elo", round(home_elo, 2))
    col2.metric(f"{away_team_name} Elo", round(away_elo, 2))

    probabilities = predict_match(
        home_elo,
        away_elo,
        home_bonus,
        draw_parameter
    )

    home_probability, draw_probability, away_probability = (
        probabilities
    )

    st.divider()
    st.subheader("⚽ Predicted Match Outcome")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        f"{home_team_name} Win",
        f"{home_probability * 100:.2f}%"
    )

    col2.metric(
        "Draw",
        f"{draw_probability * 100:.2f}%"
    )

    col3.metric(
        f"{away_team_name} Win",
        f"{away_probability * 100:.2f}%"
    )

    prediction_df = pd.DataFrame({
        "Outcome": [
            f"{home_team_name} Win",
            "Draw",
            f"{away_team_name} Win"
        ],
        "Probability": [
            home_probability * 100,
            draw_probability * 100,
            away_probability * 100
        ]
    })

    st.bar_chart(
        prediction_df,
        x="Outcome",
        y="Probability",
        use_container_width=True
    )

    outcomes = [
        f"{home_team_name} Win",
        "Draw",
        f"{away_team_name} Win"
    ]

    st.success(
        "Most likely outcome: "
        + outcomes[probabilities.index(max(probabilities))]
    )

    st.divider()
    st.subheader("ℹ️ Model Information")

    col1, col2 = st.columns(2)

    col1.metric("Home Advantage", round(home_bonus, 3))
    col2.metric("Draw Parameter", round(draw_parameter, 5))

    st.write("""
    **Prediction methodology**

    - Latest stored Elo ratings.
    - Calibrated home advantage.
    - Calibrated draw parameter.
    - Training period: 2010–2018.
    - Testing period: 2019–2025.
    """)

    st.caption(
        "Predictions do not include live injuries, lineups "
        "or real-time match conditions."
    )


# =========================================================
# PAGE 4: TITLE RACE
# CORRECTED TO MATCH YOUR ACTUAL MYSQL SCHEMA
# =========================================================

elif page == "Title Race":

    st.header("🏆 Bundesliga Title Race Simulator")

    st.write(
        "Explore championship, top-four and relegation "
        "probabilities using Monte Carlo season simulations."
    )

    st.info(
        "Results are based on simulation runs stored "
        "in your MySQL sim_results table."
    )

    league_options = load_leagues()

    if not league_options:
        st.warning("No leagues found.")
        st.stop()

    selected_league_name = st.selectbox(
        "Select League",
        list(league_options.keys()),
        key="title_league"
    )

    selected_league = league_options[selected_league_name]

    seasons = run_query("""
        SELECT DISTINCT season_start_year
        FROM sim_results
        WHERE league_shortcut = :league
        ORDER BY season_start_year DESC
    """, {"league": selected_league})

    if not seasons:
        st.warning(
            "No simulation results found. "
            "Run the season simulator first."
        )
        st.stop()

    season_options = [
        row.season_start_year for row in seasons
    ]

    selected_season = st.selectbox(
        "Select Season",
        season_options,
        key="title_season"
    )

    # ACTUAL COLUMN: as_of_matchday

    cutoffs = run_query("""
        SELECT DISTINCT as_of_matchday
        FROM sim_results
        WHERE league_shortcut = :league
          AND season_start_year = :season
        ORDER BY as_of_matchday DESC
    """, {
        "league": selected_league,
        "season": selected_season
    })

    if not cutoffs:
        st.warning("No simulation cutoffs available.")
        st.stop()

    cutoff_options = [
        row.as_of_matchday for row in cutoffs
    ]

    selected_cutoff = st.selectbox(
        "Select Simulation Matchday Cutoff",
        cutoff_options,
        key="title_cutoff"
    )

    # ACTUAL COLUMNS:
    # p_title, p_top4, p_relegation, n_sims

    simulation_rows = run_query("""
        SELECT
            sr.team_id,
            dt.team_name,
            sr.expected_points,
            sr.p_title,
            sr.p_top4,
            sr.p_relegation,
            sr.n_sims,
            sr.run_at

        FROM sim_results AS sr

        JOIN dim_team AS dt
            ON dt.team_id = sr.team_id

        WHERE sr.league_shortcut = :league
          AND sr.season_start_year = :season
          AND sr.as_of_matchday = :cutoff

          AND sr.run_at = (
              SELECT MAX(run_at)
              FROM sim_results
              WHERE league_shortcut = :league
                AND season_start_year = :season
                AND as_of_matchday = :cutoff
          )

        ORDER BY
            sr.p_title DESC,
            sr.expected_points DESC
    """, {
        "league": selected_league,
        "season": selected_season,
        "cutoff": selected_cutoff
    })

    if not simulation_rows:
        st.warning("No simulation results available.")
        st.stop()

    sim_df = rows_to_dataframe(simulation_rows)

    # Convert probabilities to numeric values

    probability_columns = [
        "p_title",
        "p_top4",
        "p_relegation"
    ]

    for column in probability_columns:
        sim_df[column] = pd.to_numeric(
            sim_df[column],
            errors="coerce"
        )

    # Convert fractions to percentages

    sim_df["Title Chance (%)"] = sim_df["p_title"] * 100

    sim_df["Top 4 Chance (%)"] = sim_df["p_top4"] * 100

    sim_df["Relegation Chance (%)"] = (
        sim_df["p_relegation"] * 100
    )

    sim_df["Expected Points"] = sim_df["expected_points"]

    leader = sim_df.iloc[0]

    total_simulations = int(sim_df["n_sims"].iloc[0])

    st.divider()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Leading Title Contender",
        leader["team_name"]
    )

    col2.metric(
        "Title Probability",
        f"{leader['Title Chance (%)']:.2f}%"
    )

    col3.metric(
        "Teams Simulated",
        len(sim_df)
    )

    col4.metric(
        "Simulation Runs",
        f"{total_simulations:,}"
    )

    st.caption(
        f"Season: {selected_season}/"
        f"{selected_season + 1} | "
        f"Simulation after matchday {selected_cutoff}"
    )

    st.divider()
    st.subheader("🏆 Championship Probability")

    title_chart = sim_df[
        ["team_name", "Title Chance (%)"]
    ].set_index("team_name")

    st.bar_chart(
        title_chart,
        horizontal=True,
        use_container_width=True
    )

    st.divider()
    st.subheader("⭐ Top Four Qualification Probability")

    top4_chart = sim_df[
        ["team_name", "Top 4 Chance (%)"]
    ].set_index("team_name")

    st.bar_chart(
        top4_chart,
        horizontal=True,
        use_container_width=True
    )

    st.divider()
    st.subheader("⚠️ Relegation Probability")

    relegation_chart = sim_df[
        ["team_name", "Relegation Chance (%)"]
    ].sort_values(
        "Relegation Chance (%)",
        ascending=False
    ).set_index("team_name")

    st.bar_chart(
        relegation_chart,
        horizontal=True,
        use_container_width=True
    )

    st.divider()
    st.subheader("📊 Expected Final Points")

    points_chart = sim_df[
        ["team_name", "Expected Points"]
    ].sort_values(
        "Expected Points",
        ascending=False
    ).set_index("team_name")

    st.bar_chart(
        points_chart,
        horizontal=True,
        use_container_width=True
    )

    st.divider()
    st.subheader("📋 Complete Simulation Results")

    display_df = sim_df[
        [
            "team_name",
            "Expected Points",
            "Title Chance (%)",
            "Top 4 Chance (%)",
            "Relegation Chance (%)",
            "n_sims"
        ]
    ].copy()

    display_df = display_df.rename(columns={
        "team_name": "Team",
        "n_sims": "Simulation Runs"
    })

    st.dataframe(
        display_df.style.format({
            "Expected Points": "{:.2f}",
            "Title Chance (%)": "{:.2f}%",
            "Top 4 Chance (%)": "{:.2f}%",
            "Relegation Chance (%)": "{:.2f}%"
        }),
        use_container_width=True,
        hide_index=True
    )

    st.divider()
    st.subheader("ℹ️ Simulation Information")

    st.write(
        f"""
        - League: {selected_league_name}
        - Season: {selected_season}/{selected_season + 1}
        - Matchday cutoff: {selected_cutoff}
        - Teams simulated: {len(sim_df)}
        - Monte Carlo simulations: {total_simulations:,}
        - Latest simulation run: {sim_df['run_at'].iloc[0]}
        """
    )

    st.caption(
        "Probabilities are estimates from the stored "
        "Monte Carlo simulation, not guaranteed outcomes."
    )


# =========================================================
# PAGE 5: HOME ADVANTAGE LAB
# =========================================================

elif page == "Home Advantage Lab":

    st.header("🏟️ Home Advantage Lab")

    st.write(
        "Investigate whether playing at home provides "
        "a measurable advantage in Bundesliga football."
    )

    st.info(
        "Compare home wins, draws, away wins and goal "
        "differences across leagues and seasons."
    )

    league_options = load_leagues()

    if not league_options:
        st.warning("No leagues found.")
        st.stop()

    selected_league_name = st.selectbox(
        "Select League",
        ["Both Leagues"] + list(league_options.keys()),
        key="home_advantage_league"
    )

    if selected_league_name == "Both Leagues":
        selected_league = None
    else:
        selected_league = league_options[selected_league_name]

    # -----------------------------------------------------
    # OVERALL HOME ADVANTAGE
    # -----------------------------------------------------

    st.divider()
    st.subheader("📊 Overall Match Outcome Distribution")

    overall_rows = run_query("""
        SELECT
            COUNT(*) AS total_matches,

            SUM(
                CASE WHEN home_goals_ft > away_goals_ft
                THEN 1 ELSE 0 END
            ) AS home_wins,

            SUM(
                CASE WHEN home_goals_ft = away_goals_ft
                THEN 1 ELSE 0 END
            ) AS draws,

            SUM(
                CASE WHEN home_goals_ft < away_goals_ft
                THEN 1 ELSE 0 END
            ) AS away_wins,

            ROUND(
                100.0 * AVG(
                    CASE WHEN home_goals_ft > away_goals_ft
                    THEN 1.0 ELSE 0.0 END
                ), 2
            ) AS home_win_percentage,

            ROUND(
                100.0 * AVG(
                    CASE WHEN home_goals_ft = away_goals_ft
                    THEN 1.0 ELSE 0.0 END
                ), 2
            ) AS draw_percentage,

            ROUND(
                100.0 * AVG(
                    CASE WHEN home_goals_ft < away_goals_ft
                    THEN 1.0 ELSE 0.0 END
                ), 2
            ) AS away_win_percentage,

            ROUND(AVG(home_goals_ft), 2)
                AS average_home_goals,

            ROUND(AVG(away_goals_ft), 2)
                AS average_away_goals,

            ROUND(
                AVG(home_goals_ft - away_goals_ft), 2
            ) AS average_goal_advantage

        FROM fact_match

        WHERE is_finished = 1
          AND home_goals_ft IS NOT NULL
          AND away_goals_ft IS NOT NULL
          AND (
              :league IS NULL
              OR league_shortcut = :league
          )
    """, {"league": selected_league})

    overall = dict(overall_rows[0]._mapping)

    total_matches = int(overall["total_matches"] or 0)

    if total_matches == 0:
        st.warning("No completed match data available.")
        st.stop()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Matches", f"{total_matches:,}")

    col2.metric(
        "Home Win Rate",
        f"{overall['home_win_percentage']}%"
    )

    col3.metric(
        "Draw Rate",
        f"{overall['draw_percentage']}%"
    )

    col4.metric(
        "Away Win Rate",
        f"{overall['away_win_percentage']}%"
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Average Home Goals",
        overall["average_home_goals"]
    )

    col2.metric(
        "Average Away Goals",
        overall["average_away_goals"]
    )

    col3.metric(
        "Average Goal Advantage",
        overall["average_goal_advantage"]
    )

    # -----------------------------------------------------
    # OUTCOME DISTRIBUTION
    # -----------------------------------------------------

    st.divider()
    st.subheader("⚽ Home vs Draw vs Away Wins")

    outcome_df = pd.DataFrame({
        "Outcome": ["Home Wins", "Draws", "Away Wins"],
        "Matches": [
            overall["home_wins"],
            overall["draws"],
            overall["away_wins"]
        ]
    })

    st.bar_chart(
        outcome_df,
        x="Outcome",
        y="Matches",
        use_container_width=True
    )

    # -----------------------------------------------------
    # SEASONAL ANALYSIS
    # -----------------------------------------------------

    st.divider()
    st.subheader("📈 Home Advantage Across Seasons")

    seasonal_rows = run_query("""
        SELECT
            league_shortcut,
            season_start_year,
            COUNT(*) AS total_matches,

            ROUND(
                100.0 * AVG(
                    CASE WHEN home_goals_ft > away_goals_ft
                    THEN 1.0 ELSE 0.0 END
                ), 2
            ) AS home_win_percentage,

            ROUND(
                100.0 * AVG(
                    CASE WHEN home_goals_ft = away_goals_ft
                    THEN 1.0 ELSE 0.0 END
                ), 2
            ) AS draw_percentage,

            ROUND(
                100.0 * AVG(
                    CASE WHEN home_goals_ft < away_goals_ft
                    THEN 1.0 ELSE 0.0 END
                ), 2
            ) AS away_win_percentage,

            ROUND(AVG(home_goals_ft), 2)
                AS average_home_goals,

            ROUND(AVG(away_goals_ft), 2)
                AS average_away_goals,

            ROUND(
                AVG(home_goals_ft - away_goals_ft), 2
            ) AS average_goal_advantage

        FROM fact_match

        WHERE is_finished = 1
          AND home_goals_ft IS NOT NULL
          AND away_goals_ft IS NOT NULL
          AND (
              :league IS NULL
              OR league_shortcut = :league
          )

        GROUP BY
            league_shortcut,
            season_start_year

        ORDER BY
            season_start_year,
            league_shortcut
    """, {"league": selected_league})

    if seasonal_rows:

        seasonal_df = rows_to_dataframe(seasonal_rows)

        seasonal_df["League Season"] = (
            seasonal_df["league_shortcut"]
            + " "
            + seasonal_df["season_start_year"].astype(str)
        )

        chart_df = seasonal_df.set_index("League Season")

        st.line_chart(
            chart_df[
                [
                    "home_win_percentage",
                    "draw_percentage",
                    "away_win_percentage"
                ]
            ],
            use_container_width=True
        )

        st.dataframe(
            seasonal_df,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No seasonal results available.")

    # -----------------------------------------------------
    # EMPTY STADIUM COMPARISON
    # -----------------------------------------------------

    st.divider()
    st.subheader("🏟️ Empty Stadium Season Analysis")

    st.write(
        "Compare the 2019, 2020 and 2021 season datasets. "
        "The 2020 label represents the 2020/21 season."
    )

    empty_stadium_rows = run_query("""
        SELECT
            league_shortcut,
            season_start_year,
            COUNT(*) AS total_matches,

            ROUND(
                100.0 * AVG(
                    CASE WHEN home_goals_ft > away_goals_ft
                    THEN 1.0 ELSE 0.0 END
                ), 2
            ) AS home_win_percentage,

            ROUND(
                100.0 * AVG(
                    CASE WHEN home_goals_ft < away_goals_ft
                    THEN 1.0 ELSE 0.0 END
                ), 2
            ) AS away_win_percentage,

            ROUND(
                AVG(home_goals_ft - away_goals_ft), 2
            ) AS average_goal_advantage

        FROM fact_match

        WHERE season_start_year IN (2019, 2020, 2021)
          AND is_finished = 1
          AND home_goals_ft IS NOT NULL
          AND away_goals_ft IS NOT NULL
          AND (
              :league IS NULL
              OR league_shortcut = :league
          )

        GROUP BY
            league_shortcut,
            season_start_year

        ORDER BY
            season_start_year,
            league_shortcut
    """, {"league": selected_league})

    if empty_stadium_rows:

        empty_df = rows_to_dataframe(empty_stadium_rows)

        empty_df["League Season"] = (
            empty_df["league_shortcut"]
            + " "
            + empty_df["season_start_year"].astype(str)
        )

        empty_chart = empty_df.set_index("League Season")

        st.line_chart(
            empty_chart[
                [
                    "home_win_percentage",
                    "away_win_percentage"
                ]
            ],
            use_container_width=True
        )

        st.dataframe(
            empty_df,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No data available for the selected seasons.")

    # -----------------------------------------------------
    # HOME VS AWAY GOALS
    # -----------------------------------------------------

    st.divider()
    st.subheader("⚽ Home Goals vs Away Goals")

    goal_rows = run_query("""
        SELECT
            league_shortcut,

            SUM(home_goals_ft) AS total_home_goals,
            SUM(away_goals_ft) AS total_away_goals,

            ROUND(AVG(home_goals_ft), 2)
                AS average_home_goals,

            ROUND(AVG(away_goals_ft), 2)
                AS average_away_goals

        FROM fact_match

        WHERE is_finished = 1
          AND home_goals_ft IS NOT NULL
          AND away_goals_ft IS NOT NULL
          AND (
              :league IS NULL
              OR league_shortcut = :league
          )

        GROUP BY league_shortcut
    """, {"league": selected_league})

    if goal_rows:

        goal_df = rows_to_dataframe(goal_rows)

        st.dataframe(
            goal_df,
            use_container_width=True,
            hide_index=True
        )

        goal_chart_df = pd.DataFrame({
            "Location": ["Home", "Away"],
            "Average Goals": [
                overall["average_home_goals"],
                overall["average_away_goals"]
            ]
        })

        st.bar_chart(
            goal_chart_df,
            x="Location",
            y="Average Goals",
            use_container_width=True
        )

    st.divider()
    st.subheader("ℹ️ Analysis Notes")

    st.write("""
    **How to interpret this analysis**

    - Home Win Rate: Percentage of matches won by the home team.
    - Draw Rate: Percentage of matches ending in a draw.
    - Away Win Rate: Percentage of matches won by the away team.
    - Average Goal Advantage: Average home goals minus average away goals.
    - Empty Stadium Comparison: Compares season labels 2019, 2020 and 2021.

    These are descriptive comparisons. They do not prove that
    stadium attendance alone caused differences in match results.
    """)

    st.caption(
        "Data source: OpenLigaDB | "
        "Analysis based on completed matches stored in MySQL."
    )

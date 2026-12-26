
import streamlit as st
import pandas as pd
from sqlalchemy import text, inspect
from src.db_connection import engine

st.set_page_config(
    page_title="Title Race",
    page_icon="🏆",
    layout="wide"
)

st.title("🏆 Bundesliga Title Race")
st.caption("Season simulation results and team championship probabilities")

try:
    inspector = inspect(engine)

    # Detect the team-name column automatically
    team_columns = [
        column["name"]
        for column in inspector.get_columns("dim_team")
    ]

    possible_names = [
        "team_name", "name", "team", "club_name"
    ]

    team_name_column = next(
        (name for name in possible_names if name in team_columns),
        None
    )

    if team_name_column:
        team_label = f"t.`{team_name_column}`"
        join_clause = "LEFT JOIN dim_team t ON s.team_id = t.team_id"
    else:
        team_label = "CAST(s.team_id AS CHAR)"
        join_clause = ""

    # Available simulation combinations
    options_query = """
    SELECT DISTINCT
        league_shortcut,
        season_start_year,
        as_of_matchday
    FROM sim_results
    ORDER BY league_shortcut, season_start_year, as_of_matchday
    """

    options_df = pd.read_sql(text(options_query), engine)

    if options_df.empty:
        st.warning(
            "No simulation results found. Run the season simulator first."
        )
        st.stop()

    # Filters
    col1, col2, col3 = st.columns(3)

    with col1:
        leagues = sorted(options_df["league_shortcut"].unique())
        selected_league = st.selectbox("League", leagues)

    league_options = options_df[
        options_df["league_shortcut"] == selected_league
    ]

    with col2:
        seasons = sorted(
            league_options["season_start_year"].unique(),
            reverse=True
        )
        selected_season = st.selectbox("Season", seasons)

    season_options = league_options[
        league_options["season_start_year"] == selected_season
    ]

    with col3:
        matchdays = sorted(
            season_options["as_of_matchday"].unique()
        )
        selected_matchday = st.selectbox(
            "Simulation Matchday",
            matchdays
        )

    # Fetch latest simulation run for selected filters
    query = f"""
    SELECT
        s.team_id,
        {team_label} AS team_name,
        s.expected_points,
        s.p_title,
        s.p_top4,
        s.p_relegation,
        s.n_sims,
        s.run_at
    FROM sim_results s
    {join_clause}
    WHERE s.league_shortcut = :league
      AND s.season_start_year = :season
      AND s.as_of_matchday = :matchday
      AND s.run_at = (
          SELECT MAX(run_at)
          FROM sim_results
          WHERE league_shortcut = :league
            AND season_start_year = :season
            AND as_of_matchday = :matchday
      )
    ORDER BY s.p_title DESC
    """

    df = pd.read_sql(
        text(query),
        engine,
        params={
            "league": selected_league,
            "season": int(selected_season),
            "matchday": int(selected_matchday)
        }
    )

    if df.empty:
        st.warning("No simulation results available for this selection.")
        st.stop()

    # Convert probability columns to percentages
    probability_columns = [
        "p_title", "p_top4", "p_relegation"
    ]

    for column in probability_columns:
        df[column] = pd.to_numeric(df[column]) * 100

    df["expected_points"] = pd.to_numeric(df["expected_points"])

    # Key metrics
    leader = df.iloc[0]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Teams Simulated", len(df))
    col2.metric("Title Favourite", leader["team_name"])
    col3.metric("Title Probability", f"{leader['p_title']:.2f}%")
    col4.metric("Simulations", f"{int(df['n_sims'].max()):,}")

    st.divider()

    # Title probability
    st.subheader("🏆 Championship Probability")

    title_chart = df[["team_name", "p_title"]].set_index("team_name")
    st.bar_chart(title_chart)

    st.divider()

    # Top four probabilities
    st.subheader("⭐ Top 4 Qualification Probability")

    top4_chart = df[["team_name", "p_top4"]].set_index("team_name")
    st.bar_chart(top4_chart)

    st.divider()

    # Relegation probability
    st.subheader("⚠️ Relegation Probability")

    relegation_df = df.sort_values(
        "p_relegation",
        ascending=False
    )

    relegation_chart = relegation_df[
        ["team_name", "p_relegation"]
    ].set_index("team_name")

    st.bar_chart(relegation_chart)

    st.divider()

    # Expected points
    st.subheader("📈 Expected Final Points")

    points_chart = df[
        ["team_name", "expected_points"]
    ].sort_values(
        "expected_points",
        ascending=False
    ).set_index("team_name")

    st.bar_chart(points_chart)

    st.divider()

    # Full simulation table
    st.subheader("Complete Simulation Results")

    display_df = df.copy()

    display_df = display_df.rename(columns={
        "team_name": "Team",
        "expected_points": "Expected Points",
        "p_title": "Title Probability (%)",
        "p_top4": "Top 4 Probability (%)",
        "p_relegation": "Relegation Probability (%)",
        "n_sims": "Simulations",
        "run_at": "Simulation Run"
    })

    st.dataframe(
        display_df.drop(columns=["team_id"]),
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Probabilities are based on stored Monte Carlo simulation results. "
        "They are model estimates, not guaranteed outcomes."
    )

except Exception as e:
    st.error(f"Unable to load Title Race data: {e}")

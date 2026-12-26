
import streamlit as st
import pandas as pd
from sqlalchemy import text
from src.db_connection import engine

st.set_page_config(
    page_title="Home Advantage Lab",
    page_icon="🏟️",
    layout="wide"
)

st.title("🏟️ Home Advantage Lab")
st.caption("Analysing the impact of playing at home in Bundesliga football")

query = """
SELECT
    home_goals_ft,
    away_goals_ft
FROM fact_match
WHERE is_finished = 1
  AND home_goals_ft IS NOT NULL
  AND away_goals_ft IS NOT NULL
"""

try:
    df = pd.read_sql(text(query), engine)

    if df.empty:
        st.warning("No completed match data found.")
        st.stop()

    df["home_goals"] = pd.to_numeric(df["home_goals_ft"])
    df["away_goals"] = pd.to_numeric(df["away_goals_ft"])

    df["result"] = "Draw"
    df.loc[df["home_goals"] > df["away_goals"], "result"] = "Home Win"
    df.loc[df["home_goals"] < df["away_goals"], "result"] = "Away Win"

    total = len(df)

    home_wins = (df["result"] == "Home Win").sum()
    draws = (df["result"] == "Draw").sum()
    away_wins = (df["result"] == "Away Win").sum()

    home_win_rate = home_wins / total
    draw_rate = draws / total
    away_win_rate = away_wins / total

    avg_home_goals = df["home_goals"].mean()
    avg_away_goals = df["away_goals"].mean()

    # Main metrics
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Matches", f"{total:,}")
    col2.metric("Home Win Rate", f"{home_win_rate:.1%}")
    col3.metric("Away Win Rate", f"{away_win_rate:.1%}")
    col4.metric("Draw Rate", f"{draw_rate:.1%}")

    st.divider()

    # Goal scoring comparison
    st.subheader("Goal Scoring Comparison")

    col1, col2 = st.columns(2)

    col1.metric("Average Home Goals", f"{avg_home_goals:.2f}")
    col2.metric("Average Away Goals", f"{avg_away_goals:.2f}")

    goals = pd.DataFrame({
        "Venue": ["Home", "Away"],
        "Average Goals": [avg_home_goals, avg_away_goals]
    })

    st.bar_chart(goals.set_index("Venue"))

    st.divider()

    # Match outcome distribution
    st.subheader("Match Outcome Distribution")

    outcomes = pd.DataFrame({
        "Outcome": ["Home Win", "Draw", "Away Win"],
        "Matches": [home_wins, draws, away_wins]
    })

    col1, col2 = st.columns(2)

    with col1:
        st.bar_chart(outcomes.set_index("Outcome"))

    with col2:
        st.dataframe(
            outcomes,
            use_container_width=True,
            hide_index=True
        )

    st.divider()

    # Home advantage analysis
    st.subheader("Home Advantage Analysis")

    goal_difference = avg_home_goals - avg_away_goals

    st.metric(
        "Average Home Goal Advantage",
        f"{goal_difference:+.2f} goals per match"
    )

    if goal_difference > 0:
        st.success(
            f"Home teams score {goal_difference:.2f} more goals per match "
            "than away teams on average."
        )
    elif goal_difference < 0:
        st.info(
            f"Away teams score {abs(goal_difference):.2f} more goals per match "
            "than home teams on average."
        )
    else:
        st.info("Average home and away goals are equal.")

    st.caption(
        "This is a descriptive analysis of historical completed matches. "
        "It does not establish that playing at home causes better performance."
    )

except Exception as e:
    st.error(f"Unable to load Home Advantage data: {e}")

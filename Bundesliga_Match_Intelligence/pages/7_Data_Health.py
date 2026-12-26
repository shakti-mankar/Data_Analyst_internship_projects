
import streamlit as st
import pandas as pd
from sqlalchemy import text, inspect
from src.db_connection import engine

st.set_page_config(
    page_title="Data Health",
    page_icon="🩺",
    layout="wide"
)

st.title("🩺 Data Health")
st.caption("Monitoring Bundesliga database quality and reliability")

try:
    inspector = inspect(engine)
    tables = inspector.get_table_names()

    # Database table overview
    st.subheader("Database Overview")

    table_data = []

    for table in tables:
        count_query = text(f"SELECT COUNT(*) FROM `{table}`")
        with engine.connect() as connection:
            count = connection.execute(count_query).scalar()

        table_data.append({
            "Table": table,
            "Total Records": count
        })

    table_df = pd.DataFrame(table_data)

    total_records = table_df["Total Records"].sum() if not table_df.empty else 0

    col1, col2, col3 = st.columns(3)

    col1.metric("Database Tables", len(tables))
    col2.metric("Total Records", f"{total_records:,}")
    col3.metric(
        "Fact Matches",
        f"{int(table_df.loc[table_df['Table'] == 'fact_match', 'Total Records'].iloc[0]):,}"
        if "fact_match" in table_df["Table"].values
        else "Not found"
    )

    st.dataframe(
        table_df,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # Fact match data quality
    st.subheader("Match Data Quality Checks")

    if "fact_match" not in tables:
        st.warning("fact_match table was not found.")
        st.stop()

    checks = []

    def run_check(name, query, issue_description):
        with engine.connect() as connection:
            result = connection.execute(text(query)).scalar()

        result = int(result or 0)

        checks.append({
            "Check": name,
            "Problem Records": result,
            "Status": "PASS" if result == 0 else "WARNING",
            "Description": issue_description
        })

    run_check(
        "Duplicate Match IDs",
        """
        SELECT COUNT(*) FROM (
            SELECT match_id
            FROM fact_match
            GROUP BY match_id
            HAVING COUNT(*) > 1
        ) AS duplicates
        """,
        "Match IDs appearing more than once."
    )

    run_check(
        "Missing Team IDs",
        """
        SELECT COUNT(*)
        FROM fact_match
        WHERE home_team_id IS NULL
           OR away_team_id IS NULL
        """,
        "Matches without a home or away team."
    )

    run_check(
        "Same Home and Away Team",
        """
        SELECT COUNT(*)
        FROM fact_match
        WHERE home_team_id = away_team_id
        """,
        "Matches where both team IDs are identical."
    )

    run_check(
        "Missing Kickoff Dates",
        """
        SELECT COUNT(*)
        FROM fact_match
        WHERE kickoff_utc IS NULL
        """,
        "Matches without a kickoff date."
    )

    run_check(
        "Finished Matches Missing Scores",
        """
        SELECT COUNT(*)
        FROM fact_match
        WHERE is_finished = 1
          AND (
              home_goals_ft IS NULL
              OR away_goals_ft IS NULL
          )
        """,
        "Completed matches without full-time scores."
    )

    run_check(
        "Negative Full-Time Scores",
        """
        SELECT COUNT(*)
        FROM fact_match
        WHERE home_goals_ft < 0
           OR away_goals_ft < 0
        """,
        "Matches with negative full-time goals."
    )

    run_check(
        "Invalid Matchday",
        """
        SELECT COUNT(*)
        FROM fact_match
        WHERE matchday < 1
        """,
        "Matches with an invalid matchday."
    )

    quality_df = pd.DataFrame(checks)

    passed = (quality_df["Status"] == "PASS").sum()
    warnings = (quality_df["Status"] == "WARNING").sum()

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Checks", len(checks))
    col2.metric("Passed Checks", int(passed))
    col3.metric("Warnings", int(warnings))

    st.dataframe(
        quality_df,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # Detailed table inspection
    st.subheader("Table Structure")

    selected_table = st.selectbox(
        "Select a database table",
        tables
    )

    columns = inspector.get_columns(selected_table)

    structure_df = pd.DataFrame([
        {
            "Column": column["name"],
            "Data Type": str(column["type"]),
            "Nullable": column["nullable"],
            "Primary Key": column.get("primary_key", False)
        }
        for column in columns
    ])

    st.dataframe(
        structure_df,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    if warnings == 0:
        st.success("All selected match data quality checks passed.")
    else:
        st.warning(
            f"{warnings} data quality check(s) need attention. "
            "Review the results above."
        )

except Exception as e:
    st.error(f"Unable to load Data Health information: {e}")

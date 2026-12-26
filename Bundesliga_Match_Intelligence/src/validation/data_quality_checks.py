
from sqlalchemy import text

from src.db_connection import engine


# ============================================================
# 1. DATA QUALITY CHECK DEFINITIONS
# ============================================================

CHECKS = [

    {
        "name": "Duplicate match IDs",
        "query": """
            SELECT COUNT(*)
            FROM (
                SELECT match_id
                FROM fact_match
                GROUP BY match_id
                HAVING COUNT(*) > 1
            ) duplicates
        """
    },

    {
        "name": "Missing home team IDs",
        "query": """
            SELECT COUNT(*)
            FROM fact_match
            WHERE home_team_id IS NULL
        """
    },

    {
        "name": "Missing away team IDs",
        "query": """
            SELECT COUNT(*)
            FROM fact_match
            WHERE away_team_id IS NULL
        """
    },

    {
        "name": "Home team equals away team",
        "query": """
            SELECT COUNT(*)
            FROM fact_match
            WHERE home_team_id = away_team_id
        """
    },

    {
        "name": "Negative home scores",
        "query": """
            SELECT COUNT(*)
            FROM fact_match
            WHERE home_goals_ft < 0
        """
    },

    {
        "name": "Negative away scores",
        "query": """
            SELECT COUNT(*)
            FROM fact_match
            WHERE away_goals_ft < 0
        """
    },

    {
        "name": "Incomplete full-time score pairs",
        "query": """
            SELECT COUNT(*)
            FROM fact_match
            WHERE
                (home_goals_ft IS NULL AND away_goals_ft IS NOT NULL)
                OR
                (home_goals_ft IS NOT NULL AND away_goals_ft IS NULL)
        """
    },

    {
        "name": "Invalid matchday values",
        "query": """
            SELECT COUNT(*)
            FROM fact_match
            WHERE matchday IS NULL OR matchday <= 0
        """
    },

    {
        "name": "Missing league identifiers",
        "query": """
            SELECT COUNT(*)
            FROM fact_match
            WHERE league_shortcut IS NULL
        """
    },

    {
        "name": "Home teams missing from dimension",
        "query": """
            SELECT COUNT(*)
            FROM fact_match fm
            LEFT JOIN dim_team dt
                ON fm.home_team_id = dt.team_id
            WHERE dt.team_id IS NULL
        """
    },

    {
        "name": "Away teams missing from dimension",
        "query": """
            SELECT COUNT(*)
            FROM fact_match fm
            LEFT JOIN dim_team dt
                ON fm.away_team_id = dt.team_id
            WHERE dt.team_id IS NULL
        """
    },

    {
        "name": "Matches with unknown leagues",
        "query": """
            SELECT COUNT(*)
            FROM fact_match fm
            LEFT JOIN dim_league dl
                ON fm.league_shortcut = dl.league_shortcut
            WHERE dl.league_shortcut IS NULL
        """
    },

    {
        "name": "Goals linked to missing matches",
        "query": """
            SELECT COUNT(*)
            FROM fact_goal fg
            LEFT JOIN fact_match fm
                ON fg.match_id = fm.match_id
            WHERE fm.match_id IS NULL
        """
    }

]


# ============================================================
# 2. RUN DATA QUALITY CHECKS
# ============================================================

def run_data_quality_checks():

    passed = 0
    failed = 0

    print("\n==========================================")
    print(" BUNDESLIGA DATA QUALITY CHECKS")
    print("==========================================\n")

    with engine.connect() as connection:

        for number, check in enumerate(CHECKS, start=1):

            result = connection.execute(
                text(check["query"])
            )

            issue_count = result.scalar() or 0

            if issue_count == 0:

                passed += 1

                print(
                    f"[PASS] {number}. {check['name']}"
                )

            else:

                failed += 1

                print(
                    f"[FAIL] {number}. {check['name']}"
                    f" | Issues found: {issue_count}"
                )

    print("\n==========================================")
    print(" DATA QUALITY SUMMARY")
    print("==========================================")

    print(f"Total checks: {len(CHECKS)}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")

    if failed > 0:

        raise ValueError(
            f"Data quality validation failed: "
            f"{failed} checks detected issues."
        )

    print("\nAll data quality checks passed.")

    return {
        "total": len(CHECKS),
        "passed": passed,
        "failed": failed
    }


# ============================================================
# 3. MAIN EXECUTION
# ============================================================

if __name__ == "__main__":

    run_data_quality_checks()

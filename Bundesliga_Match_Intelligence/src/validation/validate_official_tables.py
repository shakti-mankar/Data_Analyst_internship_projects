
import time
import requests

from sqlalchemy import text
from src.db_connection import engine


# ==========================================
# CONFIGURATION
# ==========================================

API_BASE_URL = "https://api.openligadb.de"

LEAGUES = ["bl1", "bl2"]

SEASONS = range(2010, 2026)

EXPECTED_MATCHES = 306

REQUEST_DELAY = 1


# ==========================================
# GET COMPUTED STANDINGS FROM MYSQL
# ==========================================

def get_computed_standings(connection, league, season):

    query = text("""
        WITH team_matches AS (

            SELECT
                home_team_id AS team_id,

                CASE
                    WHEN home_goals_ft > away_goals_ft THEN 3
                    WHEN home_goals_ft = away_goals_ft THEN 1
                    ELSE 0
                END AS points

            FROM fact_match

            WHERE league_shortcut = :league
              AND season_start_year = :season
              AND is_finished = TRUE

            UNION ALL

            SELECT
                away_team_id AS team_id,

                CASE
                    WHEN away_goals_ft > home_goals_ft THEN 3
                    WHEN away_goals_ft = home_goals_ft THEN 1
                    ELSE 0
                END AS points

            FROM fact_match

            WHERE league_shortcut = :league
              AND season_start_year = :season
              AND is_finished = TRUE
        )

        SELECT
            team_id,
            SUM(points) AS computed_points

        FROM team_matches

        GROUP BY team_id
    """)

    result = connection.execute(
        query,
        {
            "league": league,
            "season": season
        }
    ).mappings().all()

    return {
        int(row["team_id"]): int(row["computed_points"])
        for row in result
    }


# ==========================================
# CHECK SEASON COMPLETENESS
# ==========================================

def check_season_completeness(connection, league, season):

    query = text("""
        SELECT
            COUNT(*) AS total_matches,
            SUM(is_finished = TRUE) AS finished_matches

        FROM fact_match

        WHERE league_shortcut = :league
          AND season_start_year = :season
    """)

    result = connection.execute(
        query,
        {
            "league": league,
            "season": season
        }
    ).mappings().first()

    total = result["total_matches"] or 0
    finished = result["finished_matches"] or 0

    return total, finished


# ==========================================
# FETCH OFFICIAL OPENLIGADB TABLE
# ==========================================

def fetch_official_table(league, season):

    url = (
        f"{API_BASE_URL}/getbltable/"
        f"{league}/{season}"
    )

    try:

        response = requests.get(
            url,
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        if not isinstance(data, list) or not data:
            print("No official table available.")
            return None

        return data

    except requests.RequestException as error:

        print("API request failed:", error)
        return None

    except ValueError:

        print("Invalid JSON response from API.")
        return None


# ==========================================
# SAVE VALIDATION RESULTS
# ==========================================

def save_validation_results(
    connection,
    league,
    season,
    official_table,
    computed_standings
):

    insert_query = text("""
        INSERT INTO table_validation (
            league_shortcut,
            season_start_year,
            team_id,
            official_points,
            computed_points,
            points_diff
        )

        VALUES (
            :league,
            :season,
            :team_id,
            :official_points,
            :computed_points,
            :points_diff
        )

        ON DUPLICATE KEY UPDATE
            official_points = VALUES(official_points),
            computed_points = VALUES(computed_points),
            points_diff = VALUES(points_diff)
    """)

    records = []

    for team in official_table:

        team_id = team.get("teamInfoId")
        official_points = team.get("points")

        if team_id is None or official_points is None:
            continue

        team_id = int(team_id)
        official_points = int(official_points)

        computed_points = computed_standings.get(team_id)

        if computed_points is None:
            print(
                f"Warning: Team ID {team_id} "
                f"not found in computed standings."
            )
            continue

        records.append({
            "league": league,
            "season": season,
            "team_id": team_id,
            "official_points": official_points,
            "computed_points": computed_points,

            # Positive means our computed points are higher.
            "points_diff": (
                computed_points - official_points
            )
        })

    if records:
        connection.execute(insert_query, records)

    return records


# ==========================================
# VALIDATE ONE LEAGUE-SEASON
# ==========================================

def validate_season(connection, league, season):

    print(f"\nChecking {league.upper()} {season}/{season + 1}")

    total, finished = check_season_completeness(
        connection,
        league,
        season
    )

    print("Total matches:", total)
    print("Finished matches:", finished)

    # Validate only complete 306-match seasons.
    if total != EXPECTED_MATCHES or finished != EXPECTED_MATCHES:

        print("SKIPPED: Season is incomplete or has unexpected match count.")
        return

    official_table = fetch_official_table(
        league,
        season
    )

    if official_table is None:
        print("SKIPPED: Official table unavailable.")
        return

    computed_standings = get_computed_standings(
        connection,
        league,
        season
    )

    records = save_validation_results(
        connection,
        league,
        season,
        official_table,
        computed_standings
    )

    if not records:
        print("No comparable team records found.")
        return

    mismatches = sum(
        record["points_diff"] != 0
        for record in records
    )

    print("Teams compared:", len(records))
    print("Points mismatches:", mismatches)

    if mismatches == 0:
        print("RESULT: All team points match.")
    else:
        print("RESULT: Differences found. Review the SQL table.")


# ==========================================
# MAIN FUNCTION
# ==========================================

def main():

    print("\n======================================")
    print("OFFICIAL BUNDESLIGA TABLE VALIDATION")
    print("======================================")

    successful = 0
    skipped = 0

    for league in LEAGUES:

        for season in SEASONS:

            try:

                with engine.begin() as connection:

                    validate_season(
                        connection,
                        league,
                        season
                    )

                successful += 1

            except Exception as error:

                print(
                    f"ERROR: {league} {season}: {error}"
                )

                skipped += 1

            time.sleep(REQUEST_DELAY)

    print("\n======================================")
    print("VALIDATION PROCESS FINISHED")
    print("======================================")

    print("Seasons processed:", successful)
    print("Seasons with errors:", skipped)


if __name__ == "__main__":
    main()

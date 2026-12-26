
import pandas as pd
from pathlib import Path
from sqlalchemy import text

from src.db_connection import engine


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]
PROCESSED_DIR = BASE_DIR / "data" / "processed"

MATCHES_FILE = PROCESSED_DIR / "all_matches.csv"
TEAMS_FILE = PROCESSED_DIR / "all_teams.csv"
VENUES_FILE = PROCESSED_DIR / "all_venues.csv"
GOALS_FILE = PROCESSED_DIR / "all_goals.csv"

BATCH_SIZE = 1000


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def clean_value(value):
    """Convert pandas missing values to Python None."""

    if pd.isna(value):
        return None

    return value


def clean_int(value):
    """Convert a value to integer or None."""

    value = clean_value(value)

    if value is None or value == "":
        return None

    return int(float(value))


def clean_bool(value):
    """Convert CSV boolean values safely."""

    value = clean_value(value)

    if value is None:
        return False

    if isinstance(value, bool):
        return value

    if isinstance(value, (int, float)):
        return bool(value)

    return str(value).strip().lower() in (
        "true", "1", "yes", "y"
    )


def clean_datetime(value):
    """Convert timestamp to a MySQL-compatible UTC datetime."""

    value = clean_value(value)

    if value is None or value == "":
        return None

    timestamp = pd.to_datetime(
        value,
        utc=True,
        errors="coerce"
    )

    if pd.isna(timestamp):
        return None

    # MySQL DATETIME stores a naive datetime here.
    return timestamp.tz_convert(None).to_pydatetime()


def load_csv(file_path):
    """Read a processed CSV file."""

    if not file_path.exists():
        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    return pd.read_csv(file_path)


def chunks(records, size=BATCH_SIZE):
    """Split records into smaller batches."""

    for start in range(0, len(records), size):
        yield records[start:start + size]


# --------------------------------------------------
# LOAD CSV FILES
# --------------------------------------------------

def read_all_files():

    print("\n========== READING PROCESSED FILES ==========")

    matches_df = load_csv(MATCHES_FILE)
    teams_df = load_csv(TEAMS_FILE)
    venues_df = load_csv(VENUES_FILE)
    goals_df = load_csv(GOALS_FILE)

    print("Teams:", len(teams_df))
    print("Venues:", len(venues_df))
    print("Matches:", len(matches_df))
    print("Goals:", len(goals_df))

    return matches_df, teams_df, venues_df, goals_df


# --------------------------------------------------
# PREPARE TEAM RECORDS
# --------------------------------------------------

def prepare_team_records(teams_df):

    records = []

    for _, row in teams_df.iterrows():

        records.append({
            "team_id": clean_int(row["team_id"]),
            "team_name": clean_value(row["team_name"]),
            "short_name": clean_value(row["short_name"]),
            "icon_url": clean_value(row["icon_url"])
        })

    return records


# --------------------------------------------------
# PREPARE VENUE RECORDS
# --------------------------------------------------

def prepare_venue_records(venues_df):

    records = []

    for _, row in venues_df.iterrows():

        records.append({
            "venue_id": clean_int(row["venue_id"]),
            "city": clean_value(row["city"]),
            "stadium": clean_value(row["stadium"])
        })

    return records


# --------------------------------------------------
# PREPARE MATCH RECORDS
# --------------------------------------------------

def prepare_match_records(matches_df):

    records = []

    for _, row in matches_df.iterrows():

        record = {
            "match_id": clean_int(row["match_id"]),
            "league_shortcut": clean_value(row["league_shortcut"]),
            "season_start_year": clean_int(row["season_start_year"]),
            "matchday": clean_int(row["matchday"]),
            "kickoff_utc": clean_datetime(row["kickoff_utc"]),

            "home_team_id": clean_int(row["home_team_id"]),
            "away_team_id": clean_int(row["away_team_id"]),

            "home_goals_ht": clean_int(row["home_goals_ht"]),
            "away_goals_ht": clean_int(row["away_goals_ht"]),

            "home_goals_ft": clean_int(row["home_goals_ft"]),
            "away_goals_ft": clean_int(row["away_goals_ft"]),

            "is_finished": clean_bool(row["is_finished"]),
            "attendance": clean_int(row["attendance"]),
            "venue_id": clean_int(row["venue_id"]),
            "last_update_utc": clean_datetime(row["last_update_utc"])
        }

        if record["kickoff_utc"] is None:
            raise ValueError(
                f"Missing kickoff timestamp for match "
                f"{record['match_id']}"
            )

        if record["matchday"] is None:
            raise ValueError(
                f"Missing matchday for match "
                f"{record['match_id']}"
            )

        records.append(record)

    return records


# --------------------------------------------------
# PREPARE GOAL RECORDS
# --------------------------------------------------

def prepare_goal_records(goals_df):

    records = []

    missing_home_scores = 0
    missing_away_scores = 0

    for _, row in goals_df.iterrows():

        home_score = clean_int(row["score_home_after"])
        away_score = clean_int(row["score_away_after"])

        if home_score is None:
            missing_home_scores += 1

        if away_score is None:
            missing_away_scores += 1

        records.append({
            "goal_id": clean_int(row["goal_id"]),
            "match_id": clean_int(row["match_id"]),
            "minute": clean_int(row["minute"]),

            "scorer_id": clean_int(row["scorer_id"]),
            "scorer_name": clean_value(row["scorer_name"]),

            # Missing API values remain NULL.
            "score_home_after": home_score,
            "score_away_after": away_score,

            "is_penalty": clean_bool(row["is_penalty"]),
            "is_own_goal": clean_bool(row["is_own_goal"]),
            "is_overtime": clean_bool(row["is_overtime"])
        })

    print("\nMissing home goal scores:", missing_home_scores)
    print("Missing away goal scores:", missing_away_scores)

    return records


# --------------------------------------------------
# LOAD DIMENSION TABLES
# --------------------------------------------------

def load_dimensions(connection, team_records, venue_records):

    print("\n========== LOADING DIMENSIONS ==========")

    # Insert leagues.
    connection.execute(text("""
        INSERT INTO dim_league (
            league_shortcut,
            league_name,
            tier
        )
        VALUES
            ('bl1', 'Bundesliga', 1),
            ('bl2', '2. Bundesliga', 2)
        ON DUPLICATE KEY UPDATE
            league_name = VALUES(league_name),
            tier = VALUES(tier)
    """))

    # Insert teams.
    team_sql = text("""
        INSERT INTO dim_team (
            team_id,
            team_name,
            short_name,
            icon_url
        )
        VALUES (
            :team_id,
            :team_name,
            :short_name,
            :icon_url
        )
        ON DUPLICATE KEY UPDATE
            team_name = VALUES(team_name),
            short_name = VALUES(short_name),
            icon_url = VALUES(icon_url)
    """)

    for batch in chunks(team_records):
        connection.execute(team_sql, batch)

    # Insert venues.
    venue_sql = text("""
        INSERT INTO dim_venue (
            venue_id,
            city,
            stadium
        )
        VALUES (
            :venue_id,
            :city,
            :stadium
        )
        ON DUPLICATE KEY UPDATE
            city = VALUES(city),
            stadium = VALUES(stadium)
    """)

    for batch in chunks(venue_records):
        connection.execute(venue_sql, batch)

    print("Teams loaded:", len(team_records))
    print("Venues loaded:", len(venue_records))


# --------------------------------------------------
# LOAD MATCH TABLE
# --------------------------------------------------

def load_matches(connection, match_records):

    print("\n========== LOADING MATCHES ==========")

    match_sql = text("""
        INSERT INTO fact_match (
            match_id,
            league_shortcut,
            season_start_year,
            matchday,
            kickoff_utc,
            home_team_id,
            away_team_id,
            home_goals_ht,
            away_goals_ht,
            home_goals_ft,
            away_goals_ft,
            is_finished,
            attendance,
            venue_id,
            last_update_utc
        )
        VALUES (
            :match_id,
            :league_shortcut,
            :season_start_year,
            :matchday,
            :kickoff_utc,
            :home_team_id,
            :away_team_id,
            :home_goals_ht,
            :away_goals_ht,
            :home_goals_ft,
            :away_goals_ft,
            :is_finished,
            :attendance,
            :venue_id,
            :last_update_utc
        )
        ON DUPLICATE KEY UPDATE
            league_shortcut = VALUES(league_shortcut),
            season_start_year = VALUES(season_start_year),
            matchday = VALUES(matchday),
            kickoff_utc = VALUES(kickoff_utc),
            home_team_id = VALUES(home_team_id),
            away_team_id = VALUES(away_team_id),
            home_goals_ht = VALUES(home_goals_ht),
            away_goals_ht = VALUES(away_goals_ht),
            home_goals_ft = VALUES(home_goals_ft),
            away_goals_ft = VALUES(away_goals_ft),
            is_finished = VALUES(is_finished),
            attendance = VALUES(attendance),
            venue_id = VALUES(venue_id),
            last_update_utc = VALUES(last_update_utc)
    """)

    for batch in chunks(match_records):
        connection.execute(match_sql, batch)

    print("Matches loaded:", len(match_records))


# --------------------------------------------------
# LOAD GOAL TABLE
# --------------------------------------------------

def load_goals(connection, goal_records, match_records):

    print("\n========== LOADING GOALS ==========")

    match_ids = [
        record["match_id"]
        for record in match_records
    ]

    # Remove old goal records for these matches.
    # This makes repeated full loads consistent.
    delete_sql = text("""
        DELETE FROM fact_goal
        WHERE match_id IN :match_ids
    """).bindparams()

    # Use smaller IN batches to avoid oversized queries.
    for batch in chunks(match_ids, 500):

        placeholders = ", ".join(
            f":id_{i}" for i in range(len(batch))
        )

        params = {
            f"id_{i}": match_id
            for i, match_id in enumerate(batch)
        }

        connection.execute(
            text(f"""
                DELETE FROM fact_goal
                WHERE match_id IN ({placeholders})
            """),
            params
        )

    goal_sql = text("""
        INSERT INTO fact_goal (
            goal_id,
            match_id,
            minute,
            scorer_id,
            scorer_name,
            score_home_after,
            score_away_after,
            is_penalty,
            is_own_goal,
            is_overtime
        )
        VALUES (
            :goal_id,
            :match_id,
            :minute,
            :scorer_id,
            :scorer_name,
            :score_home_after,
            :score_away_after,
            :is_penalty,
            :is_own_goal,
            :is_overtime
        )
    """)

    for batch in chunks(goal_records):
        connection.execute(goal_sql, batch)

    print("Goals loaded:", len(goal_records))


# --------------------------------------------------
# MAIN FUNCTION
# --------------------------------------------------

def main():

    print("\n========== BUNDESLIGA DATABASE LOADER ==========")

    try:

        # Read all processed CSV files.
        matches_df, teams_df, venues_df, goals_df = read_all_files()

        # Prepare records.
        team_records = prepare_team_records(teams_df)
        venue_records = prepare_venue_records(venues_df)
        match_records = prepare_match_records(matches_df)
        goal_records = prepare_goal_records(goals_df)

        print("\n========== LOADING DATABASE ==========")

        # All operations run in one transaction.
        with engine.begin() as connection:

            load_dimensions(
                connection,
                team_records,
                venue_records
            )

            load_matches(
                connection,
                match_records
            )

            load_goals(
                connection,
                goal_records,
                match_records
            )

        print("\n========== DATABASE LOADING COMPLETED ==========")
        print("Teams:", len(team_records))
        print("Venues:", len(venue_records))
        print("Matches:", len(match_records))
        print("Goals:", len(goal_records))

    except Exception as error:

        print("\n========== DATABASE LOADING FAILED ==========")
        print("Error:", error)
        raise


if __name__ == "__main__":
    main()

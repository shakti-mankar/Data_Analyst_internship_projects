
import json
from pathlib import Path
import pandas as pd

# Input and output paths
INPUT_FILE = Path("data/raw/bl1_2024.json")
OUTPUT_DIR = Path("data/processed")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Load JSON
with open(INPUT_FILE, "r", encoding="utf-8") as file:
    matches = json.load(file)

match_rows = []
team_rows = {}
venue_rows = {}
goal_rows = []

for match in matches:

    # Basic match information
    match_id = match.get("matchID")

    team1 = match.get("team1") or {}
    team2 = match.get("team2") or {}
    location = match.get("location") or {}
    group = match.get("group") or {}

    home_team_id = team1.get("teamId")
    away_team_id = team2.get("teamId")

    # Store team information
    for team in [team1, team2]:
        team_id = team.get("teamId")

        if team_id is not None:
            team_rows[team_id] = {
                "team_id": team_id,
                "team_name": team.get("teamName"),
                "short_name": team.get("shortName"),
                "icon_url": team.get("teamIconUrl")
            }

    # Store venue information
    venue_id = location.get("locationID")

    if venue_id is not None:
        venue_rows[venue_id] = {
            "venue_id": venue_id,
            "city": location.get("locationCity"),
            "stadium": location.get("locationStadium")
        }

    # Identify half-time and full-time results
    home_ht = None
    away_ht = None
    home_ft = None
    away_ft = None

    for result in match.get("matchResults", []):
        result_type = result.get("resultTypeID")

        if result_type == 1:
            home_ht = result.get("pointsTeam1")
            away_ht = result.get("pointsTeam2")

        elif result_type == 2:
            home_ft = result.get("pointsTeam1")
            away_ft = result.get("pointsTeam2")

    # Store match information
    match_rows.append({
        "match_id": match_id,
        "league_shortcut": match.get("leagueShortcut"),
        "season_start_year": match.get("leagueSeason"),
        "matchday": group.get("groupOrderID"),
        "kickoff_utc": match.get("matchDateTimeUTC"),
        "home_team_id": home_team_id,
        "away_team_id": away_team_id,
        "home_goals_ht": home_ht,
        "away_goals_ht": away_ht,
        "home_goals_ft": home_ft,
        "away_goals_ft": away_ft,
        "is_finished": match.get("matchIsFinished", False),
        "attendance": match.get("numberOfViewers"),
        "venue_id": venue_id,
        "last_update_utc": match.get("lastUpdateDateTime")
    })

    # Store goal information
    for goal in match.get("goals", []):
        goal_rows.append({
            "goal_id": goal.get("goalID"),
            "match_id": match_id,
            "minute": goal.get("matchMinute"),
            "scorer_id": goal.get("goalGetterID"),
            "scorer_name": goal.get("goalGetterName"),
            "score_home_after": goal.get("scoreTeam1"),
            "score_away_after": goal.get("scoreTeam2"),
            "is_penalty": goal.get("isPenalty", False),
            "is_own_goal": goal.get("isOwnGoal", False),
            "is_overtime": goal.get("isOvertime", False)
        })


# Convert data into DataFrames
matches_df = pd.DataFrame(match_rows)
teams_df = pd.DataFrame(team_rows.values())
venues_df = pd.DataFrame(venue_rows.values())
goals_df = pd.DataFrame(goal_rows)

# Normalize timestamps to UTC and remove timezone
for column in ["kickoff_utc", "last_update_utc"]:
    if column in matches_df.columns:
        matches_df[column] = (
            pd.to_datetime(matches_df[column], utc=True, errors="coerce")
            .dt.tz_convert(None)
        )

# Save CSV files
matches_df.to_csv(OUTPUT_DIR / "matches_preview.csv", index=False)
teams_df.to_csv(OUTPUT_DIR / "teams_preview.csv", index=False)
venues_df.to_csv(OUTPUT_DIR / "venues_preview.csv", index=False)
goals_df.to_csv(OUTPUT_DIR / "goals_preview.csv", index=False)

# Display summary
print("\n========== TRANSFORMATION SUMMARY ==========")
print("Matches:", len(matches_df))
print("Teams:", len(teams_df))
print("Venues:", len(venues_df))
print("Goals:", len(goals_df))

print("\n========== MATCH PREVIEW ==========")
print(matches_df.head())

print("\n========== TEAM PREVIEW ==========")
print(teams_df.head())

print("\n========== GOAL PREVIEW ==========")
print(goals_df.head())

print("\n========== MISSING VALUES ==========")
print(matches_df.isnull().sum())

print("\nTransformation completed successfully!")
print("Output folder:", OUTPUT_DIR)

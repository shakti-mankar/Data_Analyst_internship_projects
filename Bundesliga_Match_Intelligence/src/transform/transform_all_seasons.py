
import json
import re
from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw")
OUTPUT_DIR = Path("data/processed")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

match_rows = []
team_rows = {}
venue_rows = {}
goal_rows = []

season_summary = []
missing_files = []
invalid_files = []

# Expected files: bl1_2010.json to bl1_2025.json
#                 bl2_2010.json to bl2_2025.json

expected_files = [
    f"{league}_{year}.json"
    for league in ["bl1", "bl2"]
    for year in range(2010, 2026)
]

for filename in expected_files:

    file_path = RAW_DIR / filename

    if not file_path.exists():
        missing_files.append(filename)
        continue

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            matches = json.load(file)

        if not isinstance(matches, list):
            invalid_files.append(filename)
            print("Invalid JSON structure:", filename)
            continue

    except (json.JSONDecodeError, OSError) as error:
        invalid_files.append(filename)
        print("Could not read:", filename, error)
        continue

    season_match_count = 0
    season_goal_count = 0

    for match in matches:

        match_id = match.get("matchID")

        if match_id is None:
            print("Skipping match without matchID in:", filename)
            continue

        team1 = match.get("team1") or {}
        team2 = match.get("team2") or {}
        location = match.get("location") or {}
        group = match.get("group") or {}

        home_team_id = team1.get("teamId")
        away_team_id = team2.get("teamId")

        # Collect team details
        for team in [team1, team2]:
            team_id = team.get("teamId")

            if team_id is not None:
                team_rows[team_id] = {
                    "team_id": team_id,
                    "team_name": team.get("teamName"),
                    "short_name": team.get("shortName"),
                    "icon_url": team.get("teamIconUrl")
                }

        # Collect venue details
        venue_id = location.get("locationID")

        if venue_id is not None:
            venue_rows[venue_id] = {
                "venue_id": venue_id,
                "city": location.get("locationCity"),
                "stadium": location.get("locationStadium")
            }

        # Identify half-time and full-time scores
        home_ht = None
        away_ht = None
        home_ft = None
        away_ft = None

        for result in match.get("matchResults") or []:

            result_type = result.get("resultTypeID")

            if result_type == 1:
                home_ht = result.get("pointsTeam1")
                away_ht = result.get("pointsTeam2")

            elif result_type == 2:
                home_ft = result.get("pointsTeam1")
                away_ft = result.get("pointsTeam2")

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

        season_match_count += 1

        # Collect goal details
        for goal in match.get("goals") or []:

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

            season_goal_count += 1

    season_summary.append({
        "file": filename,
        "matches": season_match_count,
        "goals": season_goal_count
    })

# Convert to DataFrames
matches_df = pd.DataFrame(match_rows)
teams_df = pd.DataFrame(team_rows.values())
venues_df = pd.DataFrame(venue_rows.values())
goals_df = pd.DataFrame(goal_rows)

# Normalize timestamps to UTC, then remove timezone
for column in ["kickoff_utc", "last_update_utc"]:
    if column in matches_df.columns:
        matches_df[column] = (
            pd.to_datetime(matches_df[column], utc=True, errors="coerce")
            .dt.tz_convert(None)
        )

# Save combined CSV files
matches_df.to_csv(OUTPUT_DIR / "all_matches.csv", index=False)
teams_df.to_csv(OUTPUT_DIR / "all_teams.csv", index=False)
venues_df.to_csv(OUTPUT_DIR / "all_venues.csv", index=False)
goals_df.to_csv(OUTPUT_DIR / "all_goals.csv", index=False)

# Print report
print("\n========== ALL SEASONS TRANSFORMATION ==========")

print("Files expected:", len(expected_files))
print("Files processed:", len(season_summary))
print("Missing files:", len(missing_files))
print("Invalid files:", len(invalid_files))

print("\n========== RECORD COUNTS ==========")
print("Total matches:", len(matches_df))
print("Total teams:", len(teams_df))
print("Total venues:", len(venues_df))
print("Total goals:", len(goals_df))

print("\n========== SEASON SUMMARY ==========")

for item in season_summary:
    print(
        item["file"],
        "| Matches:", item["matches"],
        "| Goals:", item["goals"]
    )

print("\n========== MISSING FILES ==========")
for filename in missing_files:
    print(filename)

print("\n========== INVALID FILES ==========")
for filename in invalid_files:
    print(filename)

print("\n========== DUPLICATE CHECKS ==========")
print("Duplicate match IDs:", matches_df["match_id"].duplicated().sum())
print("Duplicate team IDs:", teams_df["team_id"].duplicated().sum())
print("Duplicate goal IDs:", goals_df["goal_id"].duplicated().sum())

print("\n========== COMPLETION CHECK ==========")
print("Finished matches:", matches_df["is_finished"].sum())
print("Unfinished matches:", (~matches_df["is_finished"]).sum())

print("\nCombined CSV files saved in:", OUTPUT_DIR)
print("Transformation completed!")

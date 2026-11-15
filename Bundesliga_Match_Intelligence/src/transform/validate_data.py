
import pandas as pd
from pathlib import Path

DATA_DIR = Path("data/processed")

matches = pd.read_csv(DATA_DIR / "matches_preview.csv")
teams = pd.read_csv(DATA_DIR / "teams_preview.csv")
venues = pd.read_csv(DATA_DIR / "venues_preview.csv")
goals = pd.read_csv(DATA_DIR / "goals_preview.csv")

print("\n========== DATA QUALITY REPORT ==========")

# 1. Record counts
print("\n1. RECORD COUNTS")
print("Matches:", len(matches))
print("Teams:", len(teams))
print("Venues:", len(venues))
print("Goals:", len(goals))

# 2. Duplicate checks
print("\n2. DUPLICATE CHECKS")
print("Duplicate match IDs:", matches["match_id"].duplicated().sum())
print("Duplicate team IDs:", teams["team_id"].duplicated().sum())
print("Duplicate venue IDs:", venues["venue_id"].duplicated().sum())
print("Duplicate goal IDs:", goals["goal_id"].duplicated().sum())

# 3. Missing values
print("\n3. MISSING VALUES IN MATCHES")
print(matches.isnull().sum().to_string())

print("\n4. MISSING VALUES IN GOALS")
print(goals.isnull().sum().to_string())

# 4. Match completion
print("\n5. MATCH COMPLETION")
print("Finished matches:", matches["is_finished"].sum())
print("Unfinished matches:", (~matches["is_finished"]).sum())
print(
    "Finished matches without full-time scores:",
    (
        matches["is_finished"]
        & (
            matches["home_goals_ft"].isnull()
            | matches["away_goals_ft"].isnull()
        )
    ).sum()
)

# 5. Score validation
print("\n6. SCORE VALIDATION")

score_columns = [
    "home_goals_ht",
    "away_goals_ht",
    "home_goals_ft",
    "away_goals_ft"
]

for column in score_columns:
    negative_count = (matches[column].dropna() < 0).sum()
    print(f"{column} - negative values: {negative_count}")

# 6. Team and matchday checks
print("\n7. TEAM AND MATCHDAY CHECKS")
print("Unique league:", matches["league_shortcut"].unique())
print("Unique seasons:", matches["season_start_year"].unique())
print("Minimum matchday:", matches["matchday"].min())
print("Maximum matchday:", matches["matchday"].max())

print(
    "Matches with missing team IDs:",
    matches[["home_team_id", "away_team_id"]].isnull().any(axis=1).sum()
)

print(
    "Matches where home and away teams are the same:",
    (matches["home_team_id"] == matches["away_team_id"]).sum()
)

# 7. Goal validation
print("\n8. GOAL CHECKS")
print("Goals with missing goal IDs:", goals["goal_id"].isnull().sum())
print("Goals with missing match IDs:", goals["match_id"].isnull().sum())
print("Goals with missing scorer names:", goals["scorer_name"].isnull().sum())

unknown_matches = set(goals["match_id"]) - set(matches["match_id"])
print("Goals linked to unknown matches:", len(unknown_matches))

print("\n========== VALIDATION FINISHED ==========")

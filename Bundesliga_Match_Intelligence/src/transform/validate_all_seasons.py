
import pandas as pd
from pathlib import Path

DATA_DIR = Path("data/processed")

matches = pd.read_csv(DATA_DIR / "all_matches.csv")
teams = pd.read_csv(DATA_DIR / "all_teams.csv")
venues = pd.read_csv(DATA_DIR / "all_venues.csv")
goals = pd.read_csv(DATA_DIR / "all_goals.csv")

print("\n========== ALL SEASONS DATA VALIDATION ==========")

# 1. Record counts
print("\n1. RECORD COUNTS")
print("Matches:", len(matches))
print("Teams:", len(teams))
print("Venues:", len(venues))
print("Goals:", len(goals))

# 2. Season coverage
print("\n2. SEASON COVERAGE")
print(
    matches.groupby(
        ["league_shortcut", "season_start_year"]
    ).size().to_string()
)

print("\nUnique leagues:", matches["league_shortcut"].unique())
print("Unique seasons:", sorted(matches["season_start_year"].dropna().unique()))

# 3. Duplicate checks
print("\n3. DUPLICATE CHECKS")
print("Duplicate match IDs:", matches["match_id"].duplicated().sum())
print("Duplicate team IDs:", teams["team_id"].duplicated().sum())
print("Duplicate venue IDs:", venues["venue_id"].duplicated().sum())
print("Duplicate goal IDs:", goals["goal_id"].duplicated().sum())

# 4. Missing match information
print("\n4. MISSING MATCH INFORMATION")
print(matches.isnull().sum().to_string())

# 5. Match completion
print("\n5. MATCH COMPLETION")
print("Finished:", matches["is_finished"].sum())
print("Unfinished:", (~matches["is_finished"].astype(bool)).sum())

missing_ft = matches[
    matches["is_finished"].astype(bool)
    & (
        matches["home_goals_ft"].isnull()
        | matches["away_goals_ft"].isnull()
    )
]

print("Finished matches without full-time scores:", len(missing_ft))

# 6. Team references
team_ids = set(teams["team_id"].dropna())

invalid_home = matches[
    ~matches["home_team_id"].isin(team_ids)
]

invalid_away = matches[
    ~matches["away_team_id"].isin(team_ids)
]

print("\n6. TEAM REFERENCES")
print("Invalid home team references:", len(invalid_home))
print("Invalid away team references:", len(invalid_away))

# 7. Matchday checks
print("\n7. MATCHDAY CHECKS")
print("Missing matchdays:", matches["matchday"].isnull().sum())
print("Matchdays outside 1-34:",
      ((matches["matchday"] < 1) | (matches["matchday"] > 34)).sum())

# 8. Goal references
match_ids = set(matches["match_id"].dropna())

unknown_goals = goals[
    ~goals["match_id"].isin(match_ids)
]

print("\n8. GOAL REFERENCES")
print("Goals linked to unknown matches:", len(unknown_goals))
print("Goals with missing IDs:", goals["goal_id"].isnull().sum())

# 9. Compare goals and final scores
finished = matches[
    matches["is_finished"].astype(bool)
    & matches["home_goals_ft"].notna()
    & matches["away_goals_ft"].notna()
].copy()

score_totals = (
    finished["home_goals_ft"] + finished["away_goals_ft"]
)

goal_counts = goals.groupby("match_id").size()

finished["recorded_goals"] = (
    finished["match_id"].map(goal_counts).fillna(0)
)

finished["score_goals"] = score_totals

mismatches = finished[
    finished["recorded_goals"] != finished["score_goals"]
]

print("\n9. GOAL COUNT COMPARISON")
print("Finished matches compared:", len(finished))
print("Matches with goal-count differences:", len(mismatches))

# 10. Season completeness
print("\n10. SEASON COMPLETENESS")

season_report = matches.groupby(
    ["league_shortcut", "season_start_year"]
).agg(
    total_matches=("match_id", "count"),
    finished_matches=("is_finished", "sum")
)

season_report["complete_306_finished"] = (
    (season_report["total_matches"] == 306)
    & (season_report["finished_matches"] == 306)
)

print(season_report.to_string())

print("\n========== VALIDATION COMPLETED ==========")


import json
from pathlib import Path

RAW_DIR = Path("data/raw")

total_files = 0

for league in ["bl1", "bl2"]:

    print(f"\n========== {league.upper()} ==========")

    for season in range(2010, 2026):

        file_path = RAW_DIR / f"{league}_{season}.json"

        if not file_path.exists():
            print(f"{season}: MISSING")
            continue

        with open(file_path, "r", encoding="utf-8") as file:
            matches = json.load(file)

        finished = sum(
            1 for m in matches
            if m.get("matchIsFinished") is True
        )

        total_files += 1

        print(
            f"{season}: {len(matches)} matches | "
            f"{finished} finished"
        )

print("\nTotal available datasets:", total_files)

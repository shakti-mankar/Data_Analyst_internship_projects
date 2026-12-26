
import requests
import json
import time

from pathlib import Path

# API configuration
BASE_URL = "https://api.openligadb.de"

# Raw data directory
RAW_DIR = Path("data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)

# Leagues and seasons
LEAGUES = ["bl1", "bl2"]
SEASONS = range(2010, 2026)


def fetch_season(session, league, season):

    url = f"{BASE_URL}/getmatchdata/{league}/{season}"

    try:
        print(f"\nFetching {league} - {season}...")

        response = session.get(url, timeout=30)
        response.raise_for_status()

        matches = response.json()

        if not isinstance(matches, list):
            raise ValueError("Unexpected API response format")

        # Save raw JSON
        file_path = RAW_DIR / f"{league}_{season}.json"

        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(matches, file, indent=4, ensure_ascii=False)

        # Check completeness
        finished = sum(
            1 for match in matches
            if match.get("matchIsFinished") is True
        )

        complete = len(matches) == 306 and finished == 306

        print("Total Matches:", len(matches))
        print("Finished Matches:", finished)
        print("Complete Season:", complete)
        print("Saved:", file_path)

        return {
            "league": league,
            "season": season,
            "matches": len(matches),
            "finished": finished,
            "complete": complete,
            "status": "SUCCESS"
        }

    except (requests.RequestException, ValueError) as error:

        print(f"ERROR: {league} {season}: {error}")

        return {
            "league": league,
            "season": season,
            "matches": 0,
            "finished": 0,
            "complete": False,
            "status": "FAILED"
        }


def main():

    results = []

    with requests.Session() as session:

        for league in LEAGUES:

            for season in SEASONS:

                file_path = RAW_DIR / f"{league}_{season}.json"

                # Skip already downloaded files
                if file_path.exists():
                    print(f"Already exists: {file_path}")
                    continue

                result = fetch_season(
                    session,
                    league,
                    season
                )

                results.append(result)

                # Respect API usage guidelines
                time.sleep(1)

    print("\n========== EXTRACTION SUMMARY ==========")

    print("New datasets processed:", len(results))

    print(
        "Successful:",
        sum(r["status"] == "SUCCESS" for r in results)
    )

    print(
        "Failed:",
        sum(r["status"] == "FAILED" for r in results)
    )

    print(
        "Complete seasons:",
        sum(r["complete"] for r in results)
    )

    print("\nExtraction process finished.")


if __name__ == "__main__":
    main()

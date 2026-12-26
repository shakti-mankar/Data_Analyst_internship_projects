# import requests
# import json

# url = "https://api.openligadb.de/getmatchdata/bl1/2024"

# response = requests.get(url, timeout=30)

# if response.status_code == 200:

#     matches = response.json()

#     print("Total Matches:", len(matches))

#     print("\nFirst Match Details:\n")

#     print(json.dumps(matches[0], indent=4))

# else:
#     print("API Error:", response.status_code)


import requests
import json
from pathlib import Path

# API URL
BASE_URL = "https://api.openligadb.de"

# Create raw data folder
RAW_DIR = Path("data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)


def explore_matches():

    url = f"{BASE_URL}/getmatchdata/bl1/2024"

    print("Connecting to OpenLigaDB...")

    response = requests.get(url, timeout=30)

    response.raise_for_status()

    matches = response.json()

    print("\nAPI CONNECTION SUCCESSFUL")
    print("Total Matches:", len(matches))

    # Save original API response
    file_path = RAW_DIR / "sample_bl1_2024.json"

    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(matches, file, indent=4, ensure_ascii=False)

    print("\nRaw JSON saved:", file_path)

    # Inspect first three matches
    print("\n========== FIRST THREE MATCHES ==========")

    for match in matches[:3]:

        print("\nMatch ID:", match.get("matchID"))

        print("Home Team:",
              match.get("team1", {}).get("teamName"))

        print("Away Team:",
              match.get("team2", {}).get("teamName"))

        print("Matchday:",
              match.get("group", {}).get("groupName"))

        print("Finished:",
              match.get("matchIsFinished"))

        print("Match Results:")

        for result in match.get("matchResults", []):

            print({
                "resultName": result.get("resultName"),
                "resultTypeID": result.get("resultTypeID"),
                "home": result.get("pointsTeam1"),
                "away": result.get("pointsTeam2")
            })

    # Print one complete match
    print("\n========== COMPLETE MATCH JSON ==========")

    print(json.dumps(matches[0], indent=4, ensure_ascii=False))


if __name__ == "__main__":
    explore_matches()
# python -m src.extract.explore_api
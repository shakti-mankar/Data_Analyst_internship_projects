
import json
from pathlib import Path

file_path = Path("data/raw/bl1_2024.json")

with open(file_path, "r", encoding="utf-8") as file:
    matches = json.load(file)

print("TOTAL MATCHES:", len(matches))

# 1. Result types
print("\n===== RESULT TYPES =====")

result_types = {}

for match in matches:
    for result in match.get("matchResults", []):
        result_types[result.get("resultTypeID")] = result.get("resultName")

for result_id, result_name in result_types.items():
    print(result_id, ":", result_name)

# 2. Complete result details from first finished match
print("\n===== MATCH RESULT DETAILS =====")

for match in matches:
    if match.get("matchResults"):
        print(json.dumps(
            match["matchResults"],
            indent=4,
            ensure_ascii=False
        ))
        break

# 3. Goal details
print("\n===== GOAL DETAILS =====")

for match in matches:
    if match.get("goals"):
        print(json.dumps(
            match["goals"][:3],
            indent=4,
            ensure_ascii=False
        ))
        break

# 4. Matchday
print("\n===== MATCHDAY =====")

for match in matches[:5]:
    print(match.get("group"))

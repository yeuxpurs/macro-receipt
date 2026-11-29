"""Build the bundled NA LCS Summer 2017 regular-season sample from Kaggle v7."""
import argparse
import csv
import io
import json
import re
import zipfile
from decimal import Decimal
from pathlib import Path

SOURCE = {
    "kind": "historical",
    "label": "NA LCS · Summer 2017",
    "description": "Actual games from the 2017 NA LCS Summer regular season. Match clocks and champion picks come from Chuck Ephron’s CC0 archive. The source records the split but does not specify calendar dates.",
    "url": "https://www.kaggle.com/datasets/chuckephron/leagueoflegends/versions/7",
    "objectives": ["dragon", "herald", "tower"],
}
TEAMS = {
    "C9": "Cloud9", "CLG": "Counter Logic Gaming", "DIG": "Team Dignitas",
    "FLY": "FlyQuest", "FOX": "Echo Fox", "IMT": "Immortals", "NV": "Team EnVyUs",
    "P1": "Phoenix1", "TL": "Team Liquid", "TSM": "Team SoloMid"
}
ROLES = {"top": "Top", "jungle": "Jungle", "mid": "Middle", "bot": "ADC", "support": "Support"}
OBJECTIVES = {"Dragons": "dragon", "Heralds": "herald", "Towers": "tower"}


def rows(archive, name):
    with archive.open(name) as binary, io.TextIOWrapper(binary, encoding="utf-8-sig") as stream:
        yield from csv.DictReader(stream)


def build(archive):
    matches = {}
    for row in rows(archive, "matchinfo.csv"):
        if (row["League"], row["Year"], row["Season"], row["Type"]) != ("NALCS", "2017", "Summer",
                                                                        "Season"):
            continue
        match_id = re.search(r"match-details/([^/]+)/([0-9]+)", row["Address"])
        if not match_id:
            raise ValueError("No source identifier on a selected match")
        if row["Address"] in matches:
            raise ValueError("Duplicate archive match: " + match_id.group())
        matches[row["Address"]] = {
            "id": "-".join(match_id.groups()), "seriesId": None, "game": None,
            "date": None, "period": "Summer 2017", "tournament": "NA LCS 2017 Summer",
            "teams": [TEAMS[row[side + "TeamTag"]] for side in ("blue", "red")],
            "picks": [{role: row[side + field + "Champ"] for role, field in ROLES.items()}
                      for side in ("blue", "red")],
            "events": {}, "observedUntil": 0,
        }
    identifiers = {match["id"] for match in matches.values()}
    if len(identifiers) != len(matches):
        raise ValueError("Conflicting archive match identifiers")

    for table_name in ("monsters.csv", "structures.csv"):
        for row in rows(archive, table_name):
            match = matches.get(row["Address"])
            if match is None or not row["Time"]:
                continue
            # Upstream timestamps are decimal minutes, not mm.ss.
            seconds = Decimal(row["Time"]) * 60
            match["observedUntil"] = max(match["observedUntil"], int(seconds))
            objective = OBJECTIVES.get(row["Team"][1:])
            if objective is None:
                continue
            event = match["events"].get(objective)
            side = {"b": 0, "r": 1}[row["Team"][0]]
            team = match["teams"][side]
            if event is None or seconds < event["seconds"]:
                match["events"][objective] = {
                    "objective": objective,
                    "team": team,
                    "seconds": seconds
                }
            elif event["seconds"] == seconds and event["team"] != team:
                raise ValueError(f"Ambiguous first {objective} in {match['id']}")

    usable = [m for m in matches.values() if m["observedUntil"] >= 900]
    for match in usable:
        match["events"] = sorted(match["events"].values(), key=lambda event: event["seconds"])
        for event in match["events"]:
            event["milliseconds"] = int(event["seconds"] * 1000)
            event["seconds"] = int(event["seconds"])
    return {"schemaVersion": 1, "source": SOURCE, "matches": sorted(usable, key=lambda m: m["id"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Downloaded Kaggle version 7 ZIP")
    parser.add_argument("--output", type=Path,
                        default=Path(__file__).resolve().parents[1] / "data.js")
    args = parser.parse_args()
    with zipfile.ZipFile(args.archive) as archive:
        dataset = build(archive)
    if not dataset["matches"]:
        parser.error("No eligible games matched the archive filter")
    if args.output.suffix == ".js":
        header = json.dumps(dataset["source"], ensure_ascii=False, indent=2)
        games = ",\n".join(
            "    " + json.dumps(game, ensure_ascii=False) for game in dataset["matches"])
        content = f'window.MACRO_DATA = {{\n  "schemaVersion": 1,\n  "source": {header},\n  "matches": [\n{games}\n  ]\n}};\n'
    else:
        content = json.dumps(dataset, ensure_ascii=False, indent=2) + "\n"
    args.output.write_text(content, encoding="utf-8")
    print(f"Wrote {len(dataset['matches'])} games to {args.output}")


if __name__ == "__main__":
    main()

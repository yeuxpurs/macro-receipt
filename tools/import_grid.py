"""Convert selected official LoL series to a local Macro Receipt JSON dataset."""
import argparse
import csv
import json
import sys
from pathlib import Path

SOURCE_URL = "https://github.com/cloud9esports/stl-hackathon-2026-grid-starter"
OBJECTIVES = ("dragon", "herald", "tower", "grubs")
PROJECT = Path(__file__).resolve().parents[1]


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def open_feed(path):
    try:
        from compression import zstd
    except ImportError:
        try:
            import zstandard as zstd
        except ImportError:
            raise SystemExit(
                "Use Python 3.14+ or install zstandard into a local Python environment.")
    return zstd.open(path, "rt", encoding="utf-8")


def objective_for(event_type):
    actor, _, action = event_type.partition("-")
    if actor not in ("team", "player"):
        return None
    if action.startswith("completed-slay") and action.endswith(("Drake", "Dragon")):
        return "dragon"
    return {
        "completed-slayRiftHerald": "herald", "completed-slayVoidGrub": "grubs",
        "destroyed-tower": "tower"
    }.get(action)


def prepare_games(root, series_id, tournament):
    by_session = [row for row in read_csv(root / "meta/games.csv")
                  if row["title"] == "lol" and row["series_id"] == series_id]
    if not by_session:
        raise ValueError("Series has no LoL game metadata: " + series_id)
    session = max(int(row["session"]) for row in by_session)
    games = {}
    for row in by_session:
        if int(row["session"]) != session or any(
                row[k].lower() != "true" for k in ("finished", "session_valid")):
            continue
        sides = sorted(
            (row[f"team{i}_side"], row[f"team{i}_id"], row[f"team{i}_name"]) for i in (1, 2))
        if [side for side, _, _ in sides] != ["blue", "red"]:
            continue
        game_id = row["game_id"]
        date = row["started_at"][:10] or None
        names = {team_id: name for _, team_id, name in sides}
        match = {
            "id": series_id + "-" + game_id, "seriesId": series_id, "game": int(row["game_number"]),
            "date": date, "period": date or tournament, "tournament": tournament,
            "teams": list(names.values()), "picks": [{}, {}], "events": [], "observedUntil": 0
        }
        games[game_id] = (match, names)
    return session, games


def convert_series(root, row):
    series_id = row["series_id"]
    target_session, games = prepare_games(root, series_id, row["event"])
    if not games:
        return [], set()
    first = {game_id: {} for game_id in games}
    excluded = set()
    seen_start = set()
    ended = set()
    supported = set()
    session = 0
    with open_feed(root / row["file"]) as stream:
        for line in stream:
            for event in json.loads(line)["events"]:
                event_type = event["type"]
                if event_type == "grid-started-feed":
                    session += 1
                    if session == target_session:
                        types = event["target"]["state"].get("supportedEventTypes", [])
                        supported = {objective_for(item) for item in types} - {None}
                if session != target_session:
                    continue
                if event_type in ("series-started-game", "series-ended-game"):
                    game_id = event["target"]["id"]
                    if game_id not in games:
                        continue
                    if event_type == "series-started-game":
                        seen_start.add(game_id)
                    else:
                        ended.add(game_id)
                        clock = event["target"]["state"].get("clock", {}).get("currentSeconds")
                        games[game_id][0]["observedUntil"] = int(clock or 0)
                    continue
                kind = objective_for(event_type.replace("-!", "-"))
                if not kind and event_type not in ("series-!started-game", "series-!ended-game"):
                    continue
                # Objective deltas normally contain one game. Ambiguous full snapshots
                # cannot associate an action with a game reliably.
                touched = event.get("seriesStateDelta", {}).get("games", [])
                if len(touched) != 1:
                    touched = event.get("seriesState", {}).get("games", [])
                if len(touched) != 1:
                    excluded.update(games)
                    continue
                game_id = touched[0].get("id")
                if game_id not in games:
                    continue
                # Withdraw the game on any objective correction, including reversals.
                if "-!" in event_type:
                    excluded.add(game_id)
                    continue
                game = next((g for g in event.get("seriesState", {}).get("games", [])
                             if g.get("id") == game_id), {})
                seconds = game.get("clock", {}).get("currentSeconds")
                actor = event["actor"]
                team_id = actor["id"] if actor["type"] == "team" else actor["state"].get("teamId")
                team = games[game_id][1].get(team_id)
                if team is None or not isinstance(seconds, (int, float)) or seconds < 0:
                    excluded.add(game_id)
                    continue
                candidate = {"objective": kind, "team": team, "seconds": int(seconds)}
                earlier = first[game_id].get(kind)
                if earlier is None or candidate["seconds"] < earlier["seconds"]:
                    first[game_id][kind] = candidate
    result = []
    for game_id, (match, _) in games.items():
        if game_id not in seen_start & ended or game_id in excluded or match["observedUntil"] < 900:
            continue
        match["events"] = sorted(first[game_id].values(), key=lambda e: e["seconds"])
        if any(e["seconds"] > match["observedUntil"] for e in match["events"]):
            continue
        result.append(match)
    return result, supported


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_dir", type=Path,
                        help="Official GRID starter repository outside this project")
    parser.add_argument("--series", required=True, nargs="+",
                        help="One or more IDs from lol/series.csv")
    parser.add_argument("--output", type=Path, required=True,
                        help="Private local .json output path")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.suffix.lower() != ".json" or PROJECT in output.parents:
        parser.error(
            "Choose a local .json destination outside the project to keep licensed extracts private.")
    requested = set(args.series)
    index = {r["series_id"]: r for r in read_csv(args.data_dir / "lol/series.csv") if
             r["series_id"] in requested}
    if requested - set(index):
        parser.error("Unknown series IDs: " + ", ".join(sorted(requested - set(index))))
    matches = []
    shared = set(OBJECTIVES)
    for sid in sorted(index):
        series_matches, supported = convert_series(args.data_dir, index[sid])
        if series_matches:
            matches.extend(series_matches)
            shared.intersection_update(supported)
        else:
            print(f"Skipped series {sid}: no qualifying finished, valid game.", file=sys.stderr)
    if not matches or not shared:
        parser.error("No finished games with shared objective coverage in the selection.")
    for match in matches:
        match["events"] = [e for e in match["events"] if e["objective"] in shared]
    source = {
        "kind": "local", "label": "Local GRID import", "url": SOURCE_URL,
        "description": "Official LoL series selected from a local, licensed GRID starter. Champion roles are unavailable.",
        "objectives": [k for k in OBJECTIVES if k in shared]
    }
    data = {"schemaVersion": 1, "source": source, "matches": matches}
    output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(matches)} qualifying games to {output}")


if __name__ == "__main__":
    main()

"""Edge cases in conversion that can change which team gets credit."""
import csv
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from tools import import_archive, import_grid


class ImporterTest(unittest.TestCase):
    def test_archive_compares_subsecond_events_before_display_rounding(self):
        match = {"League": "NALCS", "Year": "2017", "Season": "Summer", "Type": "Season",
                 "Address": "match-details/TEST/1", "blueTeamTag": "C9", "redTeamTag": "TSM"}
        for side in ("blue", "red"):
            for role in import_archive.ROLES.values():
                match[side + role + "Champ"] = "Example"
        address = match["Address"]
        with tempfile.TemporaryFile() as temp, zipfile.ZipFile(temp, "w") as archive:
            header = io.StringIO()
            writer = csv.DictWriter(header, fieldnames=match)
            writer.writeheader()
            writer.writerow(match)
            archive.writestr("matchinfo.csv", header.getvalue())
            archive.writestr("monsters.csv", "Address,Team,Time\n" + address + ",rDragons,20.000\n" +
                             address + ",bHeralds,15.014\n")
            archive.writestr("structures.csv", "Address,Team,Time\n" +
                             address + ",rTowers,13.165\n" + address + ",bTowers,13.160\n")
            game = import_archive.build(archive)["matches"][0]
        self.assertEqual(game["events"][0], {"objective": "tower", "team": "Cloud9", "seconds": 789,
                                             "milliseconds": 789600})
        self.assertEqual(game["events"][1]["seconds"], 900)
        self.assertEqual(game["events"][1]["milliseconds"], 900840)
        self.assertEqual(game["observedUntil"], 1200)

    def test_grid_validates_session_and_withholds_corrected_game(self):
        def event(t, **kw):
            return {"type": t, **kw}

        start = event("grid-started-feed", target={"state": {"supportedEventTypes": ["player-destroyed-tower"]}})
        events = [start, start, event("series-started-game", target={"id": "G"}),
                  event("series-ended-game", target={"id": "G", "state": {"clock": {"currentSeconds": 1800}}})]
        context = {"actor": {"type": "player", "state": {"teamId": "T"}},
                   "seriesState": {"games": [{"id": "G", "clock": {"currentSeconds": 730}}]}}
        events.insert(-1, event("player-destroyed-tower", **context))
        staged = {"G": ({"observedUntil": 0, "events": []}, {"T": "Blue"})}
        for corrected in (False, True):
            with self.subTest(corrected=corrected):
                if corrected:
                    events.insert(-1, event("player-!destroyed-tower", **context))
                stream = io.StringIO("\n".join(json.dumps({"events": [e]}) for e in events))
                with patch.object(import_grid, "prepare_games", return_value=(2, staged)), \
                     patch.object(import_grid, "open_feed", return_value=stream):
                    games, supported = import_grid.convert_series(Path(), {"series_id": "S", "event": "Test", "file": "feed"})
                self.assertEqual(supported, {"tower"})
                if corrected:
                    self.assertEqual(games, [])
                else:
                    self.assertEqual(games[0]["events"], [{"objective": "tower", "team": "Blue", "seconds": 730}])
                    self.assertEqual(games[0]["observedUntil"], 1800)


if __name__ == "__main__":
    unittest.main()

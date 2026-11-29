# Data and reproducibility

## Bundled competition archive

The offline sample contains all 226 games tagged NALCS / 2017 / Summer / Season in Chuck Ephron’s League of Legends archive, version 7. Ten teams appear. It is a historical coaching example from the North American regular season. The source records the split, team sides, role assignments and match-history IDs. Exact calendar dates, series IDs and game numbers are omitted because the archive does not supply them.

The conversion joins three tables on the original match-history address. It reads role-specific champion selections from matchinfo.csv, credited monster kills from monsters.csv and credited turret destructions from structures.csv. It preserves the first capture by either side for each objective. A player identifier is unnecessary for these calculations. Source times are decimal minutes. The archive preserves event times in milliseconds for cutoff comparisons and in whole seconds for the clock display. The 15:00 window includes events through exactly 900,000 milliseconds. The observation boundary is the last timestamp found in either event table. Every included match has a recorded event at or after 21:21, so all games cover the complete 10-, 15- and 20-minute windows. A missing capture means no corresponding event was recorded within that window. The archive predates void grubs.

Download [version 7](https://www.kaggle.com/datasets/chuckephron/leagueoflegends/versions/7) and run the command from the project directory. The importer also accepts a JSON output path for browser import.

```sh
python3 tools/import_archive.py /path/to/archive.zip
```

The reviewed ZIP has SHA-256 `94f02d9421fc433e5e89668e9b98d26fa3dcbfc2d4ece4503f06856118d6ee91`. Its original LeagueofLegends.csv per-game event arrays were independently compared with all 678 bundled game/objective combinations. For a spot check, the 45 Cloud9 games show Cloud9 taking the first dragon by 15:00 in 23, its opponent taking it in 16, and no first dragon recorded by that cutoff in six.

Chuck Ephron published the source under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The expanded team names, role key normalization, cutoff semantics, provenance metadata and compact event lists are transformations for this project. [Publisher metadata](https://www.kaggle.com/api/v1/datasets/view/chuckephron/leagueoflegends)

## Import a licensed GRID series locally

Registered participants can select series from the [official GRID starter](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter) during the hackathon. Follow its [data license](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter/blob/main/LICENSE.md). Keep the starter checkout and generated JSON outside this project. The browser import accepts the generated JSON as a local file.

Select one or more series IDs from lol/series.csv. The converter reads that index, meta/games.csv and only those selected compressed LoL feeds. Python 3.14+ supports Zstandard directly. On earlier Python versions, install the zstandard package in a local virtual environment.

```sh
python3 tools/import_grid.py ../stl-hackathon-2026-grid-starter \
  --series 2754505 --output ../private-scouting.json
```

The converter selects finished, session-valid games from the final feed session with both start and end events and at least 15 minutes on the in-game clock. It observes feed-declared support, keeps only objective types supported across all included series, and omits games with ambiguous objective attribution or corrections. Player and team actions map to the credited team. Dragon, herald, and single-grub completions and destroyed towers are eligible. Turret plates do not count as towers. The first listed event wins a same-second tie in GRID feed order. The completed game clock determines observation length. The GRID starter lists selected champions without verified lane assignments, so role selections are left empty.

A local integration check used two eligible games from series 2754505 at starter revision `af2355877299e99b27e247951415e6fb5a40fc82`. The public archive and app contain zero records from this import.

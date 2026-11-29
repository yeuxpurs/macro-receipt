# Macro Receipt

A pre-match scouting desk for League of Legends coaches. Choose an opponent, side and jungle pick, select an early objective, and check the individual games behind the scouting call. The coach can copy a short prep brief to take into review.

[Open the scouting desk](https://yeuxpurs.github.io/macro-receipt/)

## Try it

Open `index.html` in a modern browser, or run the following command from this directory and open the local address. The interface and bundled match archive work offline.

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Visit `http://127.0.0.1:8000`. Select **Cloud9**, **Both sides**, **All jungle picks** and **First dragon**. The desk shows 23 first dragons in 45 games by 15:00. The other 22 games include 16 conceded first dragons and six games with no recorded dragon by the cutoff. Select an opponent side and a jungle champion to narrow the cohort. With a jungle pick selected, compare its rate with all picks under the same side filter. Read a counterexample under **Match receipts**, then select **Copy brief**.

## How the brief is built

The denominator includes every game in the filter with at least 15 minutes of observation. Each objective counts once per game. A take at exactly 15:00 qualifies. If neither team secured the objective by the cutoff, the game stays in the denominator as a separate outcome. Median take time uses only games where the selected team secured the objective within the window.

Receipts surface conceded and then untaken objectives before positive examples. Each one identifies the game, opposing team, side, jungle pick when available, and first-take clock. A filter with fewer than five games triggers a small-sample prompt. The questions in the brief guide replay review. Objective timestamps describe who secured an objective, while the replay supplies context such as lane priority and vision.

## Data and local imports

The default archive contains 226 games from the 2017 NA LCS Summer regular season. Team and champion names describe that historical split. Chuck Ephron released the source archive under CC0. The sample demonstrates the review method on historical games. Select **Import JSON** to run the same review against a scouting file you have permission to use. The browser processes the file locally. Reload the page to restore the historical archive.

[Historical source and license](https://www.kaggle.com/datasets/chuckephron/leagueoflegends/versions/7)

The JSON contract accepts a version number, source metadata and games. Teams are ordered blue side first. Each timestamp is elapsed game time. Use whole seconds for display and optionally include integer milliseconds for exact cutoff comparisons.

```json
{
  "schemaVersion": 1,
  "source": {"label": "Practice sample", "objectives": ["dragon"]},
  "matches": [{
    "id": "practice-001",
    "teams": ["Example Blue", "Example Red"],
    "observedUntil": 1200,
    "picks": [{"jungle":"Olaf"}, {"jungle":"Gragas"}],
    "events": [{"objective":"dragon","team":"Example Red","seconds":748}]
  }]
}
```

The archive conversion and the optional local GRID import are documented in [Data and reproducibility](DATA.md). JetBrains inspection steps and findings are recorded in [the development case study](JETBRAINS.md).

## Verification

```sh
node --test tests/scouting.test.cjs
python3 -B -m unittest discover -s tests -p 'test_*.py'
```

The checks cover both sides, cohort size, the 15:00 boundary, missing takes, incomplete coverage, unsorted events and invalid imports. The historical regression checks 23 secured, 16 conceded, six without a take and an 11:15 median for Cloud9 first dragons.

## Credits

The original application code and interface are available under the MIT license. The historical statistics come from the separately credited CC0 dataset. This independent hackathon entry uses team, game and champion names for identification.

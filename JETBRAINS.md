# Checking the evidence pipeline with PyCharm

Both data importers decide which team receives credit for an objective. A duplicated key in a Python mapping can silently replace one assignment and change a coach's scouting brief.

## How AI helped build the scouting desk

We used Codex to build the browser app and its two data importers in parallel. A separate review of the archive conversion uncovered two ways a scouting claim could lose its evidence. Duplicate source rows could overwrite an earlier game, and rounding a timestamp before comparison could include an event just after the cutoff. We added a duplicate-row check, retained milliseconds for comparisons, and kept whole seconds for the visible match clock.

One regression test stages two tower captures less than a second apart and a Herald capture at 15:00.840. It checks that the earlier team gets the tower and that the captured Herald timestamp survives import precisely. Another test feeds the GRID importer a correction and checks that it withholds the affected game. Codex helped turn both cases into executable tests. PyCharm supplied an independent inspection engine and a common formatting pass for the archive and GRID importers.

## Development evidence

On November 29, 2026, we used PyCharm OSS 2026.3, build `PC-263.7307.206`, to format the two Python importers and inspect their code. We used the open-source Apple Silicon release published by JetBrains and verified the disk image against its published SHA-256. [JetBrains release](https://github.com/JetBrains/intellij-community/releases/tag/pycharm%2F2026.3)

The formatter applied a shared code style to the objective mappings and event records in `tools/import_archive.py` and `tools/import_grid.py`. We compared each importer's Python abstract syntax tree before and after formatting. Both pairs matched.

We calibrated the inspection profile on a disposable copy of the project. In an isolated test file, we made a dictionary assign the same `first_dragon` key to two teams. PyCharm flagged both positions on line 2 as errors. The XML output preserves the inspection name and offsets. [Original calibration report](evidence/pycharm-control.xml)

We then ran the same profile on a clean snapshot containing the formatted importers and the site's source files. The command-line inspector finished successfully and emitted no findings for the selected checks. These checks cover Python dictionary keys, control flow, unused locals, string formatting, HTML fragment links and duplicate XML IDs.

After the final timestamp change, we ran both importer regression tests with PyCharm's bundled unittest runner. The subsecond-ordering case and the GRID correction case both passed. The app's scoring and cutoff behavior have separate JavaScript tests. [Final inspection log and test summary](evidence/pycharm-final.txt)

## Reproduce on macOS

With the PyCharm OSS disk image mounted or the app installed, set `PYCHARM_APP` to the full path of the application bundle. Run the following commands at the repository root. The first command checks formatting in dry-run mode. The second writes inspection results to a temporary directory. [JetBrains inspection CLI reference](https://www.jetbrains.com/help/pycharm/command-line-code-inspector.html)

```sh
"$PYCHARM_APP/Contents/bin/format.sh" -d -s .idea/codeStyles/Macro_Receipt.xml tools/import_archive.py tools/import_grid.py
report_dir="$(mktemp -d)"
"$PYCHARM_APP/Contents/bin/inspect.sh" "$PWD" "$PWD/.idea/inspectionProfiles/Macro_Receipt.xml" "$report_dir" -d "$PWD" -v2
PYTHONPATH="$PWD" python3 "$PYCHARM_APP/Contents/plugins/python-ce/helpers/pycharm/_jb_unittest_runner.py" --path tests/test_importers.py
```

# Code notes

How the scripts fit together, what each one reads and writes, and every change made when the scripts were moved from the working folder into this repository.

## Layout

```
scripts/     all scripts (flat)
results/     outputs of the scripts, plus results/isd/ (original NOAA ISD rain flags: input to rerun.py)
inputs/      stadiums.json (stadium coordinates, input to stations.py map)
data/        not in the repository (ignored by git): raw inputs, see README "Inputs"
```

All scripts find the repository root from their own location (`B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))`), so they run from any working directory.

## Pipeline

| Step | Script | Reads | Writes |
|---|---|---|---|
| 1 | `stations.py dl primary` / `dl fallback` (calls the same map builder as step 2 first) | NCEI Data Service API (network), `data/nfl/games.csv`, `data/isd/isd-history.csv`, `inputs/stadiums.json` | `data/isd/{USAF}{WBAN}_{year}.csv`, `results/isd/station-map.csv` |
| 2 | `stations.py map` | `inputs/stadiums.json`, `data/nfl/games.csv`, `data/isd/isd-history.csv` | `results/isd/station-map.csv` |
| 3 | `build_precip.py` (uses `wind_backtest_lib.py`) | `data/nfl/games.csv`, `results/isd/station-map.csv`, `data/isd/*.csv` | `results/isd/game-precip.csv` |
| 4 | `make_lib_v2.py` | `scripts/wind_backtest_lib.py` | `scripts/wbl_v2.py` |
| 5 | `rerun.py` (uses `wbl_v2.py`) | `data/nfl/games.csv`, `data/nfl/stats_player_week_2014..2026.csv`, `data/nfl-game-weather/{raw/games.csv, data/nfl_game_weather.csv, data/stations.csv}`, `results/isd/game-precip.csv`, `results/isd/station-map.csv` | `results/results_rerun.csv`, `games_per_season.csv`, `isd_vs_iem_{stations,games_joined,confusion,disagreements,summary}.csv` |
| 6 | `iem_recompute.py` | `data/nfl-game-weather/data/nfl_game_weather.csv`, `data/nfl-game-weather/raw/asos/*.csv` | `results/iem_recomputed.csv` |
| 7 | `extra_checks.py` | `data/nfl/games.csv`, `data/nfl-game-weather/...`, `results/iem_recomputed.csv`, `results/isd/*`, step 5 outputs | `results/coverage_by_season.csv` (prints the other checks) |
| 8 | `diag_disagreements.py` (imports `build_precip.py`) | `results/isd_vs_iem_disagreements.csv`, `results/isd/game-precip.csv`, `data/isd/*.csv`, `data/nfl-game-weather/...` | `results/isd_vs_iem_disagreement_codes.csv` |
| 9 | `chart.py` | `results/results_rerun.csv` | `results/rain_vs_dry_deltas_2014-2025.png` |

`wind_backtest_lib.py` is byte-identical to `backtest.py` in our wind study repository (`nfl-wind-props-backtest`), which holds the statistics. `wbl_v2.py` is generated from it by `make_lib_v2.py`: only `SEASONS` (2014 to 2026) and the signatures and bodies of `load_games` and `load_players` differ. `make_lib_v2.py` asserts that each replaced block occurs exactly once, so it fails loudly if the library changes.

Most scripts are run with `python -I` (isolated mode, so nothing outside the interpreter and the installed packages is imported). `chart.py` also needs matplotlib; in the test it was run without `-I` because matplotlib was installed in the user site-packages, which `-I` hides. In a venv with matplotlib installed, `-I` works too.

## Changes from the working copies

Path changes only. No statistics, parsing or classification code was changed. The original working folder was `weather-research/precip/` with `scripts/` (v1 study) and `scripts_v2/` (the 2014 to 2025 rerun).

Common to every script that had a hard-coded path:

- `B = r"C:\...\precip"` (absolute Windows path to the working folder) replaced with the repo root computed from `__file__`.
- `R = r"C:\...\repo-nfl-game-weather"` replaced with `B + "/data/nfl-game-weather"`.
- Path literals such as `B + r"\data\nfl\games.csv"` switched from backslashes to forward slashes, and the working-folder directory names mapped to the repo ones: `\out_v2\` to `/results/`, `\out\` to `/results/isd/`, `\scripts_v2` and `\scripts` to `/scripts`. The `r` string prefix was left in place.
- `import os` added where the script did not already import it.

Per file:

| File | Changes |
|---|---|
| `rerun.py` | `import sys, math` to `import os, sys, math`; `B`, `R`, `sys.path.insert`, `OUT`, all path literals as above; the 2026 stats path (an absolute path into the working `_data` folder) replaced with `B + "/data/nfl/stats_player_week_2026.csv"`; docstring "Run:" line paths updated |
| `make_lib_v2.py` | `B` constant; read path `/scripts/wind_backtest_lib.py`; write path `/scripts/wbl_v2.py` |
| `iem_recompute.py` | `B`, `R`, two path literals; two docstring paths updated |
| `chart.py` | UTF-8 byte-order mark removed from the file start; `import sys` to `import os, sys`; `B`; two path literals; one docstring path updated |
| `diag_disagreements.py` | `import os, sys`; `B`, `R`, `sys.path.insert`, five path literals |
| `extra_checks.py` | `import os, sys`; `B`, `R`, `OUT`, path literals |
| `build_precip.py` | `B`; `sys.path.insert`; `KB`; the games, station-map and output path literals; docstring "Run:" line (it also named `station-season-qc.csv`, which this script does not write; that name was dropped) |
| `stations.py` | `B`; stadium coordinates read from `inputs/stadiums.json` (was an absolute path to a file outside the project folder); three path literals |
| `wbl_v2.py`, `wind_backtest_lib.py` | none |

Every script except `stations.py dl` was re-run from this folder after the edits. See the README section "What was tested".

## Shipped inputs

- `results/isd/game-precip.csv` and `results/isd/station-map.csv`: outputs of steps 2 and 3, kept because `rerun.py` reads them and the raw ISD files are large. Rebuilt from the local ISD files on 10 December 2026 and identical.
- `inputs/stadiums.json`: stadium id, name, latitude and longitude for the stadiums that `stations.py` looks up, taken from our site's stadium table (name, lat, lon only). Nine ids in `stations.py` (`EXTRA`) carry their own coordinates and are not in this file.

## Not included

- `write_report.py` and `patch_report.py`: they write our internal data report (`rain_rerun.md`) from the CSVs and patch that writer. Not part of the analysis.
- `station_qc.py`, `make_station_table.py`, `dl_fallback.py` and the other v1 files (`analyze.py`, `confounders.py`, `make_tables.py`, `wind_continuous.py`) and underscore-prefixed scratch scripts: not used by the rerun.
- All raw data (`data/`).

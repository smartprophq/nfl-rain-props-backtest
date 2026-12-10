# nfl-rain-props-backtest

How much does rain change NFL player production? A comparison of 294 regular-season games played in rain with 1,878 played dry (2014 to 2025, outdoor US stadiums), using open nflverse data and airport weather observations. Built for the rain research page on [SmartProp.net](https://smartprop.net/research/nfl-rain-player-production/).

**Status: code, method and results, 10 December 2026.** `scripts/rerun.py` rebuilds the result tables below from the input files in a few seconds. The rebuild was tested on 10 December 2026 against the local input files used for the published analysis, and every output file matched byte for byte (see [What was tested](#what-was-tested)). The downloads were not re-run.

Write-up with the plain-English method: https://smartprop.net/research/nfl-rain-player-production/

This is historical research. It is not betting advice and not a prediction for any player or game. 21+ where legal. Problem gambling help: 1-800-MY-RESET.

## What this is

For each outdoor regular-season game from 2014 to 2025 we flagged whether it rained between kickoff and 3.5 hours later at the nearest airport weather station. For every player we then compared his output in that game with his own season average for the same stat (leaving the game itself out), and compared rain games with dry games. The question: do quarterbacks, receivers, running backs and kickers produce less in the rain, relative to their own norm?

Headline (rain games minus dry games, 294 rain and 1,878 dry games, delta in percent of the player's own season average, 95% interval clustered by game):

| Market | Delta | 95% interval |
|---|---|---|
| QB passing yards | -8.5% | -11.9 to -5.2 |
| WR/TE receiving yards | -9.0% | -12.4 to -5.7 |
| RB rushing yards | +1.9% | -2.7 to +6.5 |

![Rain vs dry deltas, 2014-2025](results/rain_vs_dry_deltas_2014-2025.png)

## Data sources

| Data | Source | License |
|---|---|---|
| Schedules, kickoff times, roof | nflverse `games.csv` from the nfldata repo: https://github.com/nflverse/nfldata | CC BY 4.0 |
| Player-week stats (QB, RB, WR, TE, K) | nflverse `stats_player_week_{season}.csv`, `stats_player` release: https://github.com/nflverse/nflverse-data/releases | CC BY 4.0 |
| Rain flags, 2014-2025 (headline) | Iowa Environmental Mesonet (IEM) ASOS archive, https://mesonet.agron.iastate.edu/ , via our open dataset https://github.com/smartprophq/nfl-game-weather | IEM: public domain per its disclaimer page, attribution to the Iowa Environmental Mesonet of Iowa State University appreciated. Dataset: code MIT, data CC BY 4.0 (three OpenStreetMap-derived files under ODbL 1.0 are not used here) |
| Original rain flags, 2014-2024 (comparison column) | NOAA NCEI Integrated Surface Database (Global Hourly), https://www.ncei.noaa.gov/ | US government work, public domain |
| Project home (nflverse) | https://nflverse.com/ | |

Credit: data by [nflverse](https://nflverse.com/), used under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). nflverse did not review or endorse this analysis. Weather observations: Iowa Environmental Mesonet of Iowa State University and NOAA NCEI.

Licences are as recorded in our project notes on 7 December 2026 and were not re-checked at the upstream repositories when this repository was assembled. Check them before you reuse the data.

Raw data is not stored in this repository. See [Run it](#run-it) for where each input comes from.

## Method

- **Games.** Regular-season games at outdoor or open-roof US stadiums, 2014 to 2025. Games with a closed roof and games played abroad are left out because their weather does not come from the same source.
- **Window.** Scheduled kickoff (nflverse `gameday` and `gametime`, US Eastern, converted to UTC) to kickoff plus 3 hours 30 minutes.
- **Station.** The nearest airport station (1 to 34 km from the stadium), with a fallback station when the primary has no usable data for that game.
- **Rain.** Any rain (light or heavy) in the window: a rain, drizzle or unknown-precipitation present-weather code, or measurable precipitation with no rain, snow or other-precipitation code at a station temperature above 34 F. A snow code takes priority over a rain code. Dry is no precipitation. Snow and other-precipitation games are in neither group.
- **Baseline.** The player's season mean of that stat excluding the current game (leave-one-out), requiring at least 4 other games that season, and a minimum baseline per market so we are not dividing by small numbers. These are the same per-market minimums as in our wind study (`scripts/wbl_v2.py`, `MARKETS`).
- **Effect.** The mean of (stat - baseline) / baseline over player-games in the bucket.
- **Delta.** Rain effect minus dry effect.
- **Intervals.** 95% intervals use game-clustered standard errors (player-games in the same game are correlated), normal approximation.
- **Bar for "meets bar".** |delta| at least 5%, 95% interval excludes 0, and at least 150 rain games.
- **Same statistics as the wind study.** `scripts/wbl_v2.py` is generated by `scripts/make_lib_v2.py` from `scripts/wind_backtest_lib.py` (the wind study's library). Only the season range (2014 to 2026) and the two data loaders were changed. The statistics functions are the same.

## Results

All numbers are percent differences, rain minus dry. The full table, with game counts per market and player-game counts, is `results/results_rerun.csv`.

### All 14 markets

Rain vs dry, IEM flags, 2014 to 2025 (294 rain / 1,878 dry games). The second column is the original NOAA ISD flags on 2014 to 2024 (282 rain / 1,703 dry games), run through the same code.

| Market | IEM 2014-25, delta [95% interval] | Original ISD 2014-24, delta [95% interval] | Meets bar (IEM 2014-25) |
|---|---|---|---|
| QB passing yards | -8.5 [-11.9, -5.2] | -8.3 [-11.8, -4.8] | yes |
| QB completions | -6.4 [-9.5, -3.3] | -6.5 [-9.6, -3.3] | yes |
| QB pass attempts | -2.8 [-5.7, +0.1] | -2.9 [-5.9, +0.1] | no |
| QB passing TDs | -16.9 [-24.8, -9.1] | -17.8 [-25.9, -9.7] | yes |
| QB rushing yards | -13.8 [-22.8, -4.7] | -15.1 [-24.2, -6.0] | yes |
| QB rushing carries | -0.5 [-6.7, +5.8] | -1.2 [-7.6, +5.1] | no |
| RB rush yards | +1.9 [-2.7, +6.5] | +0.8 [-4.0, +5.6] | no |
| RB rush carries | +4.1 [+1.0, +7.3] | +3.5 [+0.2, +6.8] | no |
| RB receptions | -5.1 [-11.0, +0.8] | -5.7 [-11.9, +0.4] | no |
| RB receiving yards | -4.7 [-12.0, +2.7] | -6.1 [-13.5, +1.3] | no |
| WR/TE receptions | -7.3 [-10.0, -4.5] | -6.9 [-9.7, -4.0] | yes |
| WR/TE receiving yards | -9.0 [-12.4, -5.7] | -8.3 [-11.9, -4.8] | yes |
| K FG made | -4.0 [-11.1, +3.1] | -4.4 [-11.7, +3.0] | no |
| K kicking points | -6.0 [-10.5, -1.6] | -6.2 [-10.9, -1.6] | yes |

### Two halves

- 2014 to 2021 (192 rain / 1,285 dry games) then 2022 to 2025 (102 rain / 593 dry games): QB passing yards -8.4 [-12.4, -4.4] then -8.8 [-15.2, -2.5]; WR/TE receiving yards -7.4 [-11.6, -3.3] then -12.3 [-18.1, -6.5]; QB completions -6.6 [-10.2, -3.1] then -5.9 [-11.7, -0.2]; WR/TE receptions -7.1 [-10.4, -3.8] then -7.5 [-12.4, -2.7]; RB rush yards +1.8 [-4.1, +7.7] then +2.1 [-5.3, +9.5].
- K kicking points: -4.7 [-10.5, +1.1] then -8.3 [-15.2, -1.5] (the first-half interval includes 0).

### 2025 alone (24 rain / 145 dry games)

QB passing yards -4.6 [-17.8, +8.6]; WR/TE receiving yards -6.6 [-19.7, +6.4]. Both intervals include 0 (small sample).

### 2026 weeks 1 to 12 (separate check, not pooled; 27 rain / 90 dry games)

QB passing yards -10.5 [-23.2, +2.1]; WR/TE receiving yards -11.6 [-24.1, +0.9]; RB rush yards -3.3 [-19.0, +12.5]. All three intervals include 0. This check uses a nflverse stats file downloaded on 1 December 2026 (weeks 1 to 12).

### Two rain flag sources on the same 2014 to 2024 games

- The original ISD flags and the IEM flags agree on rain vs not rain in 2,015 of 2,033 games (99.1%). There are 18 disagreements: 15 where ISD says rain and IEM does not, 3 the other way. ISD flags 282 rain games and IEM 270 on the same set.
- Of the 15 ISD-rain, IEM-dry games, 8 have a thunderstorm token (TS or VCTS) in the IEM codes and no rain code, 5 have an ISD present-weather code and no IEM code at all, and 2 have no code in either source (ISD flagged them from measurable depth, 0.006 and 0.012 in). We did not look further into these.
- The two sources are reported as separate columns and are not mixed. The headline uses IEM flags.
- The source switch alone (IEM flags restricted to exactly the ISD game set): QB passing yards -8.8 [-12.4, -5.3] vs ISD -8.3 [-11.8, -4.8].
- Files: `results/isd_vs_iem_*.csv`.

## Limitations

- Rain is the value recorded at the nearest airport (1 to 34 km from the stadium) between kickoff and 3.5 hours later. A shower can hit the airport and miss the stadium or the other way round. A forecast made before the game is noisier than a recorded value, so a forecast-based rain tag will show a weaker effect.
- 14 tests in the headline column (14 markets, one comparison each). No multiple-comparison correction was applied, so a few false positives at the 5% level are possible.
- Only "any rain vs dry" was re-run. Light vs heavy rain, snow, rain with wind, rain in calm conditions, and the mid-scoring and confounder checks were not repeated.
- The baseline is the player's own season mean; sportsbook lines were not used. The comparison does not adjust for opponent, game script or injuries.
- The 2025 season alone has 24 rain games and wide intervals. The 2026 check covers weeks 1 to 12 only and is not pooled.
- The ISD and IEM flags disagree on 18 of 2,033 games.
- Games abroad, closed-roof games and games without usable weather data are excluded. See `results/coverage_by_season.csv` for the game counts per season.

## Run it

Python 3.12, numpy and pandas (matplotlib only for `scripts/chart.py`). The scripts use forward-slash paths and were run on Windows 11 only.

```
python -m venv venv
venv/Scripts/activate        # Windows; on macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
```

### Inputs

Put the inputs under `data/` (ignored by git). `scripts/rerun.py` needs:

| Path | What | Where it comes from |
|---|---|---|
| `data/nfl/games.csv` | nflverse schedules | https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv |
| `data/nfl/stats_player_week_2014.csv` to `..._2025.csv` | nflverse player-week stats | https://github.com/nflverse/nflverse-data/releases/download/stats_player/stats_player_week_{season}.csv |
| `data/nfl/stats_player_week_2026.csv` | same, 2026 (the 2026 check reads it) | same URL pattern |
| `data/nfl-game-weather/` | clone of our dataset | `git clone https://github.com/smartprophq/nfl-game-weather data/nfl-game-weather` |
| `data/nfl-game-weather/raw/games.csv` | the same nflverse `games.csv`, read for the 2026 rows | same URL as above (the dataset's `scripts/build.py` also caches it there) |

The ISD flags used for the comparison column are shipped in `results/isd/game-precip.csv` and `results/isd/station-map.csv`, so `rerun.py` does not need the raw ISD files.

```
python -I scripts/rerun.py
```

This writes `results/results_rerun.csv`, `results/games_per_season.csv` and `results/isd_vs_iem_*.csv`. It does not download anything. Write the output somewhere else, or copy the published `results/` first, if you want to diff against the shipped files. nflverse revises its files from time to time, so a fresh download can give slightly different numbers from the shipped CSVs.

### Other scripts

| Script | What it does | Extra inputs |
|---|---|---|
| `scripts/make_lib_v2.py` | Regenerates `scripts/wbl_v2.py` from `scripts/wind_backtest_lib.py` | none |
| `scripts/iem_recompute.py` | Recomputes the IEM rain categories from the cached raw ASOS files with separate code, writes `results/iem_recomputed.csv` | `data/nfl-game-weather/raw/asos/` (built by the dataset's `scripts/build.py`, about 630 IEM requests) |
| `scripts/extra_checks.py` | Coverage per season and station checks, writes `results/coverage_by_season.csv` | the above, plus `results/iem_recomputed.csv` |
| `scripts/diag_disagreements.py` | Present-weather codes for the 18 ISD vs IEM disagreements, writes `results/isd_vs_iem_disagreement_codes.csv` | `data/isd/` (raw ISD), `data/nfl-game-weather/raw/asos/` |
| `scripts/chart.py` | Draws `results/rain_vs_dry_deltas_2014-2025.png` from `results/results_rerun.csv` | matplotlib |
| `scripts/stations.py` | `map` builds `results/isd/station-map.csv`; `dl primary` and `dl fallback` download the ISD files, one request per station-season, from the NCEI Data Service API | `data/isd/isd-history.csv` from https://www.ncei.noaa.gov/pub/data/noaa/isd-history.csv ; `inputs/stadiums.json` (shipped) |
| `scripts/build_precip.py` | Builds the ISD flags `results/isd/game-precip.csv` from the raw ISD files | `data/isd/` from `stations.py dl`, `data/nfl/` |

Order for a full rebuild: `stations.py dl primary`, `stations.py dl fallback`, `stations.py map`, `build_precip.py`, `rerun.py`, `iem_recompute.py`, `extra_checks.py`, `diag_disagreements.py`, `chart.py`. See `CODE.md` for details.

## What was tested

Tested on 10 December 2026 on Windows 11 with Python 3.12.10, numpy 2.5.5 and pandas 3.1.1 (matplotlib 3.11.2 for the chart). The inputs were the local copies used for the published analysis: the nflverse files and the ISD downloads as saved in November 2026, the 1 December 2026 nflverse 2026 stats file, and a local working copy of the dataset repo at its commit `8990ef4`. Each script was run from this folder and its output compared with the shipped file:

- `rerun.py`: all 154 rows of `results_rerun.csv` and the six other output files (`games_per_season.csv`, `isd_vs_iem_stations.csv`, `isd_vs_iem_games_joined.csv`, `isd_vs_iem_confusion.csv`, `isd_vs_iem_disagreements.csv`, `isd_vs_iem_summary.csv`) are byte-identical to the shipped files. Headline rows for `C_IEM_2014-2025` (294 rain / 1,878 dry games): QB passing yards -8.548 (-11.936, -5.160), WR/TE receiving yards -9.039 (-12.424, -5.654), RB rush yards +1.906 (-2.736, +6.547).
- `make_lib_v2.py`: the regenerated `wbl_v2.py` is identical to the shipped one.
- `iem_recompute.py`: the recomputed rain category matches the dataset's category on 2,449 of 2,449 games (100.00%), maximum precipitation difference 0.0005 in; the output file is identical.
- `extra_checks.py`, `diag_disagreements.py`, `chart.py`: output files (`coverage_by_season.csv`, `isd_vs_iem_disagreement_codes.csv`, the PNG) are identical.
- `stations.py map` and `build_precip.py`: regenerated `results/isd/station-map.csv` and `results/isd/game-precip.csv` are identical to the shipped files, built from the local ISD files.

Not tested:

- The downloads: nflverse files, the IEM requests behind the dataset repo, and `stations.py dl` (NCEI) were not re-run. A fresh download may differ from the files used here.
- A fresh clone of `smartprophq/nfl-game-weather` (the tested copy was a local working copy).
- A fresh virtual environment from `requirements.txt`, and macOS or Linux.
- Whether the 2014 to 2025 rows change if the 2026 input files change. The headline rows filter to seasons 2014 to 2025, but this was not checked separately.

## Code changes from the working copy

The scripts were written for a Windows working folder with absolute paths. The only edits for this repository are path changes (plus a BOM removed from `chart.py`), listed per file in `CODE.md`. No statistics or logic were changed. `write_report.py` and `patch_report.py` from the working folder are not included (they write an internal report, not part of the analysis).

## License

- Code (`scripts/`): MIT, see LICENSE.
- Text, tables, CSVs and the chart in this repository: CC BY 4.0, with attribution to SmartProp.net and to nflverse for the underlying data.

## Contact

SmartProp.net. X: [@SmartPropHQ](https://x.com/SmartPropHQ). Write-up: https://smartprop.net/research/nfl-rain-player-production/

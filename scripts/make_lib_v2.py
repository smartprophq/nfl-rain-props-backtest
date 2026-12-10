"""Creates wbl_v2.py from the ORIGINAL wind_backtest_lib.py (untouched) by patching only the season range and the two
loaders. Everything else (add_baseline, bucket_stats, compare, prepare_market, mid_scoring_games, MARKETS) is copied
byte for byte. Run: python -I make_lib_v2.py ; then diff to see the changes."""
import os
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # repo root
src = open(B + r"/scripts/wind_backtest_lib.py", encoding="utf-8").read()

def rep(s, old, new):
    assert s.count(old) == 1, old[:40]
    return s.replace(old, new)

src = rep(src, "SEASONS = range(2014, 2025 + 1)",
          "# V2 NOTE: copy of wind_backtest_lib.py. ONLY SEASONS and load_games/load_players were changed.\n"
          "SEASONS = range(2014, 2026 + 1)   # V2: 2026 added (in-progress season; separate out-of-sample check only)")
src = rep(src, '''def load_games(data_dir):
    g = pd.read_csv(os.path.join(data_dir, "games.csv"))
    g = g[(g.game_type == "REG") & g.season.isin(SEASONS)].copy()''',
'''def load_games(games_files):
    """V2: games_files = [(path, season_min, season_max), ...]. 2014-2025 come from the same local games.csv the
    original used; 2026 from a newer nflverse games.csv (checked identical to the original for 2014-2025)."""
    parts = []
    for path, lo, hi in games_files:
        x = pd.read_csv(path)
        parts.append(x[x.season.between(lo, hi)])
    g = pd.concat(parts, ignore_index=True)
    g = g[(g.game_type == "REG") & g.season.isin(SEASONS)].copy()''')
src = rep(src, '''def load_players(data_dir, games):
    frames = []
    for s in SEASONS:
        f = pd.read_csv(os.path.join(data_dir, f"stats_player_week_{s}.csv"), low_memory=False)''',
'''def load_players(stat_paths, games):
    """V2: stat_paths = {season: csv path}."""
    frames = []
    for s in SEASONS:
        f = pd.read_csv(stat_paths[s], low_memory=False)''')
open(B + r"/scripts/wbl_v2.py", "w", encoding="utf-8", newline="\n").write(src)
print("written")

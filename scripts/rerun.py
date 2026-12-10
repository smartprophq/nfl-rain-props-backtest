"""Rain re-run with IEM ASOS flags (nfl-game-weather dataset) alongside the original NOAA ISD flags.
Method = the original study's (wbl_v2.py is a copy of wind_backtest_lib.py with only the loaders/season range changed):
leave-one-out season baseline, effect = mean((stat-base)/base), delta = rain minus dry, game-clustered 95% CI.
Rain = any rain (light + heavy), reference = dry; snow / other-precip games are in neither bucket (as in the original).
Run: python -I rerun.py   -> results/results_rerun.csv, results/games_per_season.csv, results/isd_vs_iem_*.csv
"""
import os, sys, math
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # repo root
R = B + "/data/nfl-game-weather"   # clone of github.com/smartprophq/nfl-game-weather
sys.path.insert(0, B + r"/scripts")
import wbl_v2 as W
OUT = B + r"/results"

games = W.load_games([(B + r"/data/nfl/games.csv", 2014, 2025), (R + r"/raw/games.csv", 2026, 2026)])
stat_paths = {s: B + rf"/data/nfl/stats_player_week_{s}.csv" for s in range(2014, 2026)}
stat_paths[2026] = B + "/data/nfl/stats_player_week_2026.csv"
players, _ = W.load_players(stat_paths, games)

# ---------------- flag tables ----------------
isd = pd.read_csv(B + r"/results/isd/game-precip.csv")
isd = isd[isd.category != "no_data"][["game_id", "season", "stadium_id", "station", "used_fallback", "category", "precip_in"]].copy()
isd["cat"] = isd.category.map({"dry": "dry", "rain": "rain", "snow": "snow", "other_precip": "other"})

ds = pd.read_csv(R + r"/data/nfl_game_weather.csv")
ds_all = ds.copy()
okmask = (ds.weather_status == "ok") & (ds.game_type == "REG") & ds.roof_actual.isin(["outdoors", "open"])
ds = ds[okmask].copy()
# the lib's "outdoor" is nflverse roof in (outdoors, open); require the same
ds = ds[ds.game_id.isin(games[games.outdoor].game_id)]
iem = ds[["game_id", "season", "stadium_id", "station_id", "used_fallback", "category", "precip_in"]].copy()
iem["cat"] = iem.category.map({"dry": "dry", "light_rain": "rain", "heavy_rain": "rain", "snow": "snow", "other": "other"})
assert iem.cat.notna().all()

def run(flags, label, season_lo, season_hi, markets=None, extra_sel=None):
    """flags: df game_id, cat. Returns list of result rows (any rain vs dry)."""
    fl = flags[flags.season.between(season_lo, season_hi)][["game_id", "cat"]]
    rows = []
    n_rain = int((fl.cat == "rain").sum()); n_dry = int((fl.cat == "dry").sum())
    for m in (markets or W.MARKETS):
        d = W.prepare_market(players, games, m)
        d = d.merge(fl, on="game_id", how="inner")
        d = d[d.outdoor & d.season.between(season_lo, season_hi)]
        b, r = d[d.cat == "rain"], d[d.cat == "dry"]
        if len(b) == 0 or len(r) == 0: continue
        c = W.compare(b, r)
        rows.append(dict(run=label, seasons=f"{season_lo}-{season_hi}", market=m, rain_games_in_bucket=n_rain,
                         dry_games_in_ref=n_dry, rain_games_with_players=b.game_id.nunique(),
                         dry_games_with_players=r.game_id.nunique(), n_pg_rain=c["n_player_games"], n_pg_dry=c["n_ref_player_games"],
                         delta_pct=c["delta_pct"], ci_lo=c["ci95_low"], ci_hi=c["ci95_high"], over_diff_pp=c["over_rate_diff_vs_calm_pp"]))
    return rows

res = []
# A. original ISD flags 2014-2024 (reproduction check of the original table)
res += run(isd, "A_ISD_2014-2024", 2014, 2024)
# B. IEM flags, 2014-2024, all IEM-eligible games;  B2 = IEM flags restricted to games in the ISD-usable set (flag-source effect only)
res += run(iem, "B_IEM_2014-2024", 2014, 2024)
iem_on_isd = iem[iem.game_id.isin(isd.game_id)]
res += run(iem_on_isd, "B2_IEM_on_ISD_game_set_2014-2024", 2014, 2024)
# C. IEM flags 2014-2025 (headline re-run) and halves
res += run(iem, "C_IEM_2014-2025", 2014, 2025)
res += run(iem, "C_half1_IEM_2014-2021", 2014, 2021)
res += run(iem, "C_half2_IEM_2022-2025", 2022, 2025)
res += run(iem, "B_half2_IEM_2022-2024", 2022, 2024)
res += run(isd, "A_half1_ISD_2014-2021", 2014, 2021)
res += run(isd, "A_half2_ISD_2022-2024", 2022, 2024)
res += run(iem, "D_2025_only_IEM", 2025, 2025)
# E. 2026 to date, separate out-of-sample check (not pooled)
res += run(iem, "E_2026_to_date_IEM", 2026, 2026)
R_ = pd.DataFrame(res)
R_.to_csv(OUT + r"/results_rerun.csv", index=False)

# ---------------- games per season ----------------
def per_season(f, name):
    t = f.groupby(["season", "cat"]).game_id.nunique().unstack().fillna(0).astype(int)
    t["source"] = name
    return t.reset_index()
ps = pd.concat([per_season(isd, "ISD"), per_season(iem, "IEM")])
ps.to_csv(OUT + r"/games_per_season.csv", index=False)

# ---------------- ISD vs IEM agreement, 2014-2024 ----------------
sm = pd.read_csv(B + r"/results/isd/station-map.csv")
st = pd.read_csv(R + r"/data/stations.csv")
cmp_st = sm[["stadium_id", "primary_icao", "primary_km", "fallback_icao"]].merge(
    st[["stadium_id", "station_id", "station_km", "fallback_station_id"]], on="stadium_id", how="outer")
cmp_st["same_primary"] = cmp_st.primary_icao == cmp_st.station_id
cmp_st.to_csv(OUT + r"/isd_vs_iem_stations.csv", index=False)

j = isd[isd.season <= 2024].merge(iem[iem.season <= 2024], on="game_id", how="outer", suffixes=("_isd", "_iem"), indicator=True)
j.to_csv(OUT + r"/isd_vs_iem_games_joined.csv", index=False)
both = j[j._merge == "both"]
conf3 = pd.crosstab(both.cat_isd, both.cat_iem)
conf3.to_csv(OUT + r"/isd_vs_iem_confusion.csv")
dis = both[both.cat_isd != both.cat_iem][["game_id", "season_isd", "stadium_id_isd", "station", "station_id", "category_isd", "category_iem", "precip_in_isd", "precip_in_iem"]]
dis.to_csv(OUT + r"/isd_vs_iem_disagreements.csv", index=False)
rain_isd = both.cat_isd == "rain"; rain_iem = both.cat_iem == "rain"
summary = dict(
    isd_games_2014_2024=len(isd[isd.season <= 2024]), iem_eligible_games_2014_2024=len(iem[iem.season <= 2024]),
    in_both=len(both), isd_only=int((j._merge == "left_only").sum()), iem_only=int((j._merge == "right_only").sum()),
    agree_3way=int((both.cat_isd == both.cat_iem).sum()), disagree_3way=int((both.cat_isd != both.cat_iem).sum()),
    rain_flag_agree=int((rain_isd == rain_iem).sum()), rain_flag_disagree=int((rain_isd != rain_iem).sum()),
    isd_rain_iem_not=int((rain_isd & ~rain_iem).sum()), iem_rain_isd_not=int((~rain_isd & rain_iem).sum()),
    isd_rain_total=int(rain_isd.sum()), iem_rain_total=int(rain_iem.sum()),
    same_primary_station_stadiums=int(cmp_st.same_primary.sum()), stadiums_compared=int(cmp_st.same_primary.notna().sum()),
)
print(summary)
pd.Series(summary).to_csv(OUT + r"/isd_vs_iem_summary.csv", header=["value"])
# rain-vs-dry only (the games that enter the analysis): agreement among games ISD or IEM puts in rain/dry
rd = both[both.cat_isd.isin(["rain", "dry"]) | both.cat_iem.isin(["rain", "dry"])]
print("rain/dry-relevant games:", len(rd), "rain-flag disagreements:", int(((rd.cat_isd == "rain") != (rd.cat_iem == "rain")).sum()))
print(conf3)
print(dis.to_string())
print(cmp_st[~cmp_st.same_primary.fillna(False)].to_string())

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(R_[R_.market.isin(["QB passing yards", "QB completions", "WR/TE receptions", "WR/TE receiving yards", "K kicking points", "RB rush yards"])]
      .round(1).to_string())

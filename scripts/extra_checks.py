"""Extra coverage / agreement numbers for the rain re-run (reads out_v2 files + inputs, no network).
Run: python -I extra_checks.py"""
import os, sys
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # repo root
R = B + "/data/nfl-game-weather"   # clone of github.com/smartprophq/nfl-game-weather
OUT = B + r"/results"
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)

g = pd.read_csv(B + r"/data/nfl/games.csv"); g = g[(g.game_type == "REG") & g.season.between(2014, 2025)]
g26 = pd.read_csv(R + r"/raw/games.csv"); g26 = g26[(g26.game_type == "REG") & (g26.season == 2026)]
g = pd.concat([g, g26])
out = g[g.roof.isin(["outdoors", "open"])]
ds = pd.read_csv(R + r"/data/nfl_game_weather.csv")
rec = pd.read_csv(OUT + r"/iem_recomputed.csv")

# 1. coverage per season: nflverse outdoor/open REG games vs IEM-eligible (weather_status ok, roof_actual outdoors/open)
d = ds[(ds.game_type == "REG")].set_index("game_id")
rows = []
for s, x in out.groupby("season"):
    ids = set(x.game_id)
    sub = d.loc[d.index.isin(ids)]
    ok = sub[(sub.weather_status == "ok") & sub.roof_actual.isin(["outdoors", "open"])]
    scored = x[x.home_score.notna()].shape[0]
    rows.append(dict(season=s, nflverse_outdoor_open_REG=len(ids), in_dataset=len(sub), iem_eligible=len(ok),
                     not_iem=len(sub) - len(ok), not_iem_status=";".join(f"{k}:{v}" for k, v in sub[~sub.index.isin(ok.index)].weather_status.value_counts().items()),
                     in_dataset_not_in_nflverse_outdoor=0))
cov = pd.DataFrame(rows)
cov.to_csv(OUT + r"/coverage_by_season.csv", index=False)
print(cov.to_string(index=False))

# 2. 2025 hourly precipitation coverage (recomputed from the raw ASOS download)
r25 = rec[rec.season == 2025]
reg25 = r25[r25.game_id.isin(out.game_id)]
print("2025 IEM games:", len(reg25), " routine reports in window min/median/max:", reg25.n_routine.min(), reg25.n_routine.median(), reg25.n_routine.max(),
      " hour-bins with p01i min/median:", reg25.p_bins.min(), reg25.p_bins.median(), " games with <2 bins:", int((reg25.p_bins < 2).sum()),
      " precip_in missing:", int(reg25.precip_in.isna().sum()))
print("all seasons min routine:", rec.n_routine.min(), " min bins:", rec.p_bins.min())

# 3. stations actually used per game: ISD vs IEM
isd = pd.read_csv(B + r"/results/isd/game-precip.csv"); isd = isd[isd.category != "no_data"]
sm = pd.read_csv(B + r"/results/isd/station-map.csv")
idmap = {}
for tag in ("primary", "fallback"):
    for a, b in zip(sm[tag + "_id"], sm[tag + "_icao"]): idmap[a] = b
isd["isd_icao"] = isd.station.map(idmap)
j = isd.merge(ds[["game_id", "station_id", "used_fallback"]], on="game_id", suffixes=("_isd", "_iem"))
j = j[j.season <= 2024]
print("games compared:", len(j), " same station ICAO used:", int((j.isd_icao == j.station_id).sum()), " different:", int((j.isd_icao != j.station_id).sum()))
print(j[j.isd_icao != j.station_id][["game_id", "stadium_id", "isd_icao", "station_id", "used_fallback_isd", "used_fallback_iem"]].to_string(index=False))

# 4. the 18 rain-flag disagreements: measured precip in each source
dis = pd.read_csv(OUT + r"/isd_vs_iem_disagreements.csv")
dis["rain_isd"] = dis.category_isd.eq("rain"); dis["rain_iem"] = dis.category_iem.isin(["light_rain", "heavy_rain"])
rd = dis[dis.rain_isd != dis.rain_iem]
print("rain-flag disagreements:", len(rd))
a = rd[rd.rain_isd & ~rd.rain_iem]; b = rd[~rd.rain_isd & rd.rain_iem]
print("ISD rain / IEM not rain:", len(a), " of which both sources measure 0.000 in:", int(((a.precip_in_isd == 0) & (a.precip_in_iem == 0)).sum()),
      " ISD precip>0:", int((a.precip_in_isd > 0).sum()))
print("IEM rain / ISD not rain:", len(b))
print(rd[["game_id", "category_isd", "category_iem", "precip_in_isd", "precip_in_iem"]].to_string(index=False))
# disagreements by season
print(rd.groupby("season_isd").size().to_string())
# 5. per-season any-rain counts by source (2014-2025 / 2026)
ps = pd.read_csv(OUT + r"/games_per_season.csv")
print(ps.to_string(index=False))

"""Independent re-computation of the IEM-based rain/snow/dry flags straight from the cached IEM ASOS downloads
(data/nfl-game-weather/raw/asos/*.csv), using the rules in the dataset's DATA_DICTIONARY.md (routine reports'
p01i summed per hour-ending bin, weighted by overlap with kickoff..kickoff+3.5 h; present-weather codes from routine +
special reports; same classification). Station per game = the station the dataset used (so this tests the flag logic and
the 2025 data coverage, not the station choice). Output: results/iem_recomputed.csv. No network access.
Run: python -I iem_recompute.py"""
import math, os, re, sys
import numpy as np, pandas as pd
sys.dont_write_bytecode = True
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # repo root
R = B + "/data/nfl-game-weather"   # clone of github.com/smartprophq/nfl-game-weather
WIN_H = 3.5
RAIN, SNOW, OTHER = {"RA", "DZ", "UP"}, {"SN", "SG"}, {"PL", "GR", "GS", "IC"}

_c = {}
def load(icao, season, kind):
    k = (icao, season, kind)
    if k in _c: return _c[k]
    p = os.path.join(R, "raw", "asos", f"{icao}_{season}_{kind}.csv")
    d = None
    if os.path.exists(p):
        d = pd.read_csv(p, dtype=str, keep_default_na=False)
        d["valid"] = pd.to_datetime(d["valid"])
        d["tr"] = d.p01i.eq("T")
        d["p"] = pd.to_numeric(d.p01i.replace({"M": np.nan, "T": "0"}), errors="coerce")
        d["tmpf"] = pd.to_numeric(d.tmpf.replace("M", np.nan), errors="coerce")
        d["wx"] = d.wxcodes.replace("M", "")
        d = d.sort_values("valid").reset_index(drop=True)
    _c[k] = d
    return d

def decode(s):
    r = sn = o = False
    for tok in str(s).split():
        t = tok.lstrip("+-")
        if t[:2] in ("VC", "BL", "DR"): continue
        ch = {t[i:i + 2] for i in range(0, len(t), 2)}
        r |= bool(ch & RAIN); sn |= bool(ch & SNOW); o |= bool(ch & OTHER)
    return r, sn, o

def hrs(ts): return ts.value / 3.6e12

def one(ko, icao, season):
    Rr, Ss = load(icao, season, "routine"), load(icao, season, "special")
    if Rr is None or Ss is None: return {"raw_file_missing": True}
    end = ko + pd.Timedelta(hours=WIN_H)
    rw = Rr[(Rr.valid >= ko) & (Rr.valid <= end)]
    sw = Ss[(Ss.valid >= ko) & (Ss.valid <= end)]
    out = {"n_routine": len(rw), "n_special": len(sw)}
    if len(rw) < 3: return out
    k, e = hrs(ko), hrs(end)
    near = Rr[(Rr.valid >= ko - pd.Timedelta(hours=2)) & (Rr.valid <= end + pd.Timedelta(hours=2))]
    bins = {}
    for t, v in zip(near.valid, near.p):
        if not np.isnan(v):
            E = math.ceil(hrs(t) - 1e-9); bins[E] = max(bins.get(E, 0.0), v)
    inch, nb = 0.0, 0
    for E, v in bins.items():
        ov = max(0.0, min(E, e) - max(E - 1, k))
        if ov > 0: nb += 1; inch += v * ov
    rain = snow = other = False
    for w in list(rw.wx) + list(sw.wx):
        a, b, c = decode(w); rain |= a; snow |= b; other |= c
    tf = rw.tmpf.mean()
    out.update(p_bins=nb, precip_in=inch if nb >= 2 else np.nan, rain=rain, snow=snow, other=other, temp_f=tf)
    return out

def classify(r):
    if r.get("precip_in") is None or (isinstance(r.get("precip_in"), float) and math.isnan(r["precip_in"])):
        has = False
    else: has = True
    if "rain" not in r: return "no_data"
    if r["snow"]: return "snow"
    if r["rain"]: return "light_rain" if (not has or r["precip_in"] < 0.10) else "heavy_rain"
    if has and r["precip_in"] > 0 and not r["other"]:
        if not np.isnan(r["temp_f"]) and r["temp_f"] <= 34: return "snow"
        return "light_rain" if r["precip_in"] < 0.10 else "heavy_rain"
    if r["other"] or (has and r["precip_in"] > 0): return "other"
    return "dry"

def main():
    d = pd.read_csv(R + r"/data/nfl_game_weather.csv")
    d = d[d.weather_status == "ok"].copy()
    rows = []
    for r in d.itertuples():
        ko = pd.Timestamp(r.kickoff_utc.replace("Z", "")).tz_localize(None)
        # season-file year: the dataset's raw files are keyed by season
        res = one(ko, r.station_id, r.season)
        res.update(game_id=r.game_id, season=r.season, station_id=r.station_id, ds_category=r.category, ds_precip_in=r.precip_in)
        res["rc_category"] = classify(res)
        rows.append(res)
    o = pd.DataFrame(rows)
    o.to_csv(B + r"/results/iem_recomputed.csv", index=False)
    ag = (o.rc_category == o.ds_category)
    print("games recomputed:", len(o), " category agreement with published dataset:", int(ag.sum()), f"({100*ag.mean():.2f}%)")
    print(o[~ag][["game_id", "ds_category", "rc_category", "ds_precip_in", "precip_in"]].to_string())
    pdiff = (o.precip_in - o.ds_precip_in).abs()
    print("max |precip diff| in:", np.nanmax(pdiff))
    print(o.groupby("season").agg(n=("game_id", "size"), min_routine=("n_routine", "min"), min_bins=("p_bins", "min")).to_string())

if __name__ == "__main__":
    main()

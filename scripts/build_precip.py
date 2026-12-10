r"""Step 1: per-game precipitation from NOAA ISD (NCEI Global Hourly) station data.
Run:  py -3.12 -I build_precip.py        -> results/isd/game-precip.csv

Rules (also written up in WEATHER-PRECIP-BACKTEST.md):
 * kickoff = gameday + gametime (US Eastern) -> UTC; window = [kickoff, kickoff + 3h30m]
 * liquid depth: AA1-AA4 (period hours, depth mm*10, condition, quality). 1-hour periods are binned to the
   hour-ending bin ceil(t); duplicates in a bin take the max (SPECI repeats). 2-6 hour periods only fill the
   remainder (period total minus 1-hour bins already seen) into hour bins that had no 1-hour report.
   Each bin counts in proportion to its overlap with the window.  Quality 2,3,6,7,9 dropped; 9999 = missing.
 * present weather in window: MW1-7 / AW1-7 (2-digit WMO-style code, quality ok) and AU1-9 (METAR descriptor,
   3rd token = precipitation type: 01 drizzle, 02 rain, 03 snow, 04 snow grains, 05 ice crystals, 06 ice pellets,
   07/08 hail, 09 unknown).
"""
import os, sys, math, json
import numpy as np, pandas as pd
from zoneinfo import ZoneInfo
sys.dont_write_bytecode = True
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # repo root
sys.path.insert(0, B + r"/scripts")
import wind_backtest_lib as W

RAIN_WW = set(range(50, 68)) | {80, 81, 82, 91, 92, 95, 96, 97, 99}   # drizzle, rain, freezing rain/drizzle, rain showers, TS with rain
SNOW_WW = {70, 71, 72, 73, 74, 75, 77, 85, 86, 68, 69, 83, 84}         # snow, snow grains, snow showers, and rain/snow mixes
OTHER_WW = {40, 41, 42, 76, 78, 79, 87, 88, 89, 90, 93, 94, 98}        # unknown precip, ice crystals/pellets, hail, etc (neither rain nor snow)
RAIN_AU, SNOW_AU, OTHER_AU = {1, 2}, {3, 4}, {5, 6, 7, 8, 9}
BADQ = set("2367") | {"9"}
WIN_H = 3.5
KB = (B + r"/data/isd")

def kickoff_utc(g):
    et = ZoneInfo("America/New_York")
    out = []
    for d, t in zip(g.gameday, g.gametime):
        t = t if isinstance(t, str) and ":" in t else "13:00"
        ts = pd.Timestamp(f"{d} {t}", tz=et).tz_convert("UTC").tz_localize(None)
        out.append(ts)
    return pd.Series(out, index=g.index)

_cache = {}
def load_station(sid, year):
    key = (sid, year)
    if key in _cache: return _cache[key]
    u, w = sid.split("-")
    fn = os.path.join(KB, f"{u}{w}_{year}.csv")
    res = None
    if os.path.exists(fn) and os.path.getsize(fn) > 100:
        d = pd.read_csv(fn, dtype=str)
        d = d[~d.REPORT_TYPE.fillna("").str.strip().isin(["SOD", "SOM", "SOSOD", "SHEF", "PCP15", "PCP60", "AUTO"])] if "REPORT_TYPE" in d else d
        d["t"] = pd.to_datetime(d.DATE)
        res = d.sort_values("t").reset_index(drop=True)
    _cache[key] = res
    return res

def split_q(s):
    return s.split(",") if isinstance(s, str) else None

def parse_reports(d, cols_aa):
    """-> list of (t_epoch_h, period_h, depth_mm) valid precip reports"""
    reps = []
    for c in cols_aa:
        if c not in d: continue
        for t, s in zip(d.t, d[c]):
            p = split_q(s)
            if not p or len(p) < 4: continue
            try: h = int(p[0]); dep = int(p[1])
            except: continue
            if dep == 9999 or p[3] in BADQ or p[2] in ("1", "5", "6", "7", "8"): continue
            reps.append((t.value / 3.6e12, h, dep / 10.0))   # epoch hours
    return reps

def codes_for(d_win):
    rain = snow = other = False
    ev_t = []
    for c in [c for c in d_win.columns if c[:2] in ("AW", "MW") and c[2:].isdigit()]:
        for t, s in zip(d_win.t, d_win[c]):
            p = split_q(s)
            if not p or len(p) < 2 or p[1] in BADQ: continue
            try: x = int(p[0])
            except: continue
            hit = False
            if x in RAIN_WW: rain = True; hit = True
            if x in SNOW_WW: snow = True; hit = True
            if x in OTHER_WW: other = True; hit = True
            if hit: ev_t.append(t.value / 3.6e12)
    for c in [c for c in d_win.columns if c.startswith("AU") and c[2:].isdigit()]:
        for t, s in zip(d_win.t, d_win[c]):
            p = split_q(s)
            if not p or len(p) < 7 or p[6] in BADQ: continue
            try: x = int(p[2])
            except: continue
            hit = False
            if x in RAIN_AU: rain = True; hit = True
            if x in SNOW_AU: snow = True; hit = True
            if x in OTHER_AU: other = True; hit = True
            if hit: ev_t.append(t.value / 3.6e12)
    return rain, snow, other, ev_t

def one_game(ko, sid):
    """ko: naive UTC Timestamp. returns dict or None if station unusable."""
    parts = []
    for y in {ko.year, (ko - pd.Timedelta(hours=8)).year, (ko + pd.Timedelta(hours=5)).year}:
        # files are Sep 1(y) - Jan 31(y+1): season-file year = y if month>=8 else y-1
        pass
    sy = ko.year if ko.month >= 8 else ko.year - 1
    d = load_station(sid, sy)
    if d is None: return None
    k = ko.value / 3.6e12; e = k + WIN_H
    lo = ko - pd.Timedelta(hours=8); hi = ko + pd.Timedelta(hours=4)
    near = d[(d.t >= lo) & (d.t <= hi)]
    win = near[(near.t >= ko) & (near.t <= ko + pd.Timedelta(hours=WIN_H))]
    n_obs = len(win)
    span = (win.t.max() - win.t.min()).total_seconds() / 3600 if n_obs else 0.0
    if n_obs < 3 or span < 2.0: return {"n_obs": n_obs}
    aa = [c for c in near.columns if c.startswith("AA") and c[2:].isdigit()]
    reps = parse_reports(near, aa)
    est = {}
    for t, h, dep in reps:
        if h == 1:
            E = math.ceil(t - 1e-9)
            est[E] = max(est.get(E, 0.0), dep)
    for t, h, dep in sorted([r for r in reps if 2 <= r[1] <= 6], key=lambda r: r[1]):
        Ee = math.ceil(t - 1e-9)
        cov = range(Ee - h + 1, Ee + 1)
        rem = dep - sum(est.get(c, 0.0) for c in cov)
        empty = [c for c in cov if c not in est]
        if rem > 0.05 and empty:
            for c in empty: est[c] = rem / len(empty)
    covered = set()
    for t, h, dep in reps:
        Ee = math.ceil(t - 1e-9)
        for c in range(Ee - h + 1, Ee + 1): covered.add(c)
    n_aa = sum(1 for c in covered if min(c, e) - max(c - 1, k) > 0)
    mm = 0.0; bins_wet = set()
    for E, v in est.items():
        ov = max(0.0, min(E, e) - max(E - 1, k))
        if ov > 0 and v > 0: mm += v * ov; bins_wet.add(E)
    rain, snow, other, ev = codes_for(win)
    for t in ev:
        E = math.ceil(t - 1e-9); bins_wet.add(E)
    tmp = []
    for s in win.get("TMP", []):
        p = split_q(s)
        if p and p[0][1:] != "9999" and p[1] not in BADQ:
            try: tmp.append(int(p[0]) / 10.0)
            except: pass
    tf = (np.mean(tmp) * 9 / 5 + 32) if tmp else np.nan
    return {"n_obs": n_obs, "precip_mm": mm, "rain_code": rain, "snow_code": snow, "other_code": other,
            "hours_precip": len(bins_wet), "n_aa_bins": n_aa, "temp_f_station": tf}

def classify(r):
    if r.get("precip_mm") is None or (isinstance(r.get("precip_mm"), float) and math.isnan(r["precip_mm"])): return "no_data"
    mm = r["precip_mm"]
    if r["snow_code"]: return "snow"
    if r["rain_code"]: return "rain"
    if mm > 0 and not r["other_code"]:
        tf = r["temp_f_station"]
        return "snow" if (not math.isnan(tf) and tf <= 34) else "rain"   # backup rule when no code but measurable precip
    if r["other_code"] or mm > 0: return "other_precip"
    return "dry"

def main():
    g = W.load_games(B + r"/data/nfl")
    g = g[g.outdoor].copy()
    g["ko"] = kickoff_utc(g)
    m = pd.read_csv(B + r"/results/isd/station-map.csv").set_index("stadium_id")
    m["intl"] = m.index.isin(["FRA00", "GER00", "LON00", "LON01", "LON02", "MEX00", "SAO00"])   # no usable precip depth (AA) -> dropped
    rows = []
    for i, r in enumerate(g.itertuples()):
        rec = {"game_id": r.game_id, "season": r.season, "week": r.week, "gameday": r.gameday, "stadium_id": r.stadium_id,
               "roof": r.roof, "kickoff_utc": r.ko, "wind": r.wind, "temp": r.temp}
        got = None
        for tag in ("primary", "fallback"):
            sid = m.loc[r.stadium_id, tag + "_id"]
            res = one_game(r.ko, sid)
            if res and "precip_mm" in res and (res["n_aa_bins"] >= 2 or res["rain_code"] or res["snow_code"] or res["other_code"]) and not (m.loc[r.stadium_id, "intl"]):
                got = res; rec["station"] = sid; rec["used_fallback"] = (tag == "fallback"); break
            rec["n_obs_" + tag] = res["n_obs"] if res else -1
        if got: rec.update(got)
        rows.append(rec)
        if i % 400 == 0: print(i, flush=True)
    out = pd.DataFrame(rows)
    out["category"] = [classify(r) for r in out.to_dict("records")]
    out["precip_in"] = out.precip_mm / 25.4
    out.to_csv(B + r"/results/isd/game-precip.csv", index=False)
    print(out.category.value_counts())

if __name__ == "__main__":
    main()




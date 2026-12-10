"""For each rain-flag disagreement between ISD and IEM: the present-weather observations inside the window in each source.
Read-only diagnostic; imports the ORIGINAL build_precip.py only for its readers (main() is guarded, no side effects).
Run: python -I diag_disagreements.py"""
import os, sys
import pandas as pd
sys.dont_write_bytecode = True
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # repo root
R = B + "/data/nfl-game-weather"   # clone of github.com/smartprophq/nfl-game-weather
sys.path.insert(0, B + r"/scripts")
import build_precip as P

dis = pd.read_csv(B + r"/results/isd_vs_iem_disagreements.csv")
dis = dis[(dis.category_isd == "rain") != dis.category_iem.isin(["light_rain", "heavy_rain"])]
gp = pd.read_csv(B + r"/results/isd/game-precip.csv").set_index("game_id")
ds = pd.read_csv(R + r"/data/nfl_game_weather.csv").set_index("game_id")
rows = []
for r in dis.itertuples():
    ko = pd.Timestamp(gp.loc[r.game_id, "kickoff_utc"])
    end = ko + pd.Timedelta(hours=3.5)
    # ISD present-weather hits in window
    sid = r.station
    u, w = sid.split("-")
    sy = ko.year if ko.month >= 8 else ko.year - 1
    d = P.load_station(sid, sy)
    win = d[(d.t >= ko) & (d.t <= end)]
    isd_hits = []
    for c in [c for c in win.columns if (c[:2] in ("AW", "MW") and c[2:].isdigit()) or (c.startswith("AU") and c[2:].isdigit())]:
        for t, s in zip(win.t, win[c]):
            if isinstance(s, str) and s.strip(): isd_hits.append(f"{t:%H:%M} {c}={s}")
    # IEM wxcodes in window (routine + special)
    iem_hits = []
    for kind in ("routine", "special"):
        x = pd.read_csv(R + rf"/raw/asos/{r.station_id}_{sy}_{kind}.csv", dtype=str, keep_default_na=False)
        x["valid"] = pd.to_datetime(x["valid"])
        x = x[(x.valid >= ko) & (x.valid <= end) & (x.wxcodes != "M")]
        iem_hits += [f"{t:%H:%M} {k[0].upper()} {w_}" for t, w_, k in zip(x.valid, x.wxcodes, [kind] * len(x))]
    rows.append((r.game_id, r.category_isd, r.category_iem, "; ".join(isd_hits)[:200], "; ".join(iem_hits)[:200]))
for x in rows:
    print(x[0], "| ISD:", x[1], "| IEM:", x[2]); print("   ISD codes:", x[3] or "(none)"); print("   IEM wxcodes:", x[4] or "(none)")
pd.DataFrame(rows, columns=["game_id", "category_isd", "category_iem", "isd_codes_in_window", "iem_wxcodes_in_window"]).to_csv(
    B + r"/results/isd_vs_iem_disagreement_codes.csv", index=False)

"""Chart: rain vs dry, % change vs each player's own season norm, QB passing yards / WR-TE receiving yards / RB rushing yards,
IEM-flag re-run 2014-2025 (run C_IEM_2014-2025 in results/results_rerun.csv). All numbers are read from that CSV.
Dataviz skill: one series (slot 1 blue), thin marks, 8px+ dots with 2px surface ring, recessive grid, direct labels,
text in text inks (never the series colour). Output 2x PNG. Run: python -I chart.py"""
import os, sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.dont_write_bytecode = True
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # repo root
df = pd.read_csv(B + r"/results/results_rerun.csv")
c = df[df.run == "C_IEM_2014-2025"].set_index("market")
rows = [("QB passing yards", "QB passing yards"), ("WR/TE receiving yards", "WR/TE receiving yards"), ("RB rush yards", "RB rushing yards")]
n_rain = int(c.rain_games_in_bucket.iloc[0]); n_dry = int(c.dry_games_in_ref.iloc[0])

SURF, INK1, INK2, GRID, S1 = "#ffffff", "#191919", "#666666", "#e6e6e6", "#257de0"
fig, ax = plt.subplots(figsize=(7.0, 4.0), dpi=200)   # 1400 x 800 px = 2x of 700 x 400
fig.patch.set_facecolor(SURF); ax.set_facecolor(SURF)
for i, (key, label) in enumerate(rows):
    y = len(rows) - 1 - i
    r = c.loc[key]
    ax.plot([r.ci_lo, r.ci_hi], [y, y], color=S1, lw=2, solid_capstyle="round", zorder=2)
    ax.plot([r.delta_pct], [y], "o", ms=9, mfc=S1, mec=SURF, mew=2, zorder=3)
    ax.text(12.0, y, f"{r.delta_pct:+.1f}%\n[{r.ci_lo:+.1f}, {r.ci_hi:+.1f}]", va="center", ha="left", fontsize=8.5, color=INK1, linespacing=1.5)
    ax.text(-0.012, y, f"{label}\n{int(r.rain_games_with_players):,} rain / {int(r.dry_games_with_players):,} dry games",
            transform=ax.get_yaxis_transform(), va="center", ha="right", fontsize=8.5, color=INK1, linespacing=1.5)
ax.axvline(0, color=INK2, lw=1, zorder=1)
ax.set_xlim(-16, 21); ax.set_ylim(-0.6, len(rows) - 0.4)
ax.set_yticks([]); ax.set_xticks([-15, -10, -5, 0, 5, 10])
ax.set_xticklabels(["-15%", "-10%", "-5%", "0", "+5%", "+10%"], fontsize=8, color=INK2)
ax.xaxis.grid(True, color=GRID, lw=0.8, zorder=0); ax.set_axisbelow(True)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color(GRID); ax.tick_params(axis="x", length=0, pad=6)
ax.set_xlabel("Change vs the player's own season average, rain minus dry games", fontsize=8.5, color=INK2, labelpad=8)
fig.subplots_adjust(left=0.30, right=0.97, top=0.74, bottom=0.30)
fig.text(0.03, 0.935, "Rain and NFL player output, 2014-2025 regular seasons", fontsize=12.5, color=INK1, fontweight="bold", ha="left")
fig.text(0.03, 0.835, f"{n_rain} rain games vs {n_dry:,} dry games, outdoor US stadiums (rows: games with a qualifying player).\nDot = estimate, line = 95% interval, clustered by game.",
         fontsize=8.5, color=INK2, ha="left")
fig.text(0.03, 0.075, "Rain = any rain between kickoff and 3.5 h after, at the nearest airport weather station. Baseline = the player's season average\n"
         "excluding that game. Sources: nflverse (CC BY 4.0); Iowa Environmental Mesonet ASOS archive (public domain). Analysis: SmartProp.",
         fontsize=7, color=INK2, ha="left", va="center", linespacing=1.5)
out = B + r"/results/rain_vs_dry_deltas_2014-2025.png"
fig.savefig(out, dpi=200, facecolor=SURF)
print(out)


# -*- coding: utf-8 -*-
# =============================================================================
#  STEP 4 — deposit position: depocentre (★ thickest point) and centroid (● thickness-weighted centre)
# =============================================================================
#  ★ depocentre = cell with the largest Δz  |  ● centroid = Σ(Δz·position) / Σ(Δz)
#  Only cells with Δz > 3 mm inside the depositional window (Distance 0–4 m, |Width| < 2.0 m)
#  Output:
#    tables/centroid_depocentre.csv           ★ ● positions, ★–● distance, mean thickness, volume, spread
#    tables/cumulative_axis.csv               cumulative deposit: centroid, depocentre and Width of the
#                                             thickest point in each 0.5 m Distance interval
#    figures/centroid_depocentre_migration.png  migration of ★ ● through the runs
#  Run step01 first  |  Run: python step04_centroid_depocentre.py
# =============================================================================
import numpy as np, csv
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import figure_style
import config as C
from common import *

d = load_dems()                                   # float32 as stored
Dist, Width = grid2d(d["baseline"].shape)
win = window_mask(Dist, Width)

# ---------- (1) table: depocentre and centroid of each run ----------
res, rows = [], []
for a, b in PAIRS:
    c = d[b] - d[a]
    pk, ct, dep = depocentre_centroid(c, win, Dist, Width)
    res.append((pk, ct))
    w = np.nan_to_num(dep); W = w.sum()
    mean   = float(np.nanmean(dep))                                              # mean thickness (mm)
    vol    = float(np.nansum(dep)*CELL_L)                                        # deposited volume (L)
    spread = float(np.sqrt((w*((Dist-ct[0])**2 + (Width-ct[1])**2)).sum()/W))   # spread around the centroid (m)
    off    = float(np.hypot(pk[0]-ct[0], pk[1]-ct[1]))                           # distance ★ to ● (m)
    rows.append((b, round(pk[0], 2), round(pk[1], 2), round(pk[2], 0), round(ct[0], 2), round(ct[1], 2),
                 round(off, 2), round(mean, 1), round(vol, 1), round(spread, 2)))
header = ["run", "peak_Dist_m", "peak_Width_m", "peak_thick_mm", "centroid_Dist_m", "centroid_Width_m",
          "peak_centroid_offset_m", "mean_thick_mm", "volume_L", "spread_m"]
with open(outpath(C.TAB_DIR, "centroid_depocentre.csv"), "w", newline="", encoding="utf-8-sig") as fp:
    wr = csv.writer(fp); wr.writerow(header); wr.writerows(rows)
print(",".join(header)); [print(",".join(str(v) for v in r)) for r in rows]

# ---------- (2) axis of the cumulative deposit (Run 5 − initial bed) ----------
BIN = 0.5
BIN_CENTRES = np.arange(C.WIN_DIST[0] + BIN, C.WIN_DIST[1], BIN)       # 0.5, 1.0, ... 3.5 m
c = d[RUNS[-1]].astype(np.float64) - d["baseline"].astype(np.float64)
D64, W64 = Dist, Width
dep = win & np.isfinite(c) & (c > C.THR)
w = np.where(dep, c, 0.0)
cent_D = (w*D64).sum()/w.sum(); cent_W = (w*W64).sum()/w.sum()
i_pk = np.argmax(np.where(dep, c, -np.inf))
with open(outpath(C.TAB_DIR, "cumulative_axis.csv"), "w", newline="", encoding="utf-8-sig") as fp:
    wr = csv.writer(fp)
    wr.writerow(["item", "Distance_m", "Width_m", "thickness_mm"])
    wr.writerow(["cumulative_centroid", round(cent_D, 3), round(cent_W, 3), ""])
    for d0 in BIN_CENTRES:
        k = dep & (np.abs(D64 - d0) < BIN/2)
        if not k.any():                                    # no deposit in this interval -> leave the row empty
            wr.writerow([f"max_thickness_bin_{d0:.1f}m", round(float(d0), 1), "", ""]); continue
        i = np.argmax(np.where(k, c, -np.inf))
        wr.writerow([f"max_thickness_bin_{d0:.1f}m", round(float(d0), 1), round(float(W64.flat[i]), 3),
                     round(float(c.flat[i]), 1)])
    wr.writerow(["cumulative_depocentre", round(float(D64.flat[i_pk]), 3), round(float(W64.flat[i_pk]), 3),
                 round(float(c.flat[i_pk]), 1)])
print(f"cumulative centroid: Distance = {cent_D:.2f} m, Width = {cent_W:+.3f} m")

# ---------- (3) map: migration of ★ ● ----------
pk = [r[0] for r in res]; ct = [r[1] for r in res]
cum = d[RUNS[-1]] - d["baseline"]; cumm = np.where(np.abs(cum) < C.THR, np.nan, cum)
fig, ax = plt.subplots(figsize=(7, 8))
ax.imshow(hillshade(d[RUNS[-1]])[:, ::-1], cmap="gray", origin="upper", extent=EXT, aspect="equal", vmin=0, vmax=1)
ax.imshow(cumm[:, ::-1], cmap="RdBu", origin="upper", extent=EXT, aspect="equal", vmin=-C.VLIM, vmax=C.VLIM, alpha=0.4)
ax.plot([p[1] for p in pk], [p[0] for p in pk], "-", color="k", lw=1.4, zorder=4)           # ★ path
ax.plot([q[1] for q in ct], [q[0] for q in ct], "--", color="#8C510A", lw=1.4, zorder=4)    # ● path
for i in range(len(RUNS)):
    ax.scatter(pk[i][1], pk[i][0], s=320, marker="*", color="yellow", edgecolor="k", zorder=6,
               label="depocentre" if i == 0 else None)
    ax.scatter(ct[i][1], ct[i][0], s=140, marker="o", color="#E69F00", edgecolor="k", linewidth=1.2, zorder=6,
               label="centroid" if i == 0 else None)
    ax.text(pk[i][1], pk[i][0], str(i+1), ha="center", va="center", fontsize=7, fontweight="bold", color="k", zorder=9)
    ax.text(ct[i][1], ct[i][0], str(i+1), ha="center", va="center", fontsize=7.5, fontweight="bold", color="k", zorder=9)
ax.set_xlabel("Width (m)"); ax.set_ylabel("Distance (m)"); ax.set_xlim(*MAP_WLIM)
ax.legend(loc="lower right", fontsize=9, labelspacing=1.3, handleheight=2.0, borderpad=0.8)
out = outpath(C.FIG_DIR, "centroid_depocentre_migration.png")
fig.savefig(out, dpi=150, bbox_inches="tight"); plt.close(fig); print("Saved:", out)

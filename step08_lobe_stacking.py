# -*- coding: utf-8 -*-
# =============================================================================
#  STEP 8 — planform lobe-stacking map
# =============================================================================
#  The main lobe of each run (largest contiguous body > 20 mm inside the window) is drawn Run 1 -> Run 5,
#  later runs on top of earlier ones (visible colour = uncovered part) | Run 1 drawn as a dashed outline (almost fully covered)
#  + ★ depocentre and ● centroid of the cumulative deposit (Run 5 − initial bed, > 3 mm inside the window)
#  Output:
#    figures/lobe_stacking_map.png      main lobes of all runs drawn on one map
#    tables/lobe_stacking.csv           lobe area of each run, area still visible after stacking, composite size
#  Run step01 first  |  Run: python step08_lobe_stacking.py
# =============================================================================
import numpy as np, csv
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import figure_style
from matplotlib.colors import ListedColormap, to_rgb
from matplotlib.patches import Patch, Rectangle
from matplotlib.lines import Line2D
import config as C
from common import *

d = load_dems(np.float32)
nx, ny = d["baseline"].shape
Dist, Width = grid2d((nx, ny))
win = window_mask(Dist, Width)

# ---------- (1) map: cell value = number of the latest run with lobe there ----------
top = np.zeros((nx, ny), dtype=int); lobes = {}
for i, (a, b) in enumerate(PAIRS, start=1):
    m = main_lobe(d[b] - d[a], win); lobes[b] = m
    top[m] = i
union = top > 0

# ---------- (2) numbers ----------
with open(outpath(C.TAB_DIR, "lobe_stacking.csv"), "w", newline="", encoding="utf-8-sig") as fp:
    w = csv.writer(fp)
    w.writerow(["run", "lobe_area_m2", "visible_area_after_stacking_m2"])
    for i, k in enumerate(RUNS, start=1):
        w.writerow([NAMES[k], round(lobes[k].sum()*CELL_M2, 2), round((top == i).sum()*CELL_M2, 2)])
    w.writerow([])
    w.writerow(["composite_proximal_m", round(Dist[union].min(), 2)])
    w.writerow(["composite_distal_m", round(Dist[union].max(), 2)])
    w.writerow(["composite_length_m", round(Dist[union].max() - Dist[union].min(), 2)])
    w.writerow(["composite_width_m", round(Width[union].max() - Width[union].min(), 2)])
    w.writerow(["composite_Width_min_m", round(Width[union].min(), 2)])
    w.writerow(["composite_Width_max_m", round(Width[union].max(), 2)])

# ---------- (3) centroid / depocentre of the cumulative deposit ----------
cum = d[RUNS[-1]] - d["baseline"]
dep = win & np.isfinite(cum) & (cum > C.THR)
wt = np.where(dep, cum, 0.0)
cD = (wt*Dist).sum()/wt.sum(); cW = (wt*Width).sum()/wt.sum()
cidx = np.unravel_index(np.nanargmax(np.where(dep, cum, np.nan)), cum.shape)
pD, pW = Dist[cidx], Width[cidx]
print(f"cumulative depocentre: Distance = {pD:.2f} m, Width = {pW:+.2f} m, {cum[cidx]:.0f} mm")
print(f"cumulative centroid:   Distance = {cD:.2f} m, Width = {cW:+.3f} m")

# ---------- (4) stacking map ----------
colors = C.COLORS
edge = {k: tuple(0.65*v for v in to_rgb(colors[k])) for k in RUNS}      # outline = same colour, darker
EDGE_LW, R1_LW = 0.35, 0.6
WW = C.WIN_WIDTH
fig, ax = plt.subplots(figsize=(6.5, 6.8))
for i, k in enumerate(RUNS, start=1):
    m = lobes[k]
    ax.imshow(np.where(m, 1.0, np.nan)[:, ::-1], cmap=ListedColormap([colors[k]]), vmin=0, vmax=1,
              origin="upper", extent=EXT, aspect="equal", interpolation="nearest", zorder=2*i)
    ax.contour(Width, Dist, m.astype(float), levels=[0.5], colors=[edge[k]], linewidths=EDGE_LW, zorder=2*i+1)
ax.add_patch(Rectangle((-WW, C.WIN_DIST[0]), 2*WW, C.WIN_DIST[1]-C.WIN_DIST[0],
                       fill=False, ec="0.4", lw=0.8, ls=":", zorder=19))          # depositional window
ax.contour(Width, Dist, lobes[RUNS[0]].astype(float), levels=[0.5], colors=[edge[RUNS[0]]],
           linewidths=R1_LW, linestyles="--", zorder=20)
ax.scatter(pW, pD, s=240, marker="*", color="w", edgecolor="k", lw=1.0, zorder=30)
ax.scatter(cW, cD, s=110, marker="o", color="w", edgecolor="k", lw=1.2, zorder=30)
ax.axhline(0, color="k", lw=1.2, ls="--", zorder=21)
ax.text(WW + 0.05, -0.04, "BoS", va="bottom", ha="right", fontsize=9)
ax.set_xlim(-WW - 0.1, WW + 0.1); ax.set_ylim(C.WIN_DIST[1] + 0.1, -0.3)
ax.set_xlabel("Width (m)"); ax.set_ylabel("Distance (m)")
h = [Patch(fc=colors[k], ec=edge[k], lw=EDGE_LW, label=NAMES[k]) for k in RUNS][::-1]
h[-1] = Line2D([0], [0], color=edge[RUNS[0]], lw=R1_LW, ls="--", label=f"{NAMES[RUNS[0]]} (outline)")
h.append(Line2D([], [], ls="", marker="o", mfc="w", mec="k", mew=1.2, ms=8, label="Cumulative centroid"))
h.append(Line2D([], [], ls="", marker="*", mfc="w", mec="k", mew=1.0, ms=12, label="Cumulative depocentre"))
ax.legend(handles=h, loc="upper right", bbox_to_anchor=(1.0, 0.92), fontsize=8.5, frameon=False,
          labelspacing=0.85, handletextpad=0.8, borderaxespad=0.3)
out = outpath(C.FIG_DIR, "lobe_stacking_map.png")
fig.savefig(out, dpi=300, bbox_inches="tight"); plt.close(fig); print("Saved:", out)

# -*- coding: utf-8 -*-
# =============================================================================
#  STEP 2 — DoD (DEM of Difference) + deposited/eroded volume inside the depositional window
# =============================================================================
#  DoD of each run = DEM after the run − DEM before the run   (positive = deposition, negative = erosion)
#  Volume = sum of Δz of cells with |Δz| > 3 mm inside the window (Distance 0–4 m, |Width| < 2.0 m) × cell area
#  Output:
#    tables/volume_window.csv      deposited/eroded/net volume per run + cumulative (L)
#    figures/dod_maps.png          DoD maps of the 5 runs + cumulative
#  Run step01 first  |  Run: python step02_dod_volumes.py
# =============================================================================
import numpy as np, csv
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import figure_style                     # figure font (Arial)
import config as C
from common import *

d = load_dems()                                       # float32 as stored
Dist, Width = grid2d(d["baseline"].shape)
win = window_mask(Dist, Width)

# ---------- (1) volumes ----------
def volumes(c):
    cc = np.where(win & np.isfinite(c), c, np.nan)
    depo = np.nansum(cc[cc > C.THR]) * CELL_L
    eros = np.nansum(cc[cc < -C.THR]) * CELL_L
    return depo, eros, depo + eros

pairs = PAIRS + [("baseline", RUNS[-1])]               # 5 runs + whole sequence
rows = []
for a, b in pairs:
    dep, ero, net = volumes(d[b] - d[a])
    rows.append((f"{b} vs {a}", round(dep, 1), round(ero, 1), round(net, 1)))
with open(outpath(C.TAB_DIR, "volume_window.csv"), "w", newline="", encoding="utf-8-sig") as fp:
    w = csv.writer(fp); w.writerow(["pair", "deposition_L", "erosion_L", "net_L"]); w.writerows(rows)
print("pair              depo(L)  eros(L)   net(L)")
for r in rows: print(f"  {r[0]:16s} {r[1]:7.1f} {r[2]:8.1f} {r[3]:8.1f}")

# ---------- (2) DoD maps: one panel per run + cumulative ----------
def panel(ax, zpre, zpost, title):
    c = zpost - zpre; cc = np.where(np.abs(c) < C.THR, np.nan, c)          # hide cells changing < 3 mm
    ax.imshow(hillshade(zpost)[:, ::-1], cmap="gray", origin="upper", extent=EXT, aspect="equal", vmin=0, vmax=1)
    im = ax.imshow(cc[:, ::-1], cmap="RdBu", origin="upper", extent=EXT, aspect="equal",
                   vmin=-C.VLIM, vmax=C.VLIM, alpha=0.6)                   # red = erosion, blue = deposition
    ax.set_title(title, fontsize=10, fontweight="bold")
    ax.set_xlabel("Width (m)", fontsize=10); ax.set_ylabel("Distance (m)")
    ax.set_xlim(*MAP_WLIM)
    return im

titles = [f"Run {NUM[b]}\nQ = {C.Q[b]} m³ h⁻¹" for a, b in PAIRS] + [f"Cumulative (Runs 1–{len(RUNS)})"]
fig, axes = plt.subplots(2, 3, figsize=(15, 12), gridspec_kw={"hspace": 0.22})
for ax, (a, b), t in zip(axes.flat, pairs, titles):
    im = panel(ax, d[a], d[b], t)
cb = fig.colorbar(im, ax=axes, shrink=0.6, location="right", pad=0.02); cb.set_label("Elevation change (mm)")
out = outpath(C.FIG_DIR, "dod_maps.png")
fig.savefig(out, dpi=150, bbox_inches="tight"); plt.close(fig)
print("Saved:", out)

# -*- coding: utf-8 -*-
# =============================================================================
#  STEP 7 — run-pair comparison figures
# =============================================================================
#  (a) map: main-lobe outlines (> 20 mm) of the 2 runs overlain + centroid (●) + depocentre (★) with run numbers
#      black lines = positions of the sections used in (b), (c)
#  (b),(c) run-specific elevation change (post-run − pre-run surface, 9-point smoothing) along the chosen sections
#      ▼ = position of the maximum increase (inside the window)
#  Run pairs and sections are set in config.py (COMPARE)
#  Output: figures/compare_R2_R4.png, figures/compare_R1_R5.png   (file names are set in COMPARE)
#  Run step01 and step04 first (★ ● positions are read from tables/centroid_depocentre.csv)
#  Run: python step07_compare_runs.py
# =============================================================================
import numpy as np, os, csv
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import figure_style
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import config as C
from common import *

d = load_dems(np.float64)
Dist, Width = axes1d(d["baseline"].shape)
DD, WW = np.meshgrid(Dist, Width, indexing="ij")
win = window_mask(DD, WW)
order = np.argsort(Width); Ws = Width[order]
D_END = Dist[np.isfinite(d["baseline"]).any(axis=1)].max()
MAP_W = C.COMPARE_MAP_W or C.WIN_WIDTH                    # None = width of the depositional window
light = lambda c, a=0.35: tuple(a*x + (1-a) for x in to_rgb(c))
colors = C.COLORS

tab = os.path.join(C.TAB_DIR, "centroid_depocentre.csv")
if not os.path.exists(tab): raise SystemExit("Not found: " + tab + "\n -> run step04_centroid_depocentre.py first")
cent = {r["run"]: r for r in csv.DictReader(open(tab, encoding="utf-8-sig"))}

lat = lambda k, dd: smooth(d[k][int(np.argmin(np.abs(Dist-dd))), :][order])
lon = lambda k, ww: smooth(d[k][:, int(np.argmin(np.abs(Width-ww)))])


def section(r, sec):
    """sec = a number (lateral section at that Distance) or ("lon", Width) (longitudinal section)
    Returns the x-axis, the elevation increase, and the range searched for the maximum"""
    if isinstance(sec, tuple):
        inc = lon(r, sec[1]) - lon(PREV[r], sec[1]); return Dist, inc, (Dist > 0) & (Dist <= D_END)
    inc = lat(r, sec) - lat(PREV[r], sec); return Ws, inc, np.abs(Ws) < C.WIN_WIDTH


def figure(ra, rb, sections, fname):
    f = plt.figure(figsize=(7.0, 5.6))
    gs = f.add_gridspec(len(sections), 2, width_ratios=[1.0, 1.25], wspace=0.28, hspace=0.45,
                        left=0.08, right=0.98, top=0.90, bottom=0.10)
    # ---- (a) map ----
    ax = f.add_subplot(gs[:, 0])
    la = main_lobe(d[ra] - d[PREV[ra]], win).astype(float); lb = main_lobe(d[rb] - d[PREV[rb]], win).astype(float)
    ax.contourf(Width, Dist, la, levels=[0.5, 1.5], colors=[light(colors[ra])], zorder=1)
    ax.contour(Width, Dist, la, levels=[0.5], colors=[colors[ra]], linewidths=1.4, zorder=2)
    ax.contourf(Width, Dist, lb, levels=[0.5, 1.5], colors=[light(colors[rb])], zorder=3)
    ax.contour(Width, Dist, la, levels=[0.5], colors=[colors[ra]], linewidths=1.0, alpha=0.35, zorder=4)  # covered part of the first outline (faded)
    ax.contour(Width, Dist, lb, levels=[0.5], colors=[colors[rb]], linewidths=1.4, zorder=5)
    ax.axhline(0, color="0.55", lw=0.7, ls=":", zorder=0)
    ax.text(-MAP_W + 0.05, 0.05, "BoS", fontsize=7, va="top")
    for r in (ra, rb):
        c = cent[r]; n = str(NUM[r])
        ax.scatter(float(c["centroid_Width_m"]), float(c["centroid_Dist_m"]), s=110, marker="o",
                   color=colors[r], edgecolor="k", lw=0.8, zorder=5)
        ax.text(float(c["centroid_Width_m"]), float(c["centroid_Dist_m"]), n, ha="center", va="center",
                fontsize=6.5, fontweight="bold", color="w", zorder=6)
        ax.scatter(float(c["peak_Width_m"]), float(c["peak_Dist_m"]), s=240, marker="*",
                   color=colors[r], edgecolor="k", lw=0.8, zorder=5)
        ax.text(float(c["peak_Width_m"]), float(c["peak_Dist_m"]), n, ha="center", va="center",
                fontsize=6, fontweight="bold", color="w", zorder=6)
    for sec in sections:                                   # section lines
        if isinstance(sec, tuple):
            ax.plot([sec[1], sec[1]], [-0.3, C.WIN_DIST[1]], color="k", lw=1.0, zorder=4.5)
            ax.text(sec[1]+0.04, C.WIN_DIST[1]-0.05, f"Width = {sec[1]:.0f} m" if sec[1] == 0 else f"Width = {sec[1]:+.1f} m",
                    ha="left", va="bottom", fontsize=7, zorder=8,
                    bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.85))
        else:
            ax.plot([-MAP_W, MAP_W], [sec, sec], color="k", lw=1.0, zorder=4.5)
            ax.text(MAP_W-0.05, sec-0.04, f"{sec:.0f} m", ha="right", va="bottom", fontsize=7, zorder=8,
                    bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.85))
    ax.set_xlim(-MAP_W, MAP_W); ax.set_ylim(C.WIN_DIST[1], -0.3); ax.set_aspect("equal")
    ax.set_xlabel("Width (m)", fontsize=8); ax.set_ylabel("Distance (m)", fontsize=8)
    ax.tick_params(labelsize=7); ax.grid(alpha=0.25, lw=0.5)
    ax.text(0.02, 0.99, "(a)", transform=ax.transAxes, fontweight="bold", va="top", fontsize=9)
    # ---- (b),(c) sections: run-specific elevation increase ----
    for i, sec in enumerate(sections):
        bx = f.add_subplot(gs[i, 1]); is_lon = isinstance(sec, tuple)
        for r in (ra, rb):
            x, inc, rng = section(r, sec)
            bx.plot(x, inc, color=colors[r], lw=1.3)
            j = np.nanargmax(np.where(rng, inc, -np.inf))
            bx.plot(x[j], inc[j], "v", color=colors[r], mec="k", mew=0.6, ms=6, zorder=5)
            print(f"  {fname}: {r} {sec}: max increase {inc[j]:.0f} mm at {x[j]:+.2f} m")
        bx.axhline(0, color="k", lw=0.5)
        ylim = (C.COMPARE_YLIM_LON if is_lon else C.COMPARE_YLIM_LAT) or bx.get_ylim()    # None = automatic
        if is_lon:
            bx.axvline(0, color="0.55", lw=0.7, ls=":"); bx.text(0.04, ylim[1]-5, "BoS", fontsize=7, va="top")
            bx.set_xlim(*(C.COMPARE_XLIM_LON or (float(Dist.min()), float(D_END)))); bx.set_xlabel("Distance (m)", fontsize=8)
            ttl = "Width = 0 m (inlet axis)" if sec[1] == 0 else f"Width = {sec[1]:+.1f} m"
        else:
            bx.set_xlim(-C.WIN_WIDTH, C.WIN_WIDTH); bx.set_xlabel("Width (m)", fontsize=8)
            ttl = f"Distance = {sec:.0f} m"
        bx.set_ylim(*ylim)
        bx.set_title(ttl, fontsize=8, fontweight="bold", pad=2)
        bx.set_ylabel("Elevation change (mm)", fontsize=7.5); bx.tick_params(labelsize=7); bx.grid(alpha=0.25, lw=0.5)
        bx.text(0.02, 0.95, "(" + "bcdef"[i] + ")", transform=bx.transAxes, fontweight="bold", va="top", fontsize=9)
    # ---- one legend ----
    h = [Patch(fc=light(colors[r]), ec=colors[r], lw=1.2, label=f"{NAMES[r]} lobe / profile") for r in (ra, rb)] + \
        [Line2D([], [], ls="", marker="o", mfc="w", mec="k", ms=7, label="Centroid"),
         Line2D([], [], ls="", marker="*", mfc="w", mec="k", ms=10, label="Depocentre"),
         Line2D([], [], ls="", marker="v", mfc="w", mec="k", ms=6, label="Maximum increase"),
         Line2D([], [], color="k", lw=1.0, label="Section line")]
    f.legend(handles=h, ncol=4, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, 0.995), frameon=False,
             columnspacing=1.2, handlelength=1.6)
    out = outpath(C.FIG_DIR, fname)
    f.savefig(out, dpi=300); plt.close(f); print("Saved:", out)


for ra, rb, sections, fname in C.COMPARE:
    figure(ra, rb, sections, fname)

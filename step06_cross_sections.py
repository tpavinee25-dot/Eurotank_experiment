# -*- coding: utf-8 -*-
# =============================================================================
#  STEP 6 — lateral and longitudinal cross-sections + numbers measured on them
# =============================================================================
#  A cross-section = elevation profile of every surface (initial bed + after each run) along a chosen line
#    - smoothed with a 9-point moving average (= 18 mm), for display only
#    - each run's deposit is shaded as "preserved layer" (parts removed by later runs are not shaded)
#    - V.E. × 5 = vertical axis exaggerated 5 times relative to the horizontal axis
#  Output:
#    figures/section_locations.png               map of section locations (10 × 15.5 cm)
#    figures/cross_sections_lateral.png          lateral sections, full A4 page
#    figures/cross_sections_longitudinal.png     longitudinal sections, landscape 24 cm (+ _rot90)
#    tables/cross_channel_bos.csv                channel width/floor at Distance −1 m, floor at the BoS
#    tables/cross_lateral_increment.csv          maximum increase per run at Distance 1, 2, 3 m
#    tables/cross_lateral_cumulative.csv         maximum cumulative aggradation at Distance 1, 2, 3 m
#    tables/cross_longitudinal_increment.csv     maximum increase per run along the 5 longitudinal lines
#  Run step01 first  |  Run: python step06_cross_sections.py
# =============================================================================
import numpy as np, csv
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import figure_style
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import MultipleLocator
from PIL import Image
import config as C
from common import *

d = load_dems(np.float64)
Dist, Width = axes1d(d["baseline"].shape)
order = np.argsort(Width); Ws = Width[order]                      # Width sorted from low to high
LIGHT = 0.40                                                      # fill colour = 40% run colour + 60% white
fill = {k: tuple(LIGHT*c + (1-LIGHT) for c in to_rgb(C.COLORS[k])) for k in RUNS}
PAD_MM = 10

lat = lambda k, dd: smooth(d[k][int(np.argmin(np.abs(Dist-dd))), :][order])    # lateral section at Distance = dd
lon = lambda k, ww: smooth(d[k][:, int(np.argmin(np.abs(Width-ww)))])         # longitudinal section at Width = ww


def fill_layers(ax, x, p):
    tp = preserved_tops(p)
    for a, b in PAIRS:
        ax.fill_between(x, tp[a], tp[b], where=tp[b] > tp[a], color=fill[b], lw=0, zorder=1, interpolate=True)


def legend_handles(lw0, lw1):
    return [Line2D([0], [0], color=C.COLORS["baseline"], lw=lw0, ls="--", label=NAMES["baseline"])] + \
           [Patch(fc=fill[k], ec=C.COLORS[k], lw=lw1, label=NAMES[k]) for k in RUNS]


# =============================================================================
#  (1) lateral sections (full A4 portrait page, 9–10 pt text at print size)
# =============================================================================
with plt.rc_context({"xtick.labelsize": 9, "ytick.labelsize": 9}):
    profs = [{k: lat(k, dd) for k in ALL} for dd in C.LAT_DIST]
    xlim = C.LAT_XLIM or MAP_WLIM
    ax_w, left, right, gap, top, bot = 4.6, 0.75, 0.15, 0.42, 0.62, 0.45      # inches
    inx = (Ws >= xlim[0]) & (Ws <= xlim[1])
    yl = []
    for p in profs:                                    # y-range of each panel (min/max ± 10 mm)
        z = np.concatenate([p[k][inx] for k in ALL])
        yl.append((np.floor((np.nanmin(z)-PAD_MM)/10)*10, np.ceil((np.nanmax(z)+PAD_MM)/10)*10))
    ipm = ax_w/(xlim[1]-xlim[0])
    hh = [(hi-lo)/1000.*C.VE*ipm for lo, hi in yl]     # panel heights following the V.E.
    fw = left+ax_w+right; fh = sum(hh)+gap*(len(hh)-1)+top+bot
    f = plt.figure(figsize=(fw, fh))
    g = f.add_gridspec(len(hh), 1, height_ratios=hh, hspace=gap*len(hh)/sum(hh),
                       left=left/fw, right=1-right/fw, top=1-top/fh, bottom=bot/fh)
    axs = []
    for i, (p, dd, (lo, hi)) in enumerate(zip(profs, C.LAT_DIST, yl)):
        ax = f.add_subplot(g[i], sharex=axs[0] if axs else None); axs.append(ax)
        fill_layers(ax, Ws, p)
        for k in ALL:
            ax.plot(Ws, p[k], color=C.COLORS[k], lw=0.9 if k == "baseline" else 1.1,
                    ls="--" if k == "baseline" else "-", label=NAMES[k], zorder=3)
        ax.set_xlim(*xlim); ax.set_ylim(lo, hi); ax.set_aspect(C.VE/1000., adjustable="box")
        ax.set_title(minus(f"Distance = {dd:.1f} m"), fontsize=10, fontweight="bold", pad=3)
        ax.set_ylabel("Elevation (mm)", fontsize=10); ax.grid(alpha=0.3, lw=0.5, zorder=0)
        ax.tick_params(labelsize=9)
        if i < len(hh)-1: ax.tick_params(labelbottom=False)
    axs[-1].set_xlabel("Width (m)", fontsize=10)
    axs[-1].annotate(f"V.E. × {C.VE}", xy=(1, 0), xycoords="axes fraction", xytext=(0, -20),
                     textcoords="offset points", ha="right", va="top", fontsize=9, annotation_clip=False)
    axs[0].legend(handles=legend_handles(0.9, 1.1), ncol=6, fontsize=9, loc="lower center",
                  bbox_to_anchor=(0.5, 1.16), frameon=False, handlelength=1.6, columnspacing=1.0)
    out = outpath(C.FIG_DIR, "cross_sections_lateral.png")
    f.savefig(out, dpi=300, bbox_inches="tight"); plt.close(f); print("Saved:", out)

# =============================================================================
#  (2) map of section locations (solid = lateral, dashed = longitudinal shown, dotted = other lines in LON_ALL)
# =============================================================================
cum = d[RUNS[-1]] - d["baseline"]; cum = np.where(np.abs(cum) < C.THR, np.nan, cum)
cm = 1/2.54
fig, ax = plt.subplots(figsize=(10*cm, 15.5*cm))
fig.subplots_adjust(left=0.15, right=0.86, top=0.89, bottom=0.09)
ax.imshow(hillshade(d[RUNS[-1]])[:, ::-1], cmap="gray", origin="upper", extent=EXT, aspect="equal", vmin=0, vmax=1)
ax.imshow(cum[:, ::-1], cmap="RdBu", origin="upper", extent=EXT, aspect="equal", vmin=-C.VLIM, vmax=C.VLIM, alpha=0.4)
WL = MAP_WLIM
for dd in C.LAT_DIST:
    ax.axhline(dd, color="k", lw=1.3)
    ax.text(WL[1]+0.06, dd, minus(f"{dd:.0f} m"), fontsize=9, va="center", ha="left", clip_on=False)
for ww in sorted(set(C.LON_ALL) | set(C.LON_SELECTED)):
    if ww in C.LON_SELECTED:
        ax.axvline(ww, color="k", lw=1.3, ls="--")
        ax.text(ww, EXT[3]-0.06, minus(f"{ww:+.1f} m") if ww != 0 else "0.0 m", fontsize=9, ha="center",
                va="bottom", rotation=90, clip_on=False)
    else:
        ax.axvline(ww, color="0.35", lw=0.7, ls=":")
ax.set_xlim(*WL); ax.set_ylim(EXT[2], EXT[3]); ax.xaxis.set_major_locator(MultipleLocator(1))
ax.tick_params(labelsize=9)
ax.set_xlabel("Width (m)", fontsize=10); ax.set_ylabel("Distance (m)", fontsize=10)
out = outpath(C.FIG_DIR, "section_locations.png")
fig.savefig(out, dpi=300); plt.close(fig); print("Saved:", out)

# =============================================================================
#  (3) longitudinal sections, 3 columns × 2 rows (24 cm wide), same y-range in every panel
# =============================================================================
XLIM = C.LON_XLIM or (float(Dist.min()), float(Dist[np.isfinite(d["baseline"]).any(axis=1)].max()))   # None = full scanned length
prof = {w: {k: lon(k, w) for k in ALL} for w in C.LON_SELECTED}
inx = (Dist >= XLIM[0]) & (Dist <= XLIM[1])
zall = np.concatenate([prof[w][k][inx] for w in prof for k in ALL])
YL = (np.floor((np.nanmin(zall)-PAD_MM)/10)*10, np.ceil((np.nanmax(zall)+PAD_MM)/10)*10)
FW = 24/2.54
LM, MID, RM, TOP, BOT, GAP = 0.58, 0.16, 0.08, 0.28, 0.45, 0.40
AX_W = (FW - LM - 2*MID - RM)/3; AX_H = (YL[1]-YL[0])/1000.*C.VE*AX_W/(XLIM[1]-XLIM[0])
FH = TOP + 2*AX_H + 1*GAP + BOT
ttl = lambda ww: minus(f"Width = {ww:+.1f} m") if ww != 0 else "Width = 0.0 m (inlet axis)"
f = plt.figure(figsize=(FW, FH))
for n, w in enumerate(C.LON_SELECTED):
    col, row = n % 3, n // 3                                     # top row 3 panels, bottom row 2 panels + legend slot
    xa = LM + col*(AX_W+MID); ya = FH - TOP - (row+1)*AX_H - row*GAP
    ax = f.add_axes([xa/FW, ya/FH, AX_W/FW, AX_H/FH])
    p = prof[w]; fill_layers(ax, Dist, p)
    for k in ALL:
        ax.plot(Dist, p[k], color=C.COLORS[k], lw=0.8 if k == "baseline" else 1.0,
                ls="--" if k == "baseline" else "-", zorder=3)
    ax.axvline(0, color="gray", lw=0.6, ls=":", zorder=2)
    ax.text(0.01, 0.06, "BoS", transform=ax.get_xaxis_transform(), fontsize=8.5, va="bottom",
            bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.8), zorder=4)
    ax.set_xlim(*XLIM); ax.set_ylim(*YL)
    ax.set_title(ttl(w), fontsize=9, fontweight="bold", pad=3)
    if col == 0: ax.set_ylabel("Elevation (mm)", fontsize=9)
    ax.grid(alpha=0.3, lw=0.5, zorder=0)
    xlabel = (row == 1 or col == 2)
    ax.tick_params(labelsize=8, labelbottom=xlabel)
    if xlabel: ax.set_xlabel("Distance (m)", fontsize=9)
    if col > 0: ax.tick_params(labelleft=False)
sx = (LM + 2*(AX_W + MID))/FW; sy = (FH - TOP - 2*AX_H - GAP)/FH; sw = AX_W/FW; sh = AX_H/FH
f.legend(handles=legend_handles(0.9, 1.0), ncol=2, fontsize=9, loc="center", bbox_to_anchor=(sx+sw/2, sy+sh*0.52),
         frameon=False, handlelength=1.8, columnspacing=1.6, labelspacing=0.6)
f.text(sx+sw/2, sy+sh*0.08, f"V.E. × {C.VE}", ha="center", va="center", fontsize=9)
out = outpath(C.FIG_DIR, "cross_sections_longitudinal.png")
f.savefig(out, dpi=300); plt.close(f)
Image.open(out).rotate(90, expand=True).save(out.replace(".png", "_rot90.png"), dpi=(300, 300))
print("Saved:", out, "(+ _rot90)  y-range", YL, "mm")

# =============================================================================
#  (4) Numbers measured on the cross-sections (from the smoothed lines, as seen in the figures)
# =============================================================================
def write(name, header, rows):
    with open(outpath(C.TAB_DIR, name), "w", newline="", encoding="utf-8-sig") as fp:
        w = csv.writer(fp); w.writerow(header); w.writerows(rows)

D_END = Dist[np.isfinite(d["baseline"]).any(axis=1)].max()            # downstream end of the scanned area
rows = []                                                              # (4a) channel + BoS per surface
for k in ALL:
    p = lat(k, C.CH_DIST)
    i = np.where((p < C.CH_LEVEL) & (np.abs(Ws) < C.CH_HALFW))[0]
    cw = Ws[i].max() - Ws[i].min() if len(i) else np.nan                # channel width at the 200 mm level
    fl = np.nanmin(p[np.abs(Ws) < C.FLOOR_HALFW])                       # lowest channel floor
    b = lat(k, 0.0); m = (Ws >= C.BOS_FLOOR_W[0]) & (Ws <= C.BOS_FLOOR_W[1])
    rows.append([k, round(cw, 2), round(fl, 0), round(float(np.nanmean(b[m])), 0)])
write("cross_channel_bos.csv", ["surface", "channel_width_Dm1_m", "channel_floor_min_Dm1_mm", "bos_floor_mean_D0_mm"], rows)

rows = []                                                              # (4b) lateral increase per run
for a, k in PAIRS:
    for dd in C.METRIC_LAT_DIST:
        inc = lat(k, dd) - lat(a, dd)
        j = np.nanargmax(np.where(np.abs(Ws) < C.WIN_WIDTH, inc, -np.inf))
        rows.append([k, dd, round(float(inc[j]), 0), round(float(Ws[j]), 2)])
write("cross_lateral_increment.csv", ["run", "Distance_m", "max_increase_mm", "Width_at_max_m"], rows)

rows = []                                                              # (4c) lateral cumulative aggradation
for dd in C.METRIC_LAT_DIST:
    cu = lat(RUNS[-1], dd) - lat("baseline", dd)
    j = np.nanargmax(np.where(np.abs(Ws) < C.WIN_WIDTH, cu, -np.inf))
    rows.append([dd, round(float(cu[j]), 0), round(float(Ws[j]), 2)])
write("cross_lateral_cumulative.csv", ["Distance_m", "max_cumulative_mm", "Width_at_max_m"], rows)

basin = (Dist > 0) & (Dist <= D_END)                                   # (4d) longitudinal increase per run
slope = (Dist > C.METRIC_SLOPE_DIST[0]) & (Dist < C.METRIC_SLOPE_DIST[1])
rows = []
for ww in C.LON_SELECTED:
    for a, k in PAIRS:
        inc = lon(k, ww) - lon(a, ww)
        j = np.nanargmax(np.where(basin, inc, -np.inf))
        i = np.where(basin & (inc > C.INC_THR))[0]
        d0, d1 = (round(float(Dist[i].min()), 2), round(float(Dist[i].max()), 2)) if len(i) else ("", "")
        rows.append([ww, k, round(float(inc[j]), 0), round(float(Dist[j]), 2), d0, d1,
                     round(float(np.nanmean(inc[slope])), 1)])
write("cross_longitudinal_increment.csv",
      ["Width_m", "run", "basin_max_increase_mm", "Distance_at_max_m",
       "Distance_start_gt20mm_m", "Distance_end_gt20mm_m", "slope_mean_change_mm"], rows)
print("Saved cross_*.csv tables | end of scanned area: Distance =", round(D_END, 3), "m")

# -*- coding: utf-8 -*-
# =============================================================================
#  STEP 5 — lobe geometry: length, width, area, L/W, proximal/distal limits
# =============================================================================
#  main lobe = largest contiguous body (8-connected) of cells with Δz > 20 mm inside the window (Distance 0–4 m, |Width| < 2.0 m)
#  length = proximal to distal edge (Distance) | width = leftmost to rightmost edge (Width) | area = number of cells × 4 mm²
#  "touches_..." = the lobe touches the lateral window limit or the end of the scanned area -> minimum value (open symbol)
#  Output:
#    tables/lobe_geometry.csv                   lobe dimensions per run
#    figures/lobe_maps_and_geometry.png         combined (a) maps + (b)(c)(d) graphs, landscape 24 × 15 cm
#    figures/lobe_maps_and_geometry_rot90.png   same figure rotated 90° (fits a portrait page directly)
#    (if ALSO_MAKE_LOBE_FIG_SEPARATE = True) lobe_outline_maps.png + lobe_geometry_graphs.png
#  Run step01 first  |  Run: python step05_lobe_geometry.py
# =============================================================================
import numpy as np, csv, gc
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import figure_style
from matplotlib.gridspec import GridSpec
from PIL import Image
import config as C
from common import *

d = load_dems()                       # float32 (saves memory) — the metrics below use float64, one pair at a time
Dist, Width = grid2d(d["baseline"].shape)
win = window_mask(Dist, Width)
D_SCAN_MAX = Dist[np.isfinite(d["baseline"])].max()       # downstream end of the scanned area
D_LIM = min(C.WIN_DIST[1], D_SCAN_MAX)
TOL = 0.01                                                 # counted as touching a limit if within 1 cm

# ---------- (1) metrics + lobe-geometry table ----------
rows, lobes = [], []
for a, b in PAIRS:
    c = d[b].astype(np.float64) - d[a].astype(np.float64)
    m = main_lobe(c, win); lobes.append(m); del c
    dmin, dmax = Dist[m].min(), Dist[m].max(); wmin, wmax = Width[m].min(), Width[m].max()
    L, W = dmax - dmin, wmax - wmin
    rows.append(dict(run=b, prox=dmin, dist=dmax, L=L, W=W, LW=L/W, A=m.sum()*CELL_M2,
                     lat=(wmin <= -C.WIN_WIDTH+TOL) or (wmax >= C.WIN_WIDTH-TOL), down=dmax >= D_LIM-TOL))
with open(outpath(C.TAB_DIR, "lobe_geometry.csv"), "w", newline="", encoding="utf-8-sig") as fp:
    wr = csv.writer(fp)
    wr.writerow(["run", "proximal_limit_m", "distal_limit_m", "length_m", "width_m", "L_W_ratio", "area_m2",
                 "touches_lateral_limit", "touches_downstream_limit"])
    for r in rows:
        wr.writerow([r["run"], round(r["prox"], 2), round(r["dist"], 2), round(r["L"], 2), round(r["W"], 2),
                     round(r["LW"], 2), round(r["A"], 2), r["lat"], r["down"]])
for r in rows:
    print(f"{r['run']}: proximal {r['prox']:.2f}  distal {r['dist']:.2f}  L {r['L']:.2f}  W {r['W']:.2f}  "
          f"L/W {r['LW']:.2f}  A {r['A']:.2f}  touches_lateral {r['lat']}  touches_downstream {r['down']}")
print("End of scanned area: Distance =", round(D_SCAN_MAX, 3), "m")

x = np.arange(1, len(RUNS)+1); lbl = [NAMES[r] for r in RUNS]
L = np.array([r["L"] for r in rows]); W = np.array([r["W"] for r in rows])
A = np.array([r["A"] for r in rows]); LW = L/W
affL = np.array([r["down"] for r in rows]); affW = np.array([r["lat"] for r in rows])
affA = affL | affW; affLW = affL | affW
ylim = lambda v, fix: fix if fix else (0, float(np.max(v))*1.25)


def graphs(axs, s, lw_line, lw_edge, lw_open, fs_panel, fs_phase, phase_y, panel_xy):
    """Graphs (b) length/width (c) area (d) L/W — open symbols = values affected by the window/scan limit"""
    def series(ax, y, aff, color, marker, label):
        ax.plot(x, y, "-", color=color, lw=lw_line, zorder=1)
        kw = {"lw": lw_edge} if lw_edge else {}
        ax.scatter(x[~aff], y[~aff], s=s, marker=marker, color=color, edgecolor="k", zorder=3, label=label, **kw)
        ax.scatter(x[aff], y[aff], s=s, marker=marker, facecolor="white", edgecolor=color, lw=lw_open, zorder=3)
    series(axs[0], L, affL, "#1f4e79", "o", "Length"); series(axs[0], W, affW, "#c55a11", "s", "Width")
    axs[0].set_ylabel("Length / width (m)"); axs[0].set_ylim(*ylim(np.r_[L, W], C.LOBE_YLIM_LW))
    series(axs[1], A, affA, "#1f4e79", "o", None);  axs[1].set_ylabel("Area (m²)")
    axs[1].set_ylim(*ylim(A, C.LOBE_YLIM_AREA))
    series(axs[2], LW, affLW, "#1f4e79", "o", None); axs[2].set_ylabel("Length-to-width ratio")
    axs[2].set_ylim(*ylim(LW, C.LOBE_YLIM_RATIO))
    for ax, t in zip(axs, ["(b)", "(c)", "(d)"]):
        ax.set_xticks(x); ax.set_xticklabels(lbl); ax.set_xlim(0.6, len(RUNS)+0.4); ax.grid(axis="y", alpha=0.3)
        ax.axvline(C.PEAK_RUN_NUMBER, color="0.6", lw=0.8, ls=":")
        kw = {"fontsize": fs_panel} if fs_panel else {}
        ax.text(*panel_xy, t, transform=ax.transAxes, fontweight="bold", va="top", **kw)
        for xx, sname in C.PHASE_LABELS:
            ax.text(xx, phase_y, sname, transform=ax.get_xaxis_transform(), ha="center", fontsize=fs_phase,
                    color="0.25" if fs_phase == 10 else "0.3")


def lobe_map(ax, m, b, lw):
    """DoD map + white main-lobe outline"""
    c = d[b] - d[PREV[b]]
    cc = np.where(np.abs(c) < C.THR, np.nan, c)
    ax.imshow(hillshade(d[b])[:, ::-1], cmap="gray", origin="upper", extent=EXT, aspect="equal", vmin=0, vmax=1)
    im = ax.imshow(cc[:, ::-1], cmap="RdBu", origin="upper", extent=EXT, aspect="equal",
                   vmin=-C.VLIM, vmax=C.VLIM, alpha=0.6)
    ax.contour(Width, Dist, m.astype(float), levels=[0.5], colors="white", linewidths=lw)
    return im


# ---------- (2) combined figure: lobe maps + geometry graphs (landscape, print size 24 × 15 cm) ----------
FS_LAB, FS_TICK, FS_PHASE, FS_TITLE, FS_PANEL = 10, 9, 10, 10, 10.5
with plt.rc_context({"font.size": FS_TICK, "axes.labelsize": FS_LAB, "xtick.labelsize": FS_TICK,
                     "ytick.labelsize": FS_TICK, "legend.fontsize": FS_TICK}):
    cm = 1/2.54
    fig = plt.figure(figsize=(24*cm, 15*cm))
    gs = GridSpec(2, 6, figure=fig, height_ratios=[1.55, 1.0], width_ratios=[1, 1, 1, 1, 1, 0.07],
                  left=0.065, right=0.915, top=0.95, bottom=0.075, hspace=0.38, wspace=0.12)
    for i, m in enumerate(lobes):
        ax = fig.add_subplot(gs[0, i]); b = RUNS[i]
        im = lobe_map(ax, m, b, 0.8)
        ax.set_xlim(*MAP_WLIM); ax.set_ylim(EXT[2], EXT[3])
        ax.set_xticks([-1, 0, 1])
        ax.set_title(NAMES[b], fontsize=FS_TITLE, fontweight="bold", pad=3)
        ax.set_xlabel("Width (m)")
        if i == 0:
            ax.set_ylabel("Distance (m)")
            ax.text(0.04, 0.975, "(a)", transform=ax.transAxes, fontweight="bold", va="top", fontsize=FS_PANEL,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
        else:
            ax.tick_params(labelleft=False)
    cax = fig.add_subplot(gs[0, 5]); cb = fig.colorbar(im, cax=cax); cb.set_label("Elevation change (mm)")
    gsb = gs[1, :].subgridspec(1, 3, wspace=0.32)
    axs = [fig.add_subplot(gsb[0, k]) for k in range(3)]
    graphs(axs, s=34, lw_line=1.3, lw_edge=0.7, lw_open=1.5, fs_panel=FS_PANEL, fs_phase=FS_PHASE,
           phase_y=1.03, panel_xy=(0.03, 0.96))
    axs[0].legend(loc="lower center", frameon=False, ncol=2, handletextpad=0.3, columnspacing=1.0)
    out = outpath(C.FIG_DIR, "lobe_maps_and_geometry.png")
    fig.savefig(out, dpi=300); plt.close(fig); gc.collect()
    Image.open(out).rotate(90, expand=True).save(out.replace(".png", "_rot90.png"), dpi=(300, 300))
    print("Saved:", out, "(+ _rot90)")

# ---------- (3) separate version: the maps in one file, the three graphs in another ----------
if C.ALSO_MAKE_LOBE_FIG_SEPARATE:
    fig, axes = plt.subplots(1, len(RUNS), figsize=(20, 6.6))
    for i, (ax, m) in enumerate(zip(axes, lobes)):
        im = lobe_map(ax, m, RUNS[i], 0.9)
        ax.set_title(NAMES[RUNS[i]], fontsize=11, fontweight="bold"); ax.set_xlabel("Width (m)")
        if i == 0: ax.set_ylabel("Distance (m)")
    axes[0].text(0.03, 0.97, "(a)", transform=axes[0].transAxes, fontweight="bold", va="top",
                 bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))
    cb = fig.colorbar(im, ax=axes, shrink=0.6, location="right", pad=0.02); cb.set_label("Elevation change (mm)")
    out = outpath(C.FIG_DIR, "lobe_outline_maps.png")
    fig.savefig(out, dpi=150, bbox_inches="tight"); plt.close(fig); gc.collect(); print("Saved:", out)

    fig, axs = plt.subplots(1, 3, figsize=(13, 4.2))
    graphs(axs, s=55, lw_line=1.5, lw_edge=None, lw_open=1.8, fs_panel=None, fs_phase=9,
           phase_y=1.02, panel_xy=(0.02, 0.97))
    axs[0].legend(loc="lower center", frameon=False, ncol=2)
    fig.tight_layout()
    out = outpath(C.FIG_DIR, "lobe_geometry_graphs.png")
    fig.savefig(out, dpi=150, bbox_inches="tight"); plt.close(fig); print("Saved:", out)

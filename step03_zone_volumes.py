# -*- coding: utf-8 -*-
# =============================================================================
#  STEP 3 — sediment volume in 3 zones: slope channel / overbank / lobe
# =============================================================================
#  Zone definitions (DoD of each run = after − before, only |Δz| > 3 mm counted):
#    lobe     = depositional window: Distance 0–4 m, |Width| < 2.0 m
#    slope    = Distance −2.4 to 0 m, |Width| < 1.2 m
#    channel  = part of the slope between the two channel bank crests of the PRE-RUN surface
#               (crests found row by row from the profile smoothed over 25 points = 50 mm)
#    overbank = rest of the slope
#  Output:
#    tables/zone_volumes.csv              detailed values for every zone (L and %)
#    tables/zone_budget.csv               3 zones × deposition / erosion / net
#    figures/zone_volume_budget.png       bar chart, 4 bars per run
#    checks/zone_check.png                zone map — to check the zoning
#  Run step01 first  |  Run: python step03_zone_volumes.py
# =============================================================================
import numpy as np, csv
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import figure_style
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
import config as C
from common import *

d = load_dems(np.float64)
nx, ny = d["baseline"].shape
Dist, Width = axes1d((nx, ny))
DD, WW = np.meshgrid(Dist, Width, indexing="ij")
lobe  = (DD > C.WIN_DIST[0]) & (DD < C.WIN_DIST[1]) & (np.abs(WW) < C.WIN_WIDTH)
slope = (DD > C.SLOPE_DIST[0]) & (DD < C.SLOPE_DIST[1]) & (np.abs(WW) < C.SLOPE_WIDTH)


def channel_mask(z):
    """Channel = between the left and right bank crests (highest point of the smoothed profile on each side of the floor)"""
    m = np.zeros_like(z, dtype=bool)
    for i in np.where((Dist > C.SLOPE_DIST[0]) & (Dist < C.SLOPE_DIST[1]))[0]:
        p = smooth(z[i], C.CREST_SMOOTH)
        core = np.abs(Width) < C.CHANNEL_CORE
        if np.isnan(p[core]).all(): continue
        w_floor = Width[core][np.nanargmin(p[core])]                    # channel floor = lowest central point
        L = (Width > -C.CREST_SEARCH) & (Width < w_floor); R = (Width > w_floor) & (Width < C.CREST_SEARCH)
        if np.isnan(p[L]).all() or np.isnan(p[R]).all(): continue
        wl = Width[L][np.nanargmax(p[L])]; wr = Width[R][np.nanargmax(p[R])]   # the two bank crests
        m[i] = (Width > wl) & (Width < wr)
    return m & slope


# ---------- (1) volumes ----------
rows, masks = [], {}
for a, b in PAIRS:
    c = d[b] - d[a]
    c = np.where(np.isfinite(c) & (np.abs(c) > C.THR), c, 0.0)
    ch = channel_mask(d[a]); ob = slope & ~ch                          # zones from the PRE-RUN surface
    masks[b] = (ch, ob)
    v = {}
    for name, z in (("channel", ch), ("overbank", ob), ("lobe", lobe)):
        v[name+"_dep"] = c[z & (c > 0)].sum()*CELL_L
        v[name+"_ero"] = c[z & (c < 0)].sum()*CELL_L
    tot = v["channel_dep"] + v["overbank_dep"] + v["lobe_dep"]
    rows.append([b] + [round(v[k], 1) for k in ("channel_dep", "channel_ero", "overbank_dep",
                                                 "overbank_ero", "lobe_dep", "lobe_ero")]
                + [round(100*v[n+"_dep"]/tot, 1) for n in ("channel", "overbank", "lobe")]
                + [round(ch.sum()*C.SPX*C.SPY/1e6, 2)])
hdr = ["run", "channel_dep_L", "channel_ero_L", "overbank_dep_L", "overbank_ero_L", "lobe_dep_L", "lobe_ero_L",
       "channel_pct_of_dep", "overbank_pct_of_dep", "lobe_pct_of_dep", "channel_area_m2"]
with open(outpath(C.TAB_DIR, "zone_volumes.csv"), "w", newline="", encoding="utf-8-sig") as fp:
    w = csv.writer(fp); w.writerow(hdr); w.writerows(rows)
print(",".join(hdr)); [print(",".join(str(x) for x in r)) for r in rows]

# ---------- (2) zone budget table — net = deposition + erosion ----------
with open(outpath(C.TAB_DIR, "zone_budget.csv"), "w", newline="", encoding="utf-8-sig") as f:
    wr = csv.writer(f)
    wr.writerow(["Run", "Channel dep", "Channel ero", "Channel net", "Overbank dep", "Overbank ero", "Overbank net",
                 "Lobe dep", "Lobe ero", "Lobe net", "Lobe % of total dep"])
    for r in rows:
        v = dict(zip(hdr, r))
        wr.writerow([NAMES[v["run"]],
                     v["channel_dep_L"], v["channel_ero_L"], round(v["channel_dep_L"] + v["channel_ero_L"], 1),
                     v["overbank_dep_L"], v["overbank_ero_L"], round(v["overbank_dep_L"] + v["overbank_ero_L"], 1),
                     v["lobe_dep_L"], v["lobe_ero_L"], round(v["lobe_dep_L"] + v["lobe_ero_L"], 1),
                     v["lobe_pct_of_dep"]])

# ---------- (3) bar chart of the zone volumes ----------
g = lambda k: np.array([r[hdr.index(k)] for r in rows], dtype=float)
xlab = [f"{NAMES[r[0]]}\n({C.SILT[r[0]]}% silt : {C.SAND[r[0]]}% sand)" for r in rows]
series = [("Channel deposition",  g("channel_dep_L"),  "#0072BD"),
          ("Channel erosion",     g("channel_ero_L"),  "#D95319"),
          ("Lobe deposition",     g("lobe_dep_L"),     "#77AC30"),
          ("Overbank deposition", g("overbank_dep_L"), "#EDB120")]
fmt = lambda v: f"{abs(v):.1f}" if (v >= 0 or f"{abs(v):.1f}" == "0.0") else "−" + f"{abs(v):.1f}"
x = np.arange(len(rows)); wbar = 0.19
fig, ax = plt.subplots(figsize=(9, 4.8))
for i, (name, v, col) in enumerate(series):
    xs = x + (i - 1.5)*wbar
    ax.bar(xs, v, wbar, color=col, ec="k", lw=0.5, label=name)
    for xi, vi in zip(xs, v):
        ax.text(xi, vi + (2 if vi >= 0 else -2), fmt(vi), ha="center", va="bottom" if vi >= 0 else "top",
                fontsize=8, fontweight="bold")
ax.axhline(0, color="k", lw=0.8)
ax.set_xticks(x); ax.set_xticklabels(xlab, fontsize=9)
allv = np.concatenate([s[1] for s in series])
ax.set_ylabel("Sediment volume (L)"); ax.set_ylim(*(C.ZONE_YLIM or nice_ylim(min(allv.min(), 0), allv.max(), 0.2)))
ax.grid(axis="y", alpha=0.3, lw=0.5); ax.set_axisbelow(True)
ax.legend(loc="upper left", ncol=2, fontsize=8.5, frameon=True)
out = outpath(C.FIG_DIR, "zone_volume_budget.png")
fig.savefig(out, dpi=300, bbox_inches="tight"); plt.close(fig); print("Saved:", out)

# ---------- (4) zone check map (are the channel/overbank/lobe limits sensible?) ----------
fig, axs = plt.subplots(1, len(RUNS), figsize=(18, 6), sharey=True)
cmap = ListedColormap(["white", "#56B4E9", "#E69F00", "#009E73"])
for ax, b in zip(axs, RUNS):
    ch, ob = masks[b]
    z = np.zeros((nx, ny)); z[ob] = 1; z[ch] = 2; z[lobe] = 3
    ax.imshow(z[:, ::-1], cmap=cmap, vmin=-0.5, vmax=3.5, origin="upper",
              extent=[Width.min(), Width.max(), Dist.max(), Dist.min()], aspect="equal", interpolation="nearest")
    ax.set_xlim(-C.WIN_WIDTH - 0.2, C.WIN_WIDTH + 0.2); ax.set_ylim(C.WIN_DIST[1] + 0.1, C.SLOPE_DIST[0] - 0.2)
    ax.axhline(0, color="k", lw=0.8, ls="--")
    ax.set_title(f"{NAMES[b]} (zones from pre-run surface)", fontsize=9); ax.set_xlabel("Width (m)")
axs[0].set_ylabel("Distance (m)")
axs[-1].legend(handles=[Patch(fc="#E69F00", label="Channel"), Patch(fc="#56B4E9", label="Overbank"),
                        Patch(fc="#009E73", label="Lobe")], loc="lower right", fontsize=8)
fig.tight_layout(); out = outpath(C.CHK_DIR, "zone_check.png"); fig.savefig(out, dpi=150); plt.close(fig)
print("Saved:", out)

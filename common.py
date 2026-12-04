# -*- coding: utf-8 -*-
# =============================================================================
#  common.py — functions shared by all steps (no need to edit this file)
# =============================================================================
#  - load the DEMs, build the Distance/Width coordinates of every grid cell
#  - hillshade, line smoothing, main lobe, centroid/depocentre
# =============================================================================
import os
import numpy as np
from matplotlib.colors import LightSource
from scipy import ndimage
import config as C

RUNS  = list(C.RUNS)                          # ["R1", ..., "R5"]
ALL   = ["baseline"] + RUNS                   # all surfaces in time order
PAIRS = list(zip(ALL[:-1], ALL[1:]))          # (before run, after run) e.g. ("baseline","R1"), ("R1","R2")
PREV  = {b: a for a, b in PAIRS}              # surface before each run
NAMES = {"baseline": "Initial bed", **{r: f"Run {i}" for i, r in enumerate(RUNS, start=1)}}
NUM   = {r: i for i, r in enumerate(RUNS, start=1)}   # "R3" -> 3

# Extent for imshow: viewed from the inlet looking downstream (positive Width = left)
EXT = [(C.INLET - C.Y1)/1000, (C.INLET - C.Y0)/1000, (C.X1 - C.BOS)/1000, (C.X0 - C.BOS)/1000]
MAP_WLIM = C.MAP_WIDTH_LIM or (EXT[0], EXT[1])   # Width axis of the maps (config value, or the full scanned width)
CELL_M2 = (C.SPX/1000.)*(C.SPY/1000.)         # area of one cell (m²)
CELL_L  = C.SPX*C.SPY/1e6                     # mm × mm² -> litres  (Δz[mm] × CELL_L = litres)


def outpath(folder, name):
    """Return the path of an output file and create the folder if needed"""
    os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, name)


def load_dems(dtype=None):
    """Load the 6 DEMs from DEM_DIR -> dict {"baseline": array, "R1": array, ...}"""
    d = {}
    for k in ALL:
        f = os.path.join(C.DEM_DIR, k + ".npy")
        if not os.path.exists(f):
            raise SystemExit(f"Not found: {f}\n -> run step01_build_dem.py first")
        d[k] = np.load(f) if dtype is None else np.load(f).astype(dtype)
    return d


def axes1d(shape):
    """1-D coordinates: Distance of each row and Width of each column (m)"""
    nx, ny = shape
    dist  = (C.X0 + np.arange(nx)*C.SPX - C.BOS)/1000.
    width = (C.INLET - (C.Y0 + np.arange(ny)*C.SPY))/1000.
    return dist, width


def grid2d(shape):
    """2-D coordinates (same size as the DEM): Dist[i,j], Width[i,j] (m)"""
    nx, ny = shape
    XX, YY = np.meshgrid(C.X0 + np.arange(nx)*C.SPX, C.Y0 + np.arange(ny)*C.SPY, indexing="ij")
    return (XX - C.BOS)/1000., (C.INLET - YY)/1000.


def window_mask(Dist, Width):
    """Depositional window: Distance 0–4 m and |Width| < 2.0 m (values from config)"""
    return (Dist > C.WIN_DIST[0]) & (Dist < C.WIN_DIST[1]) & (np.abs(Width) < C.WIN_WIDTH)


def hillshade(z):
    """Hillshade (light from 315°, 45° altitude) used as the map background"""
    ls = LightSource(315, 45); bf = np.where(np.isfinite(z), z, np.nanmin(z))
    return np.where(np.isfinite(z), ls.hillshade(bf, vert_exag=2, dx=2, dy=2), np.nan)


def smooth(y, n=None):
    """n-point moving average (cells without data are skipped)"""
    n = n or C.SMOOTH
    k = np.ones(n)/n; m = np.isfinite(y)
    num = np.convolve(np.where(m, y, 0), k, mode="same"); den = np.convolve(m.astype(float), k, mode="same")
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den > 0, num/den, np.nan)


def main_lobe(c, win):
    """Main lobe = largest contiguous body (8-connected) of cells with Δz > 20 mm inside the window -> True/False mask"""
    s = win & np.isfinite(c) & (c > C.LOBE_THR)
    lab, n = ndimage.label(s, structure=np.ones((3, 3)))
    return lab == (np.argmax(np.bincount(lab.ravel())[1:]) + 1)


def depocentre_centroid(c, win, Dist, Width):
    """Depocentre = thickest cell | centroid = Σ(Δz·position)/Σ(Δz) of cells with Δz > 3 mm inside the window
    Returns (Distance, Width, thickness) of the depocentre, (Distance, Width) of the centroid, deposit array"""
    cm = np.where(np.isfinite(c) & win, c, np.nan)
    dep = np.where(cm > C.THR, cm, np.nan)
    idx = np.unravel_index(np.nanargmax(dep), dep.shape)
    w = np.nan_to_num(dep); W = w.sum()
    return (Dist[idx], Width[idx], dep[idx]), ((w*Dist).sum()/W, (w*Width).sum()/W), dep


def preserved_tops(p):
    """Stratigraphic view of a section: preserved top of each surface = minimum of that surface and all later ones"""
    z = np.vstack([p[k] for k in ALL])
    tops = np.minimum.accumulate(z[::-1], axis=0)[::-1]
    return {k: tops[i] for i, k in enumerate(ALL)}


def minus(s):
    """Replace the hyphen - with a true minus sign (−) in figure text"""
    return s.replace("-", "−")


def nice_ylim(lo, hi, pad=0.08):
    """Automatic axis range (used when the config value is None)"""
    span = hi - lo if hi > lo else 1.0
    return (lo - pad*span, hi + pad*span)

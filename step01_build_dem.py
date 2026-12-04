# -*- coding: utf-8 -*-
# =============================================================================
#  STEP 1 — build the DEMs (elevation maps) from the laser-scan files (.dat)
# =============================================================================
#  What it does: read every .dat file of a scan folder -> place the points at their tank position (ScanLines.xls)
#           -> average the elevation of the points in each 2 × 2 mm cell (outlier cut or not: OUTLIER_FILTER in config)
#           -> correct the scanner angle (angle correction)
#           -> save as .npy (baseline.npy, R1.npy ... R5.npy) in output_<name>/dem_npy/
#  Every later step reads the DEMs from here
#  Run:     python step01_build_dem.py            (all 6 surfaces, takes several minutes)
#           python step01_build_dem.py R3         (only the surface(s) named)
# =============================================================================
import numpy as np, glob, os, sys, time
import config as C

Xax = np.arange(C.X0 + C.SPX/2, C.X1, C.SPX); Yax = np.arange(C.Y0 + C.SPY/2, C.Y1, C.SPY)
nx, ny = len(Xax), len(Yax)
line_centers = C.LOFFY + (C.YSTART_BASE + 500*np.arange(C.N_LINES))


def angle_correction(Yg):
    """Correct the tilt of each scan swath: offset by the distance from the nearest swath centre"""
    nearest = line_centers[np.argmin(np.abs(Yg[:, None] - line_centers[None, :]), axis=1)]
    return (Yg - nearest) * (C.CORDZ / C.SCANWIDTH)


def points(f, i):
    """Read the i-th .dat file -> grid-cell index and elevation z of each point"""
    line = i // C.SCANS_PER_LINE; scantel = i % C.SCANS_PER_LINE
    startx = C.LOFFX + C.XSTART_POS + scantel*C.STORE*C.INCREMENT
    starty = C.LOFFY + (C.YSTART_BASE + 500*line)
    a = np.frombuffer(open(f, "rb").read(), dtype="<f4")          # data are float32 in the order x, y, z
    a = a[:(len(a)//3)*3].reshape(-1, 3)
    xl, yl, z = a[:, 0], a[:, 1], a[:, 2]
    X = startx + xl*C.INCREMENT; Y = starty + yl
    m = (np.isfinite(z) & (z > C.ZMIN) & (z < C.ZMAX)
         & (X >= C.X0) & (X < C.X1) & (Y >= C.Y0) & (Y < C.Y1))
    if not m.any(): return None, None
    ix = np.clip(((X[m] - C.X0)/C.SPX).astype(int), 0, nx-1)
    iy = np.clip(((Y[m] - C.Y0)/C.SPY).astype(int), 0, ny-1)
    return ix*ny + iy, z[m]


def grid_folder(folder):
    """Combine all .dat files of a folder -> DEM (mean of the points in each cell; no points = NaN)"""
    files = sorted(glob.glob(os.path.join(folder, "*.dat")))
    if not files: raise SystemExit(f"No .dat files found in {folder}\n -> check LASER_DIR and SCANS in config.py")
    ssum = np.zeros(nx*ny); scnt = np.zeros(nx*ny); ssq = np.zeros(nx*ny)
    for i, f in enumerate(files):                                  # pass 1: mean of all points
        flat, z = points(f, i)
        if flat is None: continue
        ssum += np.bincount(flat, weights=z, minlength=nx*ny)
        scnt += np.bincount(flat, minlength=nx*ny)
        ssq  += np.bincount(flat, weights=z*z, minlength=nx*ny)
    mean = np.where(scnt > 0, ssum/np.maximum(scnt, 1), np.nan)
    if not C.OUTLIER_FILTER:
        Z = mean.reshape(nx, ny)
    else:                                                          # pass 2: drop points beyond 1.28 SD and average again
        std = np.sqrt(np.maximum(ssq/np.maximum(scnt, 1) - mean**2, 0.0))
        s2 = np.zeros(nx*ny); c2 = np.zeros(nx*ny)
        for i, f in enumerate(files):
            flat, z = points(f, i)
            if flat is None: continue
            mc = mean[flat]; sc = std[flat]
            keep = (sc == 0) | (np.abs(z - mc) <= C.PCT_NSIGMA*sc)
            s2 += np.bincount(flat[keep], weights=z[keep], minlength=nx*ny)
            c2 += np.bincount(flat[keep], minlength=nx*ny)
        Z = np.where(c2 > 0, s2/np.maximum(c2, 1), np.nan).reshape(nx, ny)
    return Z + angle_correction(Yax)[None, :], len(files)


if __name__ == "__main__":
    os.makedirs(C.DEM_DIR, exist_ok=True)
    todo = [a for a in sys.argv[1:] if a in C.SCANS] or list(C.SCANS)
    print("Reading scans from:", os.path.abspath(C.LASER_DIR), "| OUTLIER_FILTER =", C.OUTLIER_FILTER)
    for name in todo:
        t0 = time.time()
        Z, nfile = grid_folder(os.path.join(C.LASER_DIR, C.SCANS[name]))
        np.save(os.path.join(C.DEM_DIR, name + ".npy"), Z.astype(np.float32))
        print("  %-8s %d files | data in %.0f%% of grid | z min/median/max = %.0f/%.0f/%.0f mm (%.0f s)" % (
            name, nfile, 100*np.isfinite(Z).mean(), np.nanmin(Z), np.nanmedian(Z), np.nanmax(Z), time.time()-t0))
    print("Done — DEMs saved in:", C.DEM_DIR)

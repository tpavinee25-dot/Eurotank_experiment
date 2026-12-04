# -*- coding: utf-8 -*-
# =============================================================================
#  config.py — the ONE settings file to edit when using this code on another data set
# =============================================================================
#  Every step (step01 ... step08) reads its settings from here — the step files never need editing.
#
#  Edit in this order:
#    Part 1  experiment name + location of the scan data       <- edit for every new data set
#    Part 2  information on each run (Q, composition, colours)  <- edit for every new data set
#    Part 3  analysis thresholds (threshold, window)            <- normally unchanged
#    Part 4  cross-section positions / run pairs to compare     <- choose to suit the new data
#    Part 5  figure axis ranges                                 <- None = let the program decide
#    Part 6  tank / scanner constants (ScanLines.xls)           <- DO NOT edit for the same Eurotank set-up
#
#  Units:   Distance / Width = metres (m) | thickness / elevation = millimetres (mm) | volume = litres (L)
#  Distance = streamwise coordinate (0 = break of slope (BoS), positive = into the basin, negative = on the slope)
#  Width    = cross-stream coordinate (0 = inlet axis, positive = left, negative = right, looking downstream)
# =============================================================================
import os
HERE = os.path.dirname(os.path.abspath(__file__))

# =============================================================================
#  Part 1 — experiment name + data location
# =============================================================================
EXPERIMENT = "P2_S3"          # short name of the experiment (used to name the output folder)

# Folder that contains the scan sub-folders (each sub-folder holds 374 .dat files)   <- change this to your own folder
LASER_DIR = r"C:\path\to\laser scans"
if not os.path.isdir(LASER_DIR):     # fallback: look for ..\..\..\data\Eurotank\laser scans relative to this code folder
    LASER_DIR = os.path.join(HERE, "..", "..", "..", "data", "Eurotank", "laser scans")

# Scan folder of each surface  (left = name used by the code, DO NOT change | right = actual folder name, edit this)
#   baseline = surface before the first run (initial bed),  R1..R5 = surface after each run
SCANS = {
    "baseline": "P2_S3_R1_BEFORE_SCAN",
    "R1":       "P2_S3_R1_AFTER_SCAN",
    "R2":       "P2_S3_R2_AFTER_SCAN",
    "R3":       "P2_S3_R3_AFTER_SCAN",
    "R4":       "P2_S3_R4_AFTER_SCAN",
    "R5":       "P2_S3_R5_AFTER_SCAN",
}

# Output folders (created automatically) — new data set = new EXPERIMENT name = new folder, nothing old is overwritten
OUT_DIR = os.path.join(HERE, "output_" + EXPERIMENT)
DEM_DIR = os.path.join(OUT_DIR, "dem_npy")      # DEMs made by step01 (all other steps read them from here)
FIG_DIR = os.path.join(OUT_DIR, "figures")      # figures
TAB_DIR = os.path.join(OUT_DIR, "tables")       # .csv tables (numbers)
CHK_DIR = os.path.join(OUT_DIR, "checks")       # figures for checking the analysis only

# =============================================================================
#  Part 2 — information on each run
# =============================================================================
RUNS = ["R1", "R2", "R3", "R4", "R5"]           # must be 5 runs (the figures are laid out for 5 runs)

Q = {"R1": 25, "R2": 30, "R3": 40, "R4": 30, "R5": 20}          # discharge (m³/h) -> panel titles of the DoD maps
SAND = {"R1": 25, "R2": 49, "R3": 72, "R4": 49, "R5": 25}       # % sand  -> labels under the bars of the zone-volume chart
SILT = {"R1": 72, "R2": 48, "R3": 25, "R4": 48, "R5": 72}       # % silt

# Colour of each surface (colour-blind safe) — baseline is drawn as a black dashed line
COLORS = {"baseline": "#000000", "R1": "#7F7F7F", "R2": "#8C510A",
          "R3": "#E69F00", "R4": "#CC79A7", "R5": "#762A83"}

# Phase labels in the lobe-geometry graphs (run position, text) and the dotted vertical line at the peak run
PHASE_LABELS = [(2.0, "Waxing"), (3.0, "Peak"), (4.0, "Waning")]
PEAK_RUN_NUMBER = 3

# =============================================================================
#  Part 3 — analysis thresholds — normally unchanged
# =============================================================================
# How the scan points inside each 2 × 2 mm cell are combined (step01):
#   False = plain mean of all points in the cell (default; used for P2_S3)
#   True  = first drop points further than 1.28 SD from the cell mean, then average (≈ cutting percentiles 10/90)
OUTLIER_FILTER = False
PCT_NSIGMA = 1.28

THR = 3.0                    # mm  noise threshold: only |Δz| > 3 mm is counted (volumes, centroid, depocentre)
LOBE_THR = 20.0              # mm  lobe outline = deposit thicker than 20 mm (largest contiguous body)
WIN_DIST = (0.0, 4.0)        # m   depositional window along Distance
WIN_WIDTH = 2.0              # m   depositional window across: Width −2.0 to +2.0 m
SLOPE_DIST = (-2.4, 0.0)     # m   slope zone (channel + overbank) along Distance
SLOPE_WIDTH = 1.2            # m   slope zone across: Width −1.2 to +1.2 m
CREST_SMOOTH = 25            # points (×2 mm) of smoothing before finding the channel bank crests
CREST_SEARCH = 0.9           # m   search for bank crests within |Width| < 0.9 m
CHANNEL_CORE = 0.4           # m   search for the channel floor within |Width| < 0.4 m
SMOOTH = 9                   # points (×2 mm = 18 mm) smoothing of the cross-sections (display only)
VE = 5                       # vertical exaggeration of the cross-sections
VLIM = 50                    # mm  colour range of the DoD maps (−50 to +50 mm)

# =============================================================================
#  Part 4 — cross-section positions and run pairs to compare (choose to suit the data)
# =============================================================================
LAT_DIST = [-1.0, 0.0, 1.0, 2.0, 3.0]            # lateral cross-sections at these Distances (m)
LON_SELECTED = [-0.9, -0.3, 0.0, 0.3, 0.9]       # longitudinal cross-sections at these Widths (m) — at most 5 values
LON_ALL = [-1.2, -0.9, -0.6, -0.3, 0.0, 0.3, 0.6, 0.9, 1.2]   # extra lines, drawn dotted on the section-location map

# Numbers from the cross-sections (cross_* tables): channel width at Distance = -1 m measured at the 200 mm level
CH_DIST, CH_LEVEL, CH_HALFW, FLOOR_HALFW = -1.0, 200.0, 0.6, 0.4
BOS_FLOOR_W = (-0.2, 0.3)                        # Width range averaged for the floor elevation at the BoS
METRIC_LAT_DIST = [1.0, 2.0, 3.0]                # Distances at which the maximum lateral increase is found
INC_THR = 20.0                                   # mm  range where the longitudinal increase exceeds 20 mm
METRIC_SLOPE_DIST = (-2.5, -0.1)                 # slope range used for the mean elevation change

# Run-pair comparison figures:  (run A, run B, (section b, section c), file name)
#   a number = lateral section at that Distance | ("lon", w) = longitudinal section at Width = w
COMPARE = [
    ("R2", "R4", (2.0, 3.0),            "compare_R2_R4.png"),
    ("R1", "R5", (("lon", 0.0), 3.0),   "compare_R1_R5.png"),
]

# =============================================================================
#  Part 5 — figure axis ranges   (None = calculated from the data)
#  The values below are those used for P2_S3 -> for a new data set, set them to None first
# =============================================================================
MAP_WIDTH_LIM = (-2.0, 2.0)          # Width axis of the maps (None = full scanned width)
ZONE_YLIM = (-40, 280)               # zone-volume chart, y-axis (L)
LOBE_YLIM_LW = (0, 4.2)              # lobe-geometry graph: length / width (m)
LOBE_YLIM_AREA = (0, 4.8)            # lobe-geometry graph: area (m²)
LOBE_YLIM_RATIO = (0, 2.8)           # lobe-geometry graph: L/W
LAT_XLIM = (-1.4, 1.4)               # lateral cross-sections, Width axis (None = same as MAP_WIDTH_LIM)
LON_XLIM = (-2.5, 4.0)               # longitudinal cross-sections, Distance axis (None = full scanned length)
COMPARE_MAP_W = 1.5                  # run-pair comparison, map (a): Width −1.5 to +1.5 m (None = depositional window)
COMPARE_YLIM_LAT = (-10, 60)         # run-pair comparison, lateral graphs, y-axis (mm)
COMPARE_YLIM_LON = (-30, 60)         # run-pair comparison, longitudinal graphs, y-axis (mm)
COMPARE_XLIM_LON = (-1.0, 4.0)       # run-pair comparison, longitudinal graphs, Distance axis (m) (None = full scanned length)

ALSO_MAKE_LOBE_FIG_SEPARATE = True   # True = also save the lobe figure as two separate files (maps / graphs)

# =============================================================================
#  Part 6 — tank and scanner constants (from ScanLines.xls)
#  DO NOT edit for the Eurotank with the same scanner set-up
# =============================================================================
SPX = SPY = 2.0                                   # grid cell size (mm)
X0, X1, Y0, Y1 = 1355., 8155., 695., 6195.        # limits of the grid (mm, tank coordinates)
LOFFX, LOFFY = 1155, 545
INCREMENT, STORE, SCANS_PER_LINE = 2, 100, 34
XSTART_POS, YSTART_BASE, N_LINES = 200, 400, 11
ZMIN, ZMAX = -250., 600.                          # discard scan points outside this range (mm)
CORDZ, SCANWIDTH = -1.5884, 500.0                 # angle correction (JTE, 2011)
BOS, INLET = 4200., 3350.                         # position of the BoS (x) and the inlet axis (y) in tank coordinates (mm)
#   ** if a new series moved the slope or the inlet, BOS and INLET must be changed (check the DEM or the lab records)

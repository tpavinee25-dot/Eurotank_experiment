# Eurotank laser-scan processing: user manual

Python code for turning Eurotank laser scans into DEMs, maps of elevation change (DoD), sediment volumes, lobe geometry and cross-sections. Written for experiment P2\_S3 (initial bed \+ 5 runs), which is used as the example throughout.

## Overview

**Input:** laser scans of the tank floor, one scan before the first run and one after each run.

**The code:**

- builds a 2 × 2 mm elevation model (DEM) of each scan,
- maps elevation change between scans (DoD) and calculates deposited and eroded volumes,
- splits the volumes into channel, overbank and lobe zones,
- finds the depocentre and centroid of each run's deposit,
- outlines the main lobe and measures its length, width and area,
- draws cross-sections and run-to-run comparisons.

**Output:** figures (.png) and tables (.csv). Details of each calculation are in section 9.

## 1\. Files

| File | Use |
| :---- | :---- |
| `config.py` | All settings. This is the only file you edit. |
| `common.py` | Shared functions. Do not edit. |
| `figure_style.py` | Figure font. Do not edit. |
| `step01_build_dem.py` ... `step08_lobe_stacking.py` | Processing steps, run in order. |

## 2\. Software

1. Install Anaconda. It includes numpy, scipy, matplotlib and Pillow.  
2. Install VS Code and its Python extension (or use the Anaconda Prompt instead).  
3. In VS Code, open the code folder with File \> Open Folder. When asked whether you trust the folder, choose Yes. Otherwise VS Code opens in Restricted Mode and some features are disabled.  
4. Select the Anaconda Python: click the Python version in the bottom-right corner, or press Ctrl+Shift+P and type `>Python: Select Interpreter`. Choose the one in the Anaconda folder (`...\anaconda3\python.exe`). Another Python installed on the computer may not have numpy.

## 3\. Raw data requirements

Check these before running step 1\. The code does not check them for you.

1. **Scanner set-up as for P2\_S3** (`ScanLines.xls`): 11 swaths 500 mm apart, 34 files per swath, 100 laser lines per file, 2 mm between lines. If the set-up is different, change Part 6 of `config.py` to match. The 500 mm spacing between swaths is not in `config.py`: it is written into two lines of `step01_build_dem.py` (`line_centers = ...` and `starty = ...`). If the swaths were spaced differently, change the 500 in both lines as well.  
2. **374 `.dat` files in every scan folder.** The position of each file in the tank is taken from its order in the folder (files 1–34 \= swath 1, files 35–68 \= swath 2, and so on), not from its name. If a file is missing in the middle of a scan, all following files are placed wrongly and the DEM is wrong, with no error message. A scan that stopped early is fine as long as every scanned swath has all 34 files; the unscanned part is left empty.  
3. **Do not rename the `.dat` files.**  
4. **One scan before the first run and one after each run, for 5 runs.** With fewer runs, all steps work but the DoD maps and the lobe maps have an empty panel. With more than 5 runs the code must be changed: the DoD figure silently leaves out the cumulative map, and the lobe maps in step 5 are drawn wrongly or the step stops with an error.

Keep the scan data outside the code folder (about 1 GB per scan).

## 4\. Set-up for a new data set

1. Copy the whole code folder and work in the copy, so earlier settings and results stay as they are.

2. Put all scan folders of the experiment in one folder, for example:

```
...\laser scans\
    P2_S3_R1_BEFORE_SCAN\
    P2_S3_R1_AFTER_SCAN\
    ...
    P2_S3_R5_AFTER_SCAN\
```

3. Open `config.py` and edit:

   **Part 1**

   - `EXPERIMENT`: short name of the data set. It also names the output folder, so a new name never overwrites old results.  
   - `LASER_DIR`: the folder from step 2\. Replace `C:\path\to\laser scans` with your own path and keep the `r` in front of the quotes.  
   - `SCANS`: change the folder names on the right only. The names on the left are used by the code.

   **Part 2**

   - `Q`, `SAND`, `SILT` for each run. Used only for figure labels.  
   - `PHASE_LABELS`, `PEAK_RUN_NUMBER`: labels on the lobe-geometry graphs.  
   - Every run in `RUNS` needs an entry in `SCANS`, `Q`, `SAND`, `SILT` and `COLORS`.  
   - `PHASE_LABELS` and `PEAK_RUN_NUMBER` give run numbers (1, 2, 3 ...); use only numbers of runs that exist.

   **Part 3**: thresholds (3 mm noise, 20 mm lobe) and the depositional window (Distance 0–4 m, Width ±2.0 m). Keep unchanged to compare with P2\_S3.

   **Part 4**: cross-section positions and the run pairs to compare (`COMPARE`). Choose them after looking at the DoD maps. `COMPARE` may only name runs that exist.

   **Part 5**: axis limits of the figures. The values are those used for P2\_S3. Set them to `None` for a new data set; the code then takes the limits from the data or from the scanned area.

   **Part 6**: tank and scanner constants. Do not change for the same set-up, except `BOS` (break of slope, x \= 4200 mm) and `INLET` (inlet axis, y \= 3350 mm) if the slope or inlet was moved.

4. Save (Ctrl+S).

## 5\. Running

1. Open a terminal: Terminal \> New Terminal. The prompt must end with the code folder's name.  
2. Test step 1 on one scan first:

```
python step01_build_dem.py baseline
```

   Check that it read 374 files. If it stops with an error, the path or a folder name in `config.py` is wrong.

3. Run all steps in this order. Wait for each to finish before starting the next.

```
python step01_build_dem.py
python step02_dod_volumes.py
python step03_zone_volumes.py
python step04_centroid_depocentre.py
python step05_lobe_geometry.py
python step06_cross_sections.py
python step07_compare_runs.py
python step08_lobe_stacking.py
```

   Alternatively, open a step file and press ▶ in the top-right corner.

Rules:

- Step 1 must be run first. Step 4 must be run before step 7\.  
- Step 1 takes several minutes per scan. Repeat it only if the scan data change.  
- Steps 2–8 take seconds to a few minutes and can be re-run individually, for example after changing a section position or an axis limit.  
- To build only some DEMs: `python step01_build_dem.py R3 R4`.  
- Step 5 uses a lot of memory. If it stops with a memory error, close other programs and run it again.

## 6\. Output

All results are written to `output_<EXPERIMENT>` inside the code folder (for P2\_S3: `output_P2_S3`). The folder is created automatically.

```
output_P2_S3\
    dem_npy\    DEMs (.npy), read by all later steps
    figures\    figures (.png)
    tables\     numbers (.csv, open in Excel)
    checks\     figures for checking only
```

&nbsp;

| Step | Content | Figures | Tables |
| :---- | :---- | :---- | :---- |
| 1 | DEM of each scan |  | `dem_npy\baseline.npy`, `R1.npy` ... `R5.npy` |
| 2 | Elevation change (DoD) of each run and of the whole series; deposited and eroded volume in the depositional window | `dod_maps.png` | `volume_window.csv` |
| 3 | Deposited and eroded volume in the channel, overbank and lobe zones | `zone_volume_budget.png`, `checks\zone_check.png` | `zone_budget.csv`, `zone_volumes.csv` |
| 4 | Position of the thickest point (depocentre) and of the thickness-weighted centre (centroid) of each run's deposit | `centroid_depocentre_migration.png` | `centroid_depocentre.csv`, `cumulative_axis.csv` |
| 5 | Lobe outline, length, width, area and length-to-width ratio | `lobe_maps_and_geometry.png` (+ `_rot90`), `lobe_outline_maps.png`, `lobe_geometry_graphs.png` | `lobe_geometry.csv` |
| 6 | Lateral and longitudinal cross-sections of all surfaces, and numbers measured on them | `section_locations.png`, `cross_sections_lateral.png`, `cross_sections_longitudinal.png` (+ `_rot90`) | `cross_channel_bos.csv`, `cross_lateral_increment.csv`, `cross_lateral_cumulative.csv`, `cross_longitudinal_increment.csv` |
| 7 | Comparison of two runs: lobe outlines on one map and elevation change along two sections | `compare_R2_R4.png`, `compare_R1_R5.png` (names set in `COMPARE`) |  |
| 8 | Main lobes of all runs stacked on one map | `lobe_stacking_map.png` | `lobe_stacking.csv` |

`_rot90` files are the same figure rotated 90° to fit a portrait page.

Coordinates: Distance (m) from the break of slope, positive into the basin, negative on the slope. Width (m) from the inlet axis, positive to the left looking downstream. Elevation in mm, volume in litres.

## 7\. Checks

1. Step 1 output: 374 files read for every scan, and a similar grid coverage (%) for all scans. A much lower coverage points to a problem with that scan.  
2. `dod_maps.png`: look for changes that cannot come from the flow, such as disturbance near the tank walls. Changes outside the depositional window do not affect the numbers.  
3. `checks\zone_check.png`: the channel and overbank zones should follow the channel banks.  
4. `lobe_geometry.csv`, `touches_...` columns: if a lobe touches the window edge or the end of the scanned area, its length or width is a minimum value (open symbol in the lobe-geometry graphs).  
5. `cumulative_axis.csv`: a row with empty Width and thickness means there is no deposit thicker than 3 mm in that Distance interval.

## 8\. Common errors

| Message | Fix |
| :---- | :---- |
| `No module named numpy` (or scipy, matplotlib) | Wrong Python selected. See section 2, point 4\. |
| `No module named config` | Terminal is not in the code folder. Open the folder in VS Code and open a new terminal. |
| `No .dat files found in ...` | `LASER_DIR` or a folder name in `SCANS` is wrong. |
| `Not found: ...\dem_npy\R1.npy` | Run step 1 first. |
| `Not found: ...centroid_depocentre.csv` | Run step 4 before step 7\. |
| `attempt to get argmax of an empty sequence` (steps 5, 7, 8\) | A run has no deposit thicker than `LOBE_THR` (20 mm) inside the depositional window, so there is no lobe to outline. Lower `LOBE_THR` or leave that run out. |
| Figure cut off | Set the axis limits in Part 5 to `None`. |

## 9\. What the code does

Elevation change (Δz) is always the post-run DEM minus the pre-run DEM, in mm: positive values are deposition, negative values erosion.

### Building the DEMs (step 1)

1. Each `.dat` file holds 100 laser lines. Its position in the tank is worked out from its place in the folder (swath number and position along the swath) and the scanner settings in Part 6 of `config.py`.
2. Points with elevations below −250 mm or above 600 mm are removed as scanner errors.
3. The remaining points are averaged in 2 × 2 mm grid cells covering x = 1355–8155 mm and y = 695–6195 mm in tank coordinates. Each point is counted in one cell only. Where two swaths overlap, the points of both are averaged. Cells without points are left empty.
4. `OUTLIER_FILTER` can remove points more than 1.28 standard deviations from the cell mean before averaging. It is off for P2\_S3, so each cell is the plain mean of its points.
5. A linear correction for the tilt of the laser line (−1.5884 mm per 500 mm) is added to each cell, based on its distance from the nearest swath centre.

### Analysis (steps 2–8)

1. **Coordinates.** Distance = (x − `BOS`) and Width = (`INLET` − y), converted to metres.
2. **Noise threshold.** Elevation changes smaller than 3 mm in magnitude (`THR`) are treated as no change.
3. **Volumes (step 2).** Deposited and eroded volumes are the sums of positive and negative Δz times the cell area (4 mm²), inside the depositional window (Distance 0–4 m, Width −2.0 to +2.0 m).
4. **Zones (step 3).** The slope zone is Distance −2.4 to 0 m, Width −1.2 to +1.2 m. For each Distance row of the pre-run surface, the lateral profile is smoothed over 50 mm, the channel floor is the lowest point within Width ±0.4 m, and the bank crests are the highest points on either side of the floor within Width ±0.9 m. The channel is the area between the crests, the overbank is the rest of the slope zone, and the lobe zone is the depositional window.
5. **Depocentre and centroid (step 4).** Using cells with Δz > 3 mm inside the window: the depocentre is the cell with the largest Δz, the centroid is the thickness-weighted mean position, the spread is the thickness-weighted root-mean-square distance from the centroid, and the mean thickness is the average Δz. For the cumulative deposit, the Width of the thickest cell is also found in 0.5 m Distance intervals centred at 0.5, 1.0, … 3.5 m.
6. **Main lobe (steps 5, 7, 8).** The largest connected patch (8-connected) of cells with Δz > 20 mm (`LOBE_THR`) inside the window. Length and width are its extent in Distance and Width, and area is its number of cells times 4 mm². A lobe within 1 cm of the side of the window or the downstream end of the scanned area is flagged, because its length or width is then a minimum value.
7. **Cross-sections (step 6).** Each profile is taken along the grid row or column nearest to the Distance or Width set in Part 4, and smoothed with a 9-point (18 mm) moving average for display. In the section figures, each run's deposit is shaded only where it is still preserved under the later surfaces. Channel width at Distance −1 m is the width over which the smoothed profile lies below 200 mm, within Width ±0.6 m.
8. **Run comparison and stacking (steps 7, 8).** Step 7 overlays the main-lobe outlines, centroids and depocentres of two runs and plots their run-specific Δz along two sections. Step 8 draws the main lobes of all runs on one map in run order, later runs on top.

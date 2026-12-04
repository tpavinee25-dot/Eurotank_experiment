# -*- coding: utf-8 -*-
# =============================================================================
#  Figure style (used by every figure): Arial font
#  Use: import figure_style   (after import matplotlib.pyplot as plt)
#  * Font sizes (pt) and figure sizes are unchanged — only the font family is set here
#  * If Arial font files (arial.ttf, arialbd.ttf, ariali.ttf, arialbi.ttf) are in a fonts/ folder
#    next to this file, they are loaded first (copy them from C:\Windows\Fonts)
#  * If Arial is not available, Liberation Sans is used (same character widths/sizes as Arial)
#    Missing symbols (e.g. ★) come from DejaVu Sans
# =============================================================================
import logging, os, glob
import matplotlib as mpl
from matplotlib import font_manager as fm
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
_fd = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
for _f in glob.glob(os.path.join(_fd, "*.ttf")) + glob.glob(os.path.join(_fd, "*.TTF")):
    try: fm.fontManager.addfont(_f)
    except Exception: pass
mpl.rcParams["font.family"] = ["Arial", "Liberation Sans", "DejaVu Sans"]
mpl.rcParams["mathtext.fontset"] = "custom"      # sub/superscripts such as m² m³ in the same font as the text
mpl.rcParams["mathtext.rm"] = "Arial:regular" if any(f.name == "Arial" for f in fm.fontManager.ttflist) else "Liberation Sans:regular"
mpl.rcParams["mathtext.it"] = mpl.rcParams["mathtext.rm"].split(":")[0] + ":italic"
mpl.rcParams["mathtext.bf"] = mpl.rcParams["mathtext.rm"].split(":")[0] + ":bold"
USED_FONT = mpl.rcParams["mathtext.rm"].split(":")[0]

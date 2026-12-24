"""Shared constants. Local frame: x=east, y=up, z=-north (metres), origin = ORIGIN in EPSG:2039 (Israeli TM Grid)."""
import os
from pathlib import Path
from pyproj import Transformer
ROOT = Path(__file__).resolve().parent.parent
OPEN = os.environ.get("TLV_OPEN") == "1"   # a build from open data only, kept apart: the one that may be published
RAW, WORK = ROOT / "data/raw", ROOT / ("data/work_open" if OPEN else "data/work")
OUT = ROOT / ("data/site_open/tiles" if OPEN else "public/tiles"); LOAD = ROOT / ("data/site_open/load" if OPEN else "public/load")
CRS = "EPSG:2039"                         # Israel 1993 / Israeli TM Grid, metres
ORIGIN_LL = (34.774150, 32.078060)        # Dizengoff Square
to_m = Transformer.from_crs("EPSG:4326", CRS, always_xy=True)
to_ll = Transformer.from_crs(CRS, "EPSG:4326", always_xy=True)
OX, OY = to_m.transform(*ORIGIN_LL)
# (west, south, east, north)
DETAIL = (34.735, 32.025, 34.855, 32.150)    # Tel Aviv-Yafo, Ramat Gan, Givatayim
CONTEXT = (34.700, 31.980, 34.900, 32.200)   # Bat Yam, Holon, Bnei Brak, Herzliya, Petah Tikva edge

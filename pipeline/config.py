"""Shared constants. Local frame: x=east, y=up, z=-north (metres), origin = ORIGIN in EPSG:2039 (Israeli TM Grid)."""
import os
from pathlib import Path
from pyproj import Transformer
ROOT = Path(__file__).resolve().parent.parent
OPEN = os.environ.get("TLV_OPEN") == "1"   # a build from open data only, kept apart: the one that may be published
CITY_KEY = os.environ.get("TLV_CITY", "tlv"); JLM = CITY_KEY == "jlm"   # the world has two regions built by the same steps, each in a frame of its own: Tel Aviv, and Jerusalem 55 km away and 800 m up
RAW0 = ROOT / "data/raw"; RAW, WORK = RAW0 / "jlm" if JLM else RAW0, ROOT / (("data/work_open" if OPEN else "data/work") + ("_jlm" if JLM else ""))
OUT = ROOT / ("data/site_open/tiles" if OPEN else "public/tiles") / ("jlm" if JLM else ""); LOAD = ROOT / ("data/site_open/load" if OPEN else "public/load")
CRS = "EPSG:2039"                         # Israel 1993 / Israeli TM Grid, metres
ORIGIN_LL = (34.774150, 32.078060)        # Dizengoff Square
to_m = Transformer.from_crs("EPSG:4326", CRS, always_xy=True)
to_ll = Transformer.from_crs(CRS, "EPSG:4326", always_xy=True)
OX, OY = to_m.transform(*ORIGIN_LL)
SHIFT = (85 * 512, -65 * 512, 400.)        # Jerusalem's frame from Tel Aviv's: metres east, north, up (whole tiles)
if JLM: OX, OY = OX + SHIFT[0], OY + SHIFT[1]   # beside the Dome of the Rock
# (west, south, east, north)
DETAIL = (34.735, 32.025, 34.855, 32.150)    # Tel Aviv-Yafo, Ramat Gan, Givatayim
CONTEXT = (34.700, 31.980, 34.900, 32.200)   # Bat Yam, Holon, Bnei Brak, Herzliya, Petah Tikva edge
if JLM: DETAIL = CONTEXT = (35.140, 31.722, 35.262, 31.842)   # Ein Kerem to the Mount of Olives, Gilo to Pisgat Ze'ev

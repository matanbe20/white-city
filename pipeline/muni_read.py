"""Municipal layers in the local frame. MUNI is off when the files are absent or TLV_OPEN=1 (a build from open data only, the one that may be published)."""
import json, os, numpy as np, shapely
from config import *
MUNI = os.environ.get("TLV_OPEN") != "1" and (RAW / "muni/buildings.json").exists()
def features(name): return json.load(open(RAW / f"muni/{name}.json", encoding="utf8"))["features"]
def poly(g):
    """Esri rings: clockwise ones are outlines, the others holes"""
    R = [np.array(r)[:, :2] - (OX, OY) for r in (g or {}).get("rings", []) if len(r) > 3]; out, ho = [], []
    for r in R: (ho if shapely.is_ccw(shapely.linearrings(r)) else out).append(shapely.make_valid(shapely.Polygon(r)))
    if not out: out, ho = ho, []
    p = shapely.union_all(out); return shapely.difference(p, shapely.union_all(ho)) if ho else p
def buildings():
    F = [f for f in features("buildings") if f.get("geometry")]; return np.array([poly(f["geometry"]) for f in F], object), [f["attributes"] for f in F]

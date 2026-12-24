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
RG = MUNI and (RAW / "muni/rg_buildings.json").exists()
def ramat_gan():
    """the city's buildings of 2025, and the public ones that only its list of 2023 has: outlines and dict(id, fl, y, use, biz, name, addr)"""
    G, A = [], []; one = ("גן ילדים", "גני ילדים", "מקלט", "מבנה עזר", "מעון", "חדר ט", "חממה", "מועדון")
    for n, k in (("rg_buildings", "g"), ("rg_buildings23", "h")):
        F = [f for f in features(n) if f.get("geometry")]; g = np.array([poly(f["geometry"]) for f in F], object)
        if k == "h":
            T = shapely.STRtree(np.array(G, object)); p, q = T.query(g, predicate="intersects"); fresh = np.bincount(p, shapely.area(shapely.intersection(g[p], np.array(G, object)[q])), len(g)) < .3 * shapely.area(g)
        for i, (o, f) in enumerate(zip(g, F)):
            a = f["attributes"]; s = lambda c: (a.get(c) or "").strip() if isinstance(a.get(c) or "", str) else str(a[c]); sym, d = s("symbol"), s("descriptio"); ar = o.area
            if ar < 9 or k == "h" and not fresh[i] or "בתכנון" in (sym, s("entity")) or "הרוס" in sym or "הרוס" in d: continue
            pub = "ציבור" in sym; fl = a.get("NUM_FLOORS") or 0; y = a.get("year") or 0; sure = fl > 0
            if pub and not fl and (ar < 60 or any(w in d for w in one)): fl = 1
            num_ = s("BLDG_LETT") if k == "h" else f"{a.get('BLDG_NUM') or ''}{s('BLDG_LETT')}"
            G.append(o); A.append(dict(id=k + str(a.get("OBJECTID") or a.get("FID")), fl=float(fl), sure=sure, y=int(y) if 1900 < y < 2027 else 0, use=5 if pub else 1 if "מגורים" in sym or "מעורב" in sym else (2 if fl > 3 or "משרדים" in d else 3) if "עסקים" in sym else 0, biz=int("מעורב" in sym or "עסק" in d or "חנוי" in d or bool(a.get("NUM_BUSNS")) and not pub), name=s("NAME"), addr=[s("STREET_NAM"), num_]))
    return np.array(G, object), A

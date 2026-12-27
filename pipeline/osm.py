"""OpenStreetMap features in the local frame (metres east / north of ORIGIN), read from the clipped parquet files."""
import json, functools, numpy as np, shapely, pyarrow.parquet as pq
from config import *
class Layer:
    def __init__(s, kind):
        t = pq.read_table(WORK / f"osm_{kind}.parquet"); s.id = np.array(t["id"].to_pylist()); s.t = [json.loads(x) for x in t["tags"].to_pylist()]
        s.g = shapely.transform(shapely.from_wkb(np.array(t["wkb"].to_pylist(), object)), lambda c: c - (OX, OY))
        if kind == "area": bad = ~shapely.is_valid(s.g); s.g[bad] = shapely.make_valid(s.g[bad])
    def sel(s, f): i = np.array([k for k, t in enumerate(s.t) if f(t)], int); return i
    def geo(s, f): return s.g[s.sel(f)]
@functools.lru_cache(None)
def layer(kind):
    L = Layer(kind)
    if kind == "area":   # what photographs show and the map leaves out or shows only for now: id -> tags to change ("" removes)
        for i, t in ({} if JLM else FIX).items():
            for k in np.nonzero(L.id == i)[0]: L.t[k] = {a: b for a, b in {**L.t[k], **t}.items() if b != ""}
        import sites, parks; E = [*sites.paved(), *parks.paved()]; L.id = np.concatenate([L.id, -1 - np.arange(len(E))]); L.t += [{"paved": "square"} for _ in E]; L.g = np.concatenate([L.g, np.array(E, object)])   # forecourts the map does not show
        if JLM:   # the map draws Mamilla as one block with its street inside: the street is open to the sky, so the block is two
            at = {int(k): i for i, k in enumerate(L.id)}; W = layer("line"); s = [g for k, g in zip(W.id, W.g) if int(k) == 29256018]
            if 158063849 in at and s:
                i = at[158063849]; c = shapely.get_coordinates(s[0]); v = c[0] - c[1]; through = shapely.LineString(np.vstack([c[0] + v / np.hypot(*v) * 25, c]));   # the mapped line stops just inside the block
                q = sorted(polys(shapely.difference(L.g[i], through.buffer(MAMILLA, cap_style="flat"))), key=lambda p: -p.area)[:2]; L.g[i] = q[0]; L.id = np.concatenate([L.id, [900158063849]]); L.t.append(dict(building="yes")); L.g = np.concatenate([L.g, np.array(q[1:2], object)])
    return L
MAMILLA = 5.2   # half the width of its street
# Rabin Square: the pool of the city hall, a planted bed, and the building site of the light rail, drawn as the finished square
FIX = {203810095: {"natural": "", "water": "", "leisure": "swimming_pool"}, 1012222893: {"natural": "", "water": "", "landuse": "flowerbed"}, 1011993415: {"landuse": "", "paved": "square"}, 1168120142: {"landuse": ""}, -9523249: {"highway": "", "paved": "square"}, 56135949: {"paved": "square"}, 175068410: {"paved": "square"},
       503211675: {"amenity": "", "highway": "pedestrian"}}   # Century Fountain in Ramat Gan: jets out of a paved floor, no basin
def polys(g):
    if g is None or g.is_empty: return []
    if g.geom_type == "Polygon": return [g]
    return [p for q in getattr(g, "geoms", []) for p in polys(q)]
def lines(g): return [q for q in shapely.get_parts(g) if q.geom_type == "LineString"] if g.geom_type != "GeometryCollection" else [r for q in g.geoms for r in lines(q)]
def box(lonlat):
    c = np.array([to_m.transform(x, y) for x in (lonlat[0], lonlat[2]) for y in (lonlat[1], lonlat[3])]) - (OX, OY); return c[:, 0].min(), c[:, 1].min(), c[:, 0].max(), c[:, 1].max()
CITY = {"Jerusalem": "Jerusalem"} if JLM else {"Tel-Aviv": "Tel Aviv-Yafo", "Ramat Gan": "Ramat Gan", "Givatayim": "Givatayim"}; HOME = "Jerusalem" if JLM else "Tel Aviv-Yafo"
@functools.lru_cache(None)
def cities():
    a = layer("area"); out = {}
    for i in a.sel(lambda t: t.get("boundary") == "administrative" and t.get("admin_level") == "8"):
        n = a.t[i].get("name:en")
        if n: out[CITY.get(n, n)] = a.g[i]
    return out
@functools.lru_cache(None)
def detail_area(): return shapely.union_all([cities()[n] for n in CITY.values()])
@functools.lru_cache(None)
def sea():
    """Everything west of the mapped coastline."""
    if JLM: return shapely.Polygon()
    L = shapely.line_merge(shapely.union_all(layer("line").geo(lambda t: t.get("natural") == "coastline"))); x0, y0, x1, y1 = box(CONTEXT); b = shapely.box(-40000, y0 - 100, x1 + 1000, y1 + 100); s = [p for p in shapely.get_parts(shapely.polygonize([shapely.union_all([L, b.boundary])])) if p.area > 1e4]
    big = max((p for p in s if p.bounds[0] < -39000), key=lambda p: p.area); return big

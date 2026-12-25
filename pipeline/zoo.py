"""The Ramat Gan Safari: which animals live in which mapped enclosure, places they walk between, and the fences -> tiles/zoo.json
Enclosures, water, roads and fences are mapped (OpenStreetMap); how many animals there are, and where they stand, is made up."""
from osm import *
ZOO, SAVANNA, LIONS, LAKE = 1003998576, 1004072714, 99153301, 45272450
HERDS = [("elephant", 151643627, 5), ("elephant", 151643623, 3), ("giraffe", 151643634, 4), ("giraffe", 151643630, 4), ("oryx", 151643644, 6), ("lion", LIONS, 3), ("lioness", LIONS, 8), ("flamingo", 45272844, 34)]
OPEN = [("rhino", 13, (5050, -3700), 190), ("zebra", 24, (5080, -3680), 230), ("oryx", 34, (5040, -3780), 260), ("ostrich", 9, (5000, -3760), 260), ("hippo", 18, (4995, -3560), 85), ("zebra", 12, (4330, -3850), 170), ("oryx", 16, (4320, -3830), 170), ("rhino", 4, (4330, -3860), 140)]   # the drive-through part, by neighbourhood
def spots(region, n, reach, rng):
    """places to stand and the straight ways between them that stay inside"""
    P = []; x0, y0, x1, y1 = region.bounds; shapely.prepare(region)
    for _ in range(6000):
        p = np.array([rng.uniform(x0, x1), rng.uniform(y0, y1)])
        if shapely.contains_xy(region, *p) and all(np.hypot(*(p - q)) > reach * .22 for q in P): P.append(p)
        if len(P) >= n: break
    P = np.array(P); W = [[int(j) for j in range(len(P)) if j != i and np.hypot(*(P[i] - P[j])) < reach and shapely.contains(region, shapely.LineString([P[i], P[j]]))] for i in range(len(P))]
    k = [i for i in range(len(P)) if W[i]]; m = {a: b for b, a in enumerate(k)}; return [[round(float(P[i][0]), 1), round(float(-P[i][1]), 1)] for i in k], [[m[j] for j in W[i]] for i in k]
if __name__ == "__main__":
    a, l = layer("area"), layer("line"); g = {int(k): a.g[i] for i, k in enumerate(a.id)}; rng = np.random.default_rng(5); out = dict(herds=[], fences=[])
    if ZOO in g:
        z = g[ZOO]; box = z.buffer(30); water = shapely.union_all([q for q in a.geo(lambda t: t.get("natural") == "water") if q.intersects(box)]); ways = shapely.union_all([shapely.buffer(q, 4.5) for q in l.geo(lambda t: t.get("highway") in ("track", "service", "residential", "footway", "path", "motorway", "trunk", "primary", "secondary")) if q.intersects(box)])
        f = WORK / "tiles_state.pkl"; O = shapely.from_wkb(np.load(WORK / "outlines.npy", allow_pickle=True)); O = O[shapely.STRtree(O).query(box, predicate="intersects")]; solid = shapely.union_all(O).buffer(2.5); import pickle; T = pickle.load(open(f, "rb"))["trees"]; T = T[shapely.contains_xy(box, T[:, 0], T[:, 1])]; wood = shapely.union_all(shapely.buffer(shapely.points(T[:, :2]), 1.5))
        for k, i, n in HERDS:
            if i not in g: continue
            r = g[i].buffer(-2.5) if k != "flamingo" else g[i].buffer(2.2).difference(g[i].buffer(-1.6)); r = r.difference(solid).difference(wood if k != "flamingo" else shapely.Point()); r = r.difference(water).difference(ways) if k != "flamingo" else r
            p, w = spots(r, 40 if k != "flamingo" else 90, 26 if k != "flamingo" else 6, rng)
            if p: out["herds"].append(dict(k=k, n=n, p=p, w=w))
        s = g.get(SAVANNA)
        if s is not None:
            inner = shapely.union_all([a.g[i] for i in a.sel(lambda t: t.get("attraction") == "animal" or t.get("natural") == "wood")]); r = s.buffer(-6).difference(shapely.union_all([water.buffer(1.5), ways, solid, wood, inner.buffer(3)]))
            for k, n, c, rad in OPEN:
                p, w = spots(r.intersection(shapely.Point(c).buffer(rad)), 60, 48, rng)
                if p: out["herds"].append(dict(k=k, n=n, p=p, w=w))
        F = [*[q.exterior for i in a.sel(lambda t: t.get("barrier") == "fence") for q in polys(a.g[i]) if q.intersects(z)], *[q for q in l.geo(lambda t: t.get("barrier") == "fence") if q.intersects(z) and not q.is_closed]]
        for q in F: c = np.asarray(shapely.simplify(q, .3).coords)[:, :2]; out["fences"].append([[round(float(x), 1), round(float(-y), 1)] for x, y in c])
        out["at"] = [round(z.centroid.x), round(-z.centroid.y)]
    (OUT / "zoo.json").write_text(json.dumps(out, separators=(",", ":"))); print("animals", {h["k"]: h["n"] for h in out["herds"]}, "places", [len(h["p"]) for h in out["herds"]], "fences", len(out["fences"]))

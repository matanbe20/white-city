"""What stands on the beaches and lies in the harbours: rows of parasols and loungers, boats along the mapped piers and quays.
The beaches, piers, quays and lifeguard huts are mapped; the single parasols and boats are not, their rows are laid out here."""
import math, numpy as np, shapely
from shapely import STRtree
from osm import *
KIND = dict(parasol=4, lounger=5, parasol2=6, sail=7, motor=8, fishing=9)
rnd = lambda *a: abs(math.sin(sum(v * k for v, k in zip(a, (12.9898, 78.233, 37.719)))) * 43758.5453) % 1
def shores(se, g, reach):
    """points every 0.9 m along the waterline of g with the direction inland"""
    for l in lines(shapely.line_merge(shapely.intersection(shapely.boundary(se), g.buffer(reach)))):
        if l.length < 30: continue
        s = np.arange(4, l.length - 4, .9); a, b = (shapely.get_coordinates(shapely.line_interpolate_point(l, np.clip(s + o, 0, l.length))) for o in (-9, 9)); p = shapely.get_coordinates(shapely.line_interpolate_point(l, s)); d = b - a; d /= np.hypot(*d.T)[:, None] + 1e-9; n = np.column_stack([-d[:, 1], d[:, 0]]); k = len(p) // 2
        if shapely.contains_xy(se, *(p[k] + n[k] * 3)): n = -n
        yield p, d, n
def seaside(A, L, P, se, solid, breaks):
    """rows of kind, x, y, direction, scale, height (nan: on the ground)"""
    out = []; HT = STRtree(solid); near = lambda q, r: len(HT.query(shapely.Point(q), predicate="dwithin", distance=r)) > 0
    walk = L.geo(lambda t: t.get("highway") in ("footway", "path", "steps", "cycleway", "pedestrian")); W = STRtree(walk)
    for g in A.geo(lambda t: t.get("natural") == "beach"):
        c = g.centroid
        if g.area < 7000 or not (-3000 < c.x < 0 and -4600 < c.y < 1900): continue
        inner = g.buffer(-3.5); shapely.prepare(inner)
        for p, d, n in shores(se, g, 5):
            for j in range(0, len(p), 4):              # 3.6 m apart, in blocks of nine with a way to the water between them
                b = j // 48
                if (j // 4) % 12 > 8 or rnd(b, c.x) < .22: continue
                kind = "parasol" if rnd(b, c.y) < .55 else "parasol2"
                for r in range(4):
                    q = p[j] + n[j] * (17 + r * 4.6 + (rnd(b) * 5)) + d[j] * (rnd(j, r) - .5) * .5
                    if rnd(j, r, b) < .12 or not shapely.contains_xy(inner, *q) or near(q, 4) or len(W.query(shapely.Point(q), predicate="dwithin", distance=2.2)): continue
                    a = math.atan2(-n[j][1], -n[j][0]); out.append((KIND[kind], *q, a, 1, np.nan))
                    if rnd(r, j) < .85: out.append((KIND["lounger"], *q, a + (rnd(j) - .5) * .25, 1, np.nan))
    n0 = len(out); put, polys_ = [], []
    def boat(kind, c, u, l, w, water, z):
        """one boat, if it lies in open water and touches no other"""
        v = np.array([-u[1], u[0]]); g = shapely.Polygon([c + u * l * .5 * a + v * w * .5 * b for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))])
        if not water.contains(g) or any(g.intersects(o) for o in polys_): return
        polys_.append(g); out.append((KIND[kind], *c, math.atan2(u[1], u[0]), l / 10, z))
    bay = shapely.union_all(A.geo(lambda t: t.get("leisure") == "marina" and t.get("natural") == "water")); pl = [l for l in L.geo(lambda t: t.get("man_made") == "pier") if l.distance(bay) < 5 and l.length > 25] if not bay.is_empty else []
    pa = A.geo(lambda t: t.get("man_made") == "pier"); water = shapely.difference(shapely.union_all([bay, se]), shapely.union_all([*[l.buffer(1.5) for l in pl], *[g.buffer(.4) for g in pa], breaks])); shapely.prepare(water)
    for l in pl:
        for s in np.arange(3, l.length - 2, 4.5):
            a, b = l.interpolate(s - .5), l.interpolate(s + .5); u = np.array([b.x - a.x, b.y - a.y]); u /= np.hypot(*u) + 1e-9
            for sd in (1, -1):
                h = rnd(s, l.length, sd)
                if h < .1: continue
                n = np.array([-u[1], u[0]]) * sd; k = 8 + 4.5 * rnd(s, sd); boat("sail" if h < .66 else "motor", np.array([(a.x + b.x) / 2, (a.y + b.y) / 2]) + n * (2.0 + k / 2), -n, k, k * .30, water, -.3)
    hb = next((g for g, t in zip(P.g, P.t) if t.get("man_made") == "harbour" and "יפו" in t.get("name", "")), None)   # the old port of Jaffa: boats with their bows to the quay
    if hb is not None:
        for p, d, n in shores(se, hb.buffer(330), 0):
            for j in range(0, len(p), 6):
                if rnd(j, 3) < .30 or not shapely.LineString([p[j], p[j] - [700, 0]]).intersects(breaks): continue
                k = 6.5 + 6 * rnd(j, 5); boat("fishing" if rnd(j, 7) < .6 else "motor" if rnd(j, 8) < .6 else "sail", p[j] - n[j] * (1.6 + k / 2), n[j], k, k * .32, water, -.3)
    print("parasols and loungers", n0, "boats", len(out) - n0); return np.array(out, float).reshape(-1, 6)

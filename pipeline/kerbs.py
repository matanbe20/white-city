"""Houses and lanes: outlines from the surveys and the map cross a kerb here and there, and works sheds stand in the road. A car must get past them all."""
import pickle, collections, numpy as np, shapely
from osm import *
from roads import num, fits
def count(r):
    """one way? how many lanes? as in tiles.setup"""
    t, w = r["t"], r["w"]; one = t.get("oneway") in ("yes", "1", "-1") or t.get("highway", "").startswith("motorway") or t.get("junction") == "roundabout"; n = max(1, int(num(t.get("lanes"))) or max(1 if one else 2, round((w - 2.05 * r["p"]) / 3.4) if r["k"] > 1 else 1)); return one, 1 if w < 6 and not one and r["k"] >= 1 else fits(n, w, r["p"], one) if r["k"] >= 1 else n
def bends(l, tight=.28, lead=1):
    """the pieces of a line that turn by more than .28 in 4 m (a radius under 14 m): the back wheels run inside the front ones there"""
    out = []
    for g in shapely.get_parts(l):
        n = int(g.length)
        if n < 5: continue
        q = shapely.get_coordinates(shapely.line_interpolate_point(g, np.linspace(0, g.length, n + 1))); d = np.diff(q, axis=0); h = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); k = np.flatnonzero(np.abs(h[4:] - h[:-4]) > tight)
        if len(k): out += [shapely.linestrings(q[max(0, i[0] - lead):i[-1] + 6 + lead]) for i in np.split(k, np.flatnonzero(np.diff(k) > 1) + 1)]
    return out
def paths(half=1.4):
    """the strip a car needs in the middle of every lane, half its width to each side with some room to spare"""
    from traffic import offs; out = []
    for r in pickle.load(open(WORK / "roads.pkl", "rb")):
        if r["k"] < 1 or r["br"] or len(r["xyz"]) < 2: continue
        w, p = r["w"], r["p"]; one, n = count(r)
        use = w - p * 2.05; o = offs(use, -w / 2 + (2.05 if p == 2 or p and one else 0) + use / 2, n, one); L = shapely.linestrings(r["xyz"][::-1 if r["t"].get("oneway") == "-1" else 1, :2]); a, b = min(o) - half, max(o) + half
        q = shapely.offset_curve(L, (a + b) / 2) if abs(a + b) > .1 else L; q = L if q.is_empty else q; out.append(shapely.buffer(q, (b - a) / 2, cap_style="round", quad_segs=3)); out += [shapely.buffer(s, (b - a) / 2 + .35, quad_segs=3) for s in bends(q)]; ends = shapely.points(r["xyz"][[0, -1], :2]); out += list(shapely.buffer(ends, min(w / 2, 2.4), quad_segs=3))   # and room to turn at both ends
    return np.array(out, object)
def curves():
    import turns; R = pickle.load(open(WORK / "roads.pkl", "rb")); [r.update(one=o, lanes=n) for r in R for o, n in [count(r)]]; R = [{**r, "xyz": r["xyz"][::-1]} if r["t"].get("oneway") == "-1" else r for r in R]; return turns.corridors(R, 1.3)[1]
def trim(B):
    """cuts the houses back to where the lanes begin; what hangs over a street, four metres up or more, stays; what stands mostly in the road goes"""
    K = np.concatenate([paths(), curves()]); T = shapely.STRtree(K); G = np.array([o["g"] for o in B], object); a, b = T.query(G, predicate="intersects"); by = collections.defaultdict(list); [by[i].append(j) for i, j in zip(a, b)]; gone, more, n, off = set(), [], 0, 0.
    for i, js in by.items():
        o = B[i]; road = shapely.union_all(K[js]); g = shapely.make_valid(shapely.difference(o["g"], road)); cut = o["g"].area - g.area
        if cut < .03: continue
        n += 1; off += cut; P = sorted((q for q in polys(shapely.buffer(shapely.buffer(g, -.15, join_style="mitre"), .15, join_style="mitre")) if q.area > 6), key=lambda q: -q.area)
        if not P or P[0].area < .4 * o["g"].area and o["g"].area < 260: gone.add(i); continue
        if o.get("parts"): o["parts"] = [(q, *p[1:]) for p in o["parts"] for q in (polys(shapely.make_valid(shapely.difference(p[0], road))) if p[1] < 4 else [p[0]]) if q.area > 3]
        else: more += [{**o, "id": f"{o['id']}~{m}", "g": q, "c": shapely.centroid(q), "area": q.area} for m, q in enumerate(P[1:], 1) if q.area > 40]
        o["g"], o["c"], o["area"] = P[0], shapely.centroid(P[0]), P[0].area
    print("houses cut back to the lanes", n, "m2 in all", round(off), "taken out", len(gone), sorted(B[i]["id"] for i in gone)[:12], "split by a street", len(more), flush=True); return [o for i, o in enumerate(B) if i not in gone] + more

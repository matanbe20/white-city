"""The road bridges over the Yarkon: which decks carry open railings, and what src/bridges.js needs to model them.
Lines and heights are the mapped ones (roads.py); what the bridges look like was read from street photographs."""
import numpy as np, shapely
GROUPS = dict(namir=(24891082, 33636723, 98540124), gabirol=(30132409, 30693856, 188963006), greenline=(1523490317,), taarucha=(27340010, 31786515, 1182690699, 1182690700))
OPEN = {i for g in GROUPS.values() for i in g}   # no solid parapet and no plain columns there
def model(R, L, Z):
    """rails: the free edges of the decks with their height; piers: [x, -y, foot, top, turn, width] where a deck stands on the banks"""
    water = shapely.union_all([g for g, t in zip(L.g, L.t) if t.get("natural") == "water" and 1900 < g.centroid.y < 12000]); out = {}; by = {r["id"]: r for r in R}
    for n, ids in GROUPS.items():
        D = [by[i] for i in ids if i in by and by[i]["br"]]; X = [np.array(r["xyz"], float) for r in D]; ln = [shapely.LineString(x[:, :2]) for x in X]; W = [r["w"] / 2 + (.1 if r["foot"] else .5) for r in D]; rails, piers = [], []
        for k, (x, l, w) in enumerate(zip(X, ln, W)):
            h = lambda p, x=x, l=l: float(np.interp(l.project(p), [l.project(shapely.Point(q)) for q in x[:, :2]], x[:, 2])); rest = [shapely.buffer(ln[j], W[j] + .4, cap_style="flat") for j in range(len(D)) if j != k]
            for s in (-1, 1):
                e = shapely.offset_curve(l, s * (w - .12)); e = shapely.difference(e, shapely.union_all(rest)) if rest else e
                for q in getattr(e, "geoms", [e]):
                    if q.length < 4: continue
                    P = [q.interpolate(t, normalized=True) for t in np.linspace(0, 1, max(2, round(q.length / 2) + 1))]; rails.append([[round(p.x, 2), round(-p.y, 2), round(h(p), 2)] for p in P])
            if D[k]["foot"] and n != "greenline" or n == "taarucha" and not D[k]["foot"] and l.length < 20: continue
            cut = shapely.intersection(l, water); at = []
            if not cut.is_empty: a, b = sorted(l.project(shapely.Point(c)) for c in (shapely.get_coordinates(cut)[0], shapely.get_coordinates(cut)[-1])); at = [a - 2.5, b + 2.5, *np.arange(a - 28, 6, -25.5), *np.arange(b + 28, l.length - 6, 25.5)]
            for t in at:
                p = l.interpolate(t); z = float(Z(p.x, p.y)); d = np.subtract(l.interpolate(t + 1).coords[0], l.interpolate(t - 1).coords[0])
                if 0 < t < l.length and h(p) - 1.3 - z > 1.2: piers.append([round(p.x, 2), round(-p.y, 2), round(z - .6, 2), round(h(p) - 1.25, 2), round(float(np.arctan2(d[1], d[0])), 3), round(D[k]["w"], 1)])
        out[n] = dict(rails=rails, piers=piers, line=[[[round(float(v), 2) for v in (a, -b, c)] for a, b, c in x] for x in X], w=[r["w"] for r in D]); print("  bridge", n, len(D), "decks", len(rails), "rails", len(piers), "piers")
    return out

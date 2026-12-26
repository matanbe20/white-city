"""The road bridges over the Yarkon: which decks carry open railings, and what src/bridges.js needs to model them.
Lines and heights are the mapped ones (roads.py); what the bridges look like was read from street photographs."""
import numpy as np, shapely
GROUPS = dict(namir=(24891082, 33636723, 98540124), gabirol=(30132409, 30693856, 188963006), greenline=(1523490317,), taarucha=(27340010, 31786515, 1182690699, 1182690700))
AYALON = (22788894, 28665932, 28665930, 31065858, 31065979, 295569086, 295566024, 295566028, 1593594455, 1593594460, 35206751, 34330962, 95207386, 96960853, 295573363)   # motorway, its slip roads and four tracks over the river and Rokach
FILL = shapely.MultiPolygon([shapely.box(2560, 2250, 2790, 2306), shapely.Polygon([(2560, 2449), (2860, 2449), (2860, 2612), (2560, 2612)]), shapely.box(2690, 2697, 2960, 2830)])   # between the river and Rokach, and at both ends, they lie on earth between walls of stone, not on columns
GIRDERS = {i for i in AYALON if i not in (31065979,)} | {27340010, 31786515}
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
            if D[k]["foot"] and n != "greenline" or n == "taarucha": continue
            cut = shapely.intersection(l, water); at = []
            if not cut.is_empty: a, b = sorted(l.project(shapely.Point(c)) for c in (shapely.get_coordinates(cut)[0], shapely.get_coordinates(cut)[-1])); at = [a - 2.5, b + 2.5, *np.arange(a - 28, 6, -25.5), *np.arange(b + 28, l.length - 6, 25.5)]
            for t in at:
                p = l.interpolate(t); z = float(Z(p.x, p.y)); d = np.subtract(l.interpolate(t + 1).coords[0], l.interpolate(t - 1).coords[0])
                if 0 < t < l.length and h(p) - 1.3 - z > 1.2: piers.append([round(p.x, 2), round(-p.y, 2), round(z - .6, 2), round(h(p) - 1.25, 2), round(float(np.arctan2(d[1], d[0])), 3), round(D[k]["w"], 1)])
        out[n] = dict(rails=rails, piers=piers, line=[[[round(float(v), 2) for v in (a, -b, c)] for a, b, c in x] for x in X], w=[r["w"] for r in D]); print("  bridge", n, len(D), "decks", len(rails), "rails", len(piers), "piers")
    if "taarucha" in out: out["taarucha"] |= taarucha(by, Z)
    out["ayalon"] = ayalon(by, R, Z); return out
def taarucha(by, Z):
    """Two decks side by side, each with its footway on the outer side, on girders; under each two rows of six round columns, 24 m apart: a third of the way over the river and at its eastern bank (measured in a street photograph)"""
    A, B = by[31786515], by[27340010]; l = shapely.LineString(A["xyz"][:, :2]); beams, bents = [], []
    for r, foot in ((A, by[1182690699]), (B, by[1182690700])):
        c = r["xyz"]; g = shapely.LineString(c[:, :2]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]; z = lambda t: float(np.interp(t, s, c[:, 2])); F = shapely.LineString(foot["xyz"][:, :2])
        def at(t): p = g.interpolate(t); d = np.subtract(g.interpolate(min(t + 1, g.length)).coords[0], g.interpolate(max(t - 1, 0)).coords[0]); return p, d / np.hypot(*d)
        p, d = at(g.length / 2); q = F.interpolate(F.project(p)); side = np.sign(-d[1] * (q.x - p.x) + d[0] * (q.y - p.y)); a, b = -side * (r["w"] / 2 + .1), side * (r["w"] / 2 + foot["w"] + .2)   # from the inner edge to the outer one
        for o in np.linspace(a + side * .6, b - side * .5, 6): beams.append([[round(p.x - d[1] * o, 2), round(-(p.y + d[0] * o), 2), round(z(t) - .4, 2)] for t in np.linspace(3, g.length - 3, 14) for p, d in [at(t)]])
        for u in (10.2, 34.2, 58.2):
            t = g.project(l.interpolate(u)); p, d = at(t); m = (a + b) / 2; x, y = p.x - d[1] * m, p.y + d[0] * m; h = z(t) - 1.35
            if h - float(Z(x, y)) < 1.2: continue
            w = abs(b - a); bents.append([round(x, 2), round(-y, 2), round(float(np.arctan2(d[1], d[0])), 3), round(w, 1), round(h, 2), [[round(float(o), 2), -2.] for o in np.linspace(-w / 2 + .75, w / 2 - .75, 6)]])
    print("  HaTa'arucha:", len(beams), "girders", len(bents), "rows of columns"); return dict(beams=beams, bents=bents)
def ayalon(by, R, Z):
    """beams: the girders under the open spans [points, on the edge]; bents: [x, -y, turn, width, underside, [feet]]; glass, rail: what stands on the parapets"""
    from shapely.ops import substring; D = [by[i] for i in AYALON if i in by and by[i]["br"] and len(by[i]["xyz"]) > 1]; lanes = [(shapely.LineString(r["xyz"][:, :2]), r["w"] / 2 + .9) for r in R if not r["br"] and len(r["xyz"]) > 1 and abs(r["xyz"][0][0] - 2720) < 700 and abs(r["xyz"][0][1] - 2500) < 700]; beams, bents = [], []
    for r in D:
        c = r["xyz"]; l = shapely.LineString(c[:, :2]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]; z = lambda t: float(np.interp(t, s, c[:, 2])); w = r["w"] / 2 + (.75 if r["rail"] else .5); open_ = shapely.difference(l, FILL)
        for q in getattr(open_, "geoms", [open_]):
            if q.length < 8: continue
            a, b = sorted((l.project(shapely.Point(q.coords[0])), l.project(shapely.Point(q.coords[-1])))); n = max(2, round((2 * w - 1.6) / 2.6) + 1); at = np.linspace(a, b, max(2, round((b - a) / 7) + 1))
            P = [l.interpolate(t) for t in at]; T = [np.subtract(l.interpolate(min(t + 1, l.length)).coords[0], l.interpolate(max(t - 1, 0)).coords[0]) for t in at]; T = [t / np.hypot(*t) for t in T]; H = [z(t) for t in at]
            for k in range(n): o = -w + .8 + k * (2 * w - 1.6) / (n - 1); beams.append([[round(p.x - t[1] * o, 2), round(-(p.y + t[0] * o), 2), round(h - .4, 2)] for p, t, h in zip(P, T, H)])
            m = max(1, round((b - a) / 23)); 
            for j in range(m + 1):
                t = a + (b - a) * j / m; p = l.interpolate(min(max(t, a + .8), b - .8)); d = np.subtract(l.interpolate(min(t + 1, l.length)).coords[0], l.interpolate(max(t - 1, 0)).coords[0]); d = d / np.hypot(*d); h = z(t) - 1.55; f = float(Z(p.x, p.y))
                if h - f < 1.4: continue
                k = max(1, round(2 * w / 6)); feet = [o for o in ((np.arange(k) + .5) / k * 2 * w - w) if not any(g.distance(shapely.Point(p.x - d[1] * o, p.y + d[0] * o)) < e for g, e in lanes)]
                if any(g.distance(p) < e - .5 for g, e in lanes) and not feet: continue
                bents.append([round(p.x, 2), round(-p.y, 2), round(float(np.arctan2(d[1], d[0])), 3), round(2 * w, 1), round(h, 2), [[round(float(o), 2), round(min(float(Z(p.x - d[1] * o, p.y + d[0] * o)), f) - .8, 2)] for o in feet]])
    side = lambda i, sd, y0, y1: next(([[round(x, 2), round(-y, 2), round(float(np.interp(l.project(shapely.Point(x, y)), s, c[:, 2])), 2)] for x, y in e] for r in D if r["id"] == i for c in [r["xyz"]] for l in [shapely.LineString(c[:, :2])] for s in [np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]] for e in [[v for v in shapely.get_coordinates(shapely.segmentize(shapely.offset_curve(l, sd * (r["w"] / 2 + .42)), 2.5)) if y0 < v[1] < y1]]), [])
    out = dict(beams=beams, bents=bents, glass=side(295569086, 1, 2300, 2470) , rail=[side(28665932, -1, 2296, 2600)]); print("  Ayalon over the Yarkon:", len(D), "decks", len(beams), "girders", len(bents), "bents", len(out["glass"]), "glass", len(out["rail"][0]), "railing"); return out

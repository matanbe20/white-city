"""Cut ground, streets, bridges, trees and street furniture into 512 m tiles -> work/tiles/*.npz"""
import collections, concurrent.futures as cf, math, pickle, sys, time, mapbox_earcut as earcut
import shapely.ops; from shapely import STRtree
from scipy.spatial import cKDTree
from osm import *; from muni_read import MUNI; import muni_read; from roads import num; from seaside import seaside; import bridges, courts, jerusalem
TS, CELL, SEA = 512, 8, -.35
NAMES = "road sidewalk plaza grass path court white yellow curb deck pier pool track lake bulkhead dirt bed sand rock granite timber esplanade cycle deckedge riprap under yard service ballast field rubber seabed steel sleeper slabs masonry scrub lane poolside".split(); CLS = {k: i for i, k in enumerate(NAMES)}
_g = {}
def grid(name):
    if name not in _g: _g[name] = np.load(WORK / f"{name}.npy", mmap_mode="r"); _g["m"] = json.loads((WORK / "dem.json").read_text())
    return _g[name], _g["m"]
def samp(a, x, y, x0, y1, r):
    c = np.clip((np.asarray(x, "f8") - x0) / r, 0, a.shape[1] - 1.001); q = np.clip((y1 - np.asarray(y, "f8")) / r, 0, a.shape[0] - 1.001); c0, r0 = c.astype(int), q.astype(int); fc, fr = c - c0, q - r0
    return (a[r0, c0] * (1 - fc) + a[r0, c0 + 1] * fc) * (1 - fr) + (a[r0 + 1, c0] * (1 - fc) + a[r0 + 1, c0 + 1] * fc) * fr
def Z(x, y):
    import tayelet; a, m = grid("dem"); f = lambda x, y: samp(a, x, y, m["x0"], m["y1"], 2); return jerusalem.step(f, x, y) if JLM else tayelet.foot(f, x, y)
def Wl(x, y): a, m = grid("water"); return samp(a, x, y, m["x0"] + 8, m["y1"] - 8, m["water"])
class Mesh:
    def __init__(s): s.V, s.C, s.I, s.n = [], [], [], 0
    def add(s, v, c, i): s.V.append(np.asarray(v, "f8")); s.C.append(np.full(len(v), CLS[c], "i2") if isinstance(c, str) else np.asarray(c, "i2")); s.I.append(np.asarray(i, "i8").reshape(-1, 3) + s.n); s.n += len(v)
    def poly(s, p, c, zf, down=False):
        R = [np.asarray(p.exterior.coords)[:-1, :2]] + [np.asarray(r.coords)[:-1, :2] for r in p.interiors]; v = np.concatenate(R); t = earcut.triangulate_float64(v, np.cumsum([len(r) for r in R]).astype(np.uint32)).reshape(-1, 3)
        if not len(t): return
        a = v[t]; cr = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0]); f = (cr < 0) != down; t[f] = t[f][:, ::-1]; s.add(np.column_stack([v, zf(v[:, 0], v[:, 1])]), c, t)
    def strip(s, line, c, z0, z1):
        q = np.asarray(shapely.segmentize(line, CELL).coords)[:, :2]; n = len(q); v = np.concatenate([np.column_stack([q, z0(q[:, 0], q[:, 1])]), np.column_stack([q, z1(q[:, 0], q[:, 1])])]); i = np.arange(n - 1); s.add(v, c, np.concatenate([np.column_stack([i, i + 1, i + n]), np.column_stack([i + 1, i + n + 1, i + n])]))
    def out(s): return (np.concatenate(s.V), np.concatenate(s.C), np.concatenate(s.I)) if s.n else (np.zeros((0, 3)), np.zeros(0, "i2"), np.zeros((0, 3), "i8"))
def drape(m, geom, c, zf, cells, tree):
    for p in polys(geom):
        if p.area < .05: continue
        shapely.prepare(p); idx = tree.query(p, predicate="intersects"); full = shapely.contains_properly(p, cells[idx])
        for k in idx[full]: m.poly(cells[k], c, zf)
        if (~full).any():
            for q in shapely.intersection(cells[idx[~full]], p):
                for r in polys(q):
                    if r.area > .01: m.poly(r, c, zf)
def safe(op, a, b):
    try: return op(a, b)
    except shapely.errors.GEOSException: return op(shapely.make_valid(shapely.set_precision(a, .001)), shapely.make_valid(shapely.set_precision(b, .001)), grid_size=.001)
def pools(A):
    """Swimming pools: the water inside a pale rim, paving round it, and the dark lines of the lanes where the basin is a rectangle to swim lengths in"""
    W = [p for g in A.geo(lambda t: t.get("leisure") == "swimming_pool" and t.get("location") not in ("indoor", "roof", "underground") and t.get("indoor") != "yes") for p in polys(g) if p.area > 12]; H = A.geo(lambda t: t.get("building", "no") not in ("no", "roof", "demolished")); T = STRtree(H); swim, rim, side, lane = [], [], [], []
    for p in W:
        if any(shapely.area(shapely.intersection(H[k], p)) > .3 * p.area for k in T.query(p, predicate="intersects")): continue
        swim.append(p); rim.append(shapely.buffer(p, .42, join_style="mitre").difference(p))
        if p.area < 3000: side.append(shapely.buffer(p, 2.2 if p.area < 60 else 3.6 if p.area < 400 else 5, join_style="mitre").difference(p))
        q = np.array(shapely.minimum_rotated_rectangle(p).exterior.coords)[:4]; u, v = q[1] - q[0], q[2] - q[1]
        if np.hypot(*u) < np.hypot(*v): q = np.roll(q, -1, axis=0); u, v = q[1] - q[0], q[2] - q[1]
        l, w = np.hypot(*u), np.hypot(*v)
        if l < 19 or w < 6 or p.area < .93 * l * w: continue
        u, v, n = u / l, v / w, max(2, round(w / 2.5))
        for i in range(n): c = q[0] + v * (i + .5) * w / n; lane += [x for x in polys(shapely.intersection(shapely.linestrings([c + u * 2, c + u * (l - 2)]).buffer(.13, cap_style="flat"), p))]
    wet = shapely.union_all(swim); print("pools", len(swim), "with lanes", len(lane)); return swim, [x for g in rim for x in polys(g.difference(wet))], [x for g in side for x in polys(g.difference(wet))], lane
S = {}
def near(key, box): T, G = S[key]; return T.query(box, predicate="intersects")
def clip(key, box): T, G = S[key]; i = near(key, box); return shapely.union_all(shapely.intersection(G[i], box)) if len(i) else shapely.Polygon()
def ribbon(m, p, d, n, L, w, c, zf, z=.02):
    k = max(1, int(math.ceil(L / 6))); t = np.linspace(0, L, k + 1); a = p + np.outer(t, d) - n * w / 2; b = p + np.outer(t, d) + n * w / 2; v = np.concatenate([a, b]); v = np.column_stack([v, zf(v[:, 0], v[:, 1]) + z]); i = np.arange(k); q = k + 1
    m.add(v, c, np.concatenate([np.column_stack([i, i + 1, i + q]), np.column_stack([i + 1, i + q + 1, i + q])]) if d[0] * n[1] - d[1] * n[0] > 0 else np.concatenate([np.column_stack([i, i + q, i + 1]), np.column_stack([i + 1, i + q, i + q + 1])]))
def railing(m, l, zf, c):
    """posts every two metres and three bars"""
    wide = .05 if c == "timber" else .025; n = max(1, round(l.length / 2)); P = [shapely.ops.substring(l, max(0, l.length * i / n - wide), min(l.length, l.length * i / n + wide)) for i in range(n + 1)]
    for q, a, b in [(q, -.05, 1.12) for q in P if q.geom_type == "LineString"] + [(l, h - wide, h + wide) for h in (.42, .76, 1.10)]:
        m.strip(q, c, lambda x, y: zf(x, y) + a, lambda x, y: zf(x, y) + b)
def along(c, step, a0, a1):
    """points, directions along a polyline, from a0 to a1"""
    l = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]; at = np.arange(a0, max(a1, a0 + 1e-3), step); p = np.column_stack([np.interp(at, l, c[:, k]) for k in range(2)]); j = np.clip(np.searchsorted(l, at, "right") - 1, 0, len(c) - 2); d = c[j + 1, :2] - c[j, :2]; return p, d / (np.hypot(*d.T)[:, None] + 1e-9)
def deckz(r):
    c = r["xyz"]; L = shapely.linestrings(c[:, :2]); l = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]; return lambda x, y: np.interp(shapely.line_locate_point(L, shapely.points(np.asarray(x, "f8"), np.asarray(y, "f8"))), l, c[:, 2])
def ways_timber(box): return clip("timber", box)
def on_deck(q, box):
    """A lamp mapped on a bridge stands on the edge of its deck, not on the ground below. q: x, y, height, ...; the highest deck there counts."""
    if not len(q): return q
    R, L = S["R"], S["street"][1]; top = np.full(len(q), -99.); at = q[:, :2].copy(); P = shapely.points(q[:, :2])
    for k in near("deck", box.buffer(2)):
        r = R[k]
        if r["rail"]: continue
        w = r["w"] / 2 + (.25 if r["foot"] else .2); s = shapely.line_locate_point(L[k], P); d = shapely.distance(L[k], P); on = (d < r["w"] / 2 + .8) & (s > .5) & (s < L[k].length - .5)
        for i in np.flatnonzero(on):
            z = float(deckz(r)(q[i, 0], q[i, 1]))
            if z > q[i, 2] + 1 and z > top[i]: c = np.array(L[k].interpolate(s[i]).coords[0][:2]); v = q[i, :2] - c; e = np.subtract(L[k].interpolate(min(s[i] + .5, L[k].length)).coords[0][:2], L[k].interpolate(max(s[i] - .5, 0)).coords[0][:2]); u = np.array([-e[1], e[0]]) / (np.hypot(*e) or 1); top[i] = z; at[i] = c + u * w * (1 if v @ u >= 0 else -1)
    q = q.copy(); k = top > -90; q[k, :2] = at[k]; q[k, 2] = top[k]; return q
def surfaces(R, G):
    """the area of each carriageway. Where a street goes straight on into a piece of another width, both taper to the mean over 16 m instead of ending in a cap that sticks out"""
    ends, mate = collections.defaultdict(list), {}
    for k, r in enumerate(R):
        if r["k"] < 1: continue
        c = r["xyz"][:, :2]
        for e, (p, q) in enumerate(((c[0], c[1]), (c[-1], c[-2]))): ends[tuple(np.round(p, 1))].append((k, e, (q - p) / (np.hypot(*(q - p)) + 1e-9)))
    for N in ends.values():
        pairs = sorted((float(a[2] @ b[2]), x, y) for x, a in enumerate(N) for y, b in enumerate(N) if x < y and a[0] != b[0]); used = set()
        for d, x, y in pairs:
            if d < -.85 and x not in used and y not in used: used |= {x, y}; mate[N[x][:2]] = N[y][0]; mate[N[y][:2]] = N[x][0]
    odd = 0
    for _ in range(3):   # a short piece between two others is not wider or narrower than both of them
        for k, r in enumerate(R):
            a, b = mate.get((k, 0)), mate.get((k, 1))
            if a is not None and b is not None and not r["br"] and G[k].length < 45: w = float(np.clip(r["w"], min(R[a]["w"], R[b]["w"]), max(R[a]["w"], R[b]["w"]))); odd += w != r["w"]; r["w"] = w
    out, n = [], 0
    for k, r in enumerate(R):
        g, h, l = G[k], r["w"] / 2, G[k].length; E = [(R[mate[k, e]]["w"] / 2 + h) / 2 if (k, e) in mate else h for e in (0, 1)]
        if r["br"] or r["k"] < 1 or max(abs(x - h) for x in E) < .15: out.append(shapely.buffer(g, h, quad_segs=6)); continue
        T = min(16, l * .46); n += 1; P = [shapely.buffer(shapely.ops.substring(g, T, l - T), h, quad_segs=4)]; u = np.linspace(0, 1, 9); f = u * u * (3 - 2 * u)
        for e in (0, 1): C = [shapely.buffer(g.interpolate(T * a if e == 0 else l - T * a), E[e] + (h - E[e]) * b, quad_segs=4) for a, b in zip(u, f)]; P += [shapely.union(a, b).convex_hull for a, b in zip(C, C[1:])]
        out.append(shapely.union_all(P))
    print("street pieces tapered into their neighbours", n, "short ones evened out", odd); return np.array(out, object)
def joints(R, G, C):
    """What closes the gaps of a bridge: a round piece where two of its parts meet at an angle, and the first 3 m of the street behind its end, at that street's own height (the ground sags there towards the lower level). Per bridge: [line, half width, heights]"""
    n = lambda p: (round(float(p[0]), 1), round(float(p[1]), 1)); E = collections.defaultdict(list); out = collections.defaultdict(list)
    for k, r in enumerate(R):
        if len(r["xyz"]) > 1 and not r["foot"] and (r["br"] or r["k"] >= 0 or r["rail"]): E[n(r["xyz"][0])].append((k, 0)); E[n(r["xyz"][-1])].append((k, 1))
    ow = [k for k, r in enumerate(R) if r["k"] >= 0 and not r["br"] and not r["foot"]]; T = STRtree(C[ow])
    def clear(q, own, z):   # not onto a street next door that lies at another height
        for i in T.query(q, predicate="intersects"):
            o = ow[i]
            if o in own: continue
            x = R[o]["xyz"]; s = shapely.line_locate_point(G[o], shapely.centroid(q)); l = np.r_[0, np.cumsum(np.hypot(*np.diff(x[:, :2], axis=0).T))]
            if abs(float(np.interp(s, l, x[:, 2])) - z) > .08: q = safe(shapely.difference, q, C[o])
        return q
    for N in E.values():
        own = {k for k, _ in N}
        for k, e in N:
            if not R[k]["br"]: continue
            c = R[k]["xyz"][::-1] if e else R[k]["xyz"]; u = c[1, :2] - c[0, :2]; u = u / (np.hypot(*u) + 1e-9)
            if len(N) > 1: out[k].append((shapely.buffer(shapely.linestrings([c[0, :2] - u * .6, c[0, :2] + u * .2]), R[k]["w"] / 2 + .5, cap_style="flat"), c[:2])); out[k][-1] = (clear(out[k][-1][0], own, c[0, 2]), c[:2])
            for j, f in N:
                if j == k or R[j]["rail"] != R[k]["rail"]: continue
                q = R[j]["xyz"][::-1] if f else R[j]["xyz"]; v = q[1, :2] - q[0, :2]; v = v / (np.hypot(*v) + 1e-9); w = min(R[k]["w"], R[j]["w"]) / 2 + .5
                if R[j]["br"]:
                    if j > k and u @ v < .3: out[k].append((shapely.Point(c[0, :2]).buffer(w, quad_segs=6), c[:2]))
                    continue
                if u @ v > -.3: continue
                l = np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))]; s = np.r_[0, 1.5, 3.]; s = s[s <= l[-1]]; p = np.column_stack([np.interp(s, l, q[:, i]) for i in range(3)])
                if len(p) > 1: out[k].append((clear(shapely.union(shapely.buffer(shapely.linestrings(p[:, :2]), w, cap_style="flat"), shapely.Point(p[0, :2]).buffer(w, quad_segs=6).intersection(shapely.buffer(shapely.linestrings([p[0, :2] - v * .3, p[0, :2] + v * 3]), w + 1, cap_style="flat"))), own, p[0, 2]), p))
    print("joints of bridges closed", sum(map(len, out.values()))); return dict(out)
def flight(line, w, caps):
    """a flight of steps, which ends at the kerb and never on the carriageway"""
    T, G = caps; k = T.query(shapely.buffer(line, w), predicate="intersects")
    if not len(k): return steps_of(line, w)
    road = shapely.union_all(G[k]).buffer(3, quad_segs=3).buffer(-3, quad_segs=3)
    for d in (.35, .9, 1.8, 3):
        p = lines(shapely.difference(line, road.buffer(d))); p = max(p, key=lambda g: g.length) if p else None
        if p is None or p.length < .8: return None
        f = steps_of(p, w)
        if f is not None and shapely.make_valid(shapely.Polygon(np.concatenate([f[0], f[1][::-1]]))).intersection(road).area < .05: return f
    return None
def steps_of(line, w):
    """where the steps of a mapped flight lie: left and right edge of every riser, heights; None where the ground is too flat or too steep for steps"""
    if line.geom_type != "LineString" or line.length < .8: return None
    s = np.linspace(0, line.length, max(3, int(line.length / .15))); q = shapely.get_coordinates(shapely.line_interpolate_point(line, s)); z = Z(*q.T) + .14
    if z[-1] < z[0]: q, z = q[::-1], z[::-1]
    z = np.maximum.accumulate(z); up = z[-1] - z[0]; n = int(round(up / .158))
    if n < 3 or up / line.length > 1.1: return None
    at = np.interp(z[0] + np.arange(n + 1) * up / n, z + np.arange(len(z)) * 1e-7, s); at[-1] = s[-1]; p = np.column_stack([np.interp(at, s, q[:, k]) for k in (0, 1)]); e = np.gradient(p, axis=0); e /= np.hypot(*e.T)[:, None] + 1e-9; v = np.column_stack([-e[:, 1], e[:, 0]]) * w / 2; return p + v, p - v, e, v, z[0], up / n, n
def stairs(m, f, c):
    l, r, e, v, z0, st, n = f
    def quad(a, b, c_, d, nr, k): V = np.array([a, b, c_, d]); f = np.cross(V[1] - V[0], V[2] - V[0]) @ nr < 0; m.add(V, k, [[0, 2, 1], [0, 3, 2]] if f else [[0, 1, 2], [0, 2, 3]])
    for i in range(n):
        h1 = z0 + (i + 1) * st; h0 = h1 - st; X = lambda a, h: np.array([*a, h]); quad(X(r[i], h1), X(l[i], h1), X(l[i + 1], h1), X(r[i + 1], h1), np.array([0, 0, 1.]), c); quad(X(r[i], h0 - .05), X(l[i], h0 - .05), X(l[i], h1), X(r[i], h1), np.array([*-e[i], 0]), "curb")
        for a, sg in ((l, 1), (r, -1)): quad(X(a[i], h0 - .9), X(a[i + 1], h0 - .9), X(a[i + 1], h1), X(a[i], h1), np.array([*v[i] * sg, 0]), "curb")
def climb(m, r):
    """a flight of steps from a footbridge down to the ground: treads, solid sides, the slanting underside, railings"""
    c = r["xyz"]; c = c[::-1] if c[-1, 2] < c[0, 2] else c; L = shapely.linestrings(c[:, :2]); up = float(c[-1, 2] - c[0, 2]); n = max(1, round(up / .16)); w = r["w"] / 2; z0 = float(c[0, 2]); s = np.linspace(0, L.length, n + 1)
    p = shapely.get_coordinates(shapely.line_interpolate_point(L, s)); a, b = (shapely.get_coordinates(shapely.line_interpolate_point(L, np.clip(s + d, 0, L.length))) for d in (-.05, .05)); e = b - a; e /= np.hypot(*e.T)[:, None] + 1e-9; v = np.column_stack([-e[:, 1], e[:, 0]]) * w
    stairs(m, (p + v, p - v, e, v, z0, up / n, n), "timber" if r["wood"] else "sidewalk"); zf = lambda x, y: z0 + up * shapely.line_locate_point(L, shapely.points(np.asarray(x, "f8"), np.asarray(y, "f8"))) / L.length
    for q in polys(shapely.buffer(L, w, cap_style="flat", quad_segs=2)): m.poly(q, "deck", lambda x, y: zf(x, y) - .85, True)
    for sd in (-1, 1):
        g = shapely.offset_curve(L, (w - .05) * sd)
        if not g.is_empty:
            for l in lines(g): railing(m, l, zf, "timber" if r["wood"] else "steel")
def paint(m, b, r, zf, inter, lamps):
    """lane lines and edges of one street piece"""
    c = r["xyz"][:, :2]; L = shapely.linestrings(c); n = L.length; w = r["w"]; one = r["one"]; lanes = r["lanes"]; g = (3.05, 9.0) if r["k"] < 5 else (4.0, 12.0)
    if n < 6: return
    if r["k"] >= 1:
        use = w - r["p"] * 2.05; lo = -w / 2 + (2.05 if r["p"] == 2 or r["p"] and one else 0); a0, a1 = 7 if inter else 1, n - (7 if inter else 1)
        for q in range(1, lanes):
            o = lo + use * q / lanes; mid = not one and q == lanes // 2; 
            if mid and r["k"] >= 2: ps, ds = along(c, 5.0, a0, a1 - 5); ln = 5.05
            else: ps, ds = along(c, sum(g) / (1 if r["k"] >= 2 else 1.4), a0, a1 - g[0]); ln = g[0]
            for p, d in zip(ps, ds): nn = np.array([-d[1], d[0]]); ribbon(m, p + nn * o, d, nn, ln, .13, "white", zf)
        if r["k"] >= 5:
            for o in (-w / 2 + .55, w / 2 - .55): 
                ps, ds = along(c, 6, 0, n)
                for p, d in zip(ps, ds): nn = np.array([-d[1], d[0]]); ribbon(m, p + nn * o, d, nn, min(6.05, 6.05), .16, "yellow" if o < 0 and one else "white", zf)
def medians(main, road):
    """the strips between the two carriageways of a street: narrow, long, with one-way streets in opposite directions on both sides"""
    R, G = S["R"], S["street"][1]; one = [k for k in main if R[k]["one"] and R[k]["k"] >= 2]
    if len(one) < 2: return shapely.Polygon()
    t = STRtree(G[one]); gap = safe(shapely.difference, road, shapely.union_all([S["cap"][k] for k in main])); out = []
    for p in polys(shapely.buffer(shapely.buffer(gap, -.45, quad_segs=2), .4, quad_segs=2)):
        if p.area < 14 or p.length < 24 or p.length ** 2 / 4 / p.area < 4: continue   # length over width
        q = shapely.get_coordinates(p.representative_point())[0]; d = []
        for k in t.query(shapely.Point(q), predicate="dwithin", distance=16):
            g = G[one[k]]; a = g.project(shapely.Point(q)); u, v = shapely.get_coordinates(shapely.line_interpolate_point(g, [max(a - 2, 0), min(a + 2, g.length)])); n = np.hypot(*(v - u)) + 1e-9; s = np.sign((v[0] - u[0]) * (q[1] - u[1]) - (v[1] - u[1]) * (q[0] - u[0])); d.append((*(v - u) / n, s))
        if any(a[0] * c[0] + a[1] * c[1] < -.8 and a[2] == c[2] for i, a in enumerate(d) for c in d[:i]): out.append(p)   # it lies on the same hand of both: between them
    return shapely.union_all(out)
def kerbpaint(m, l, road, key, up):
    """the colours of Israeli kerbs, one metre each: red and white where nobody may stop (12 m beside junctions and crossings, streets without parking), red and yellow at bus stops, blue and white where parking is paid"""
    c = shapely.get_coordinates(l); s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; L = s[-1]; n = max(1, round(L)); w = L / n
    if L < 2: return
    d = np.unique(np.r_[s, np.arange(n + 1) * w].round(3)); d = d[np.r_[True, np.diff(d) > .02]]; turn = np.abs(s[np.searchsorted(s, d).clip(1, len(s) - 1) - [[0], [1]]] - d).min(0) < .03; P = np.column_stack([np.interp(d, s, c[:, k]) for k in (0, 1)]); q = (P[1:] + P[:-1]) / 2; e = np.diff(P, axis=0); e /= np.hypot(*e.T)[:, None] + 1e-9; v = np.column_stack([-e[:, 1], e[:, 0]])
    v[shapely.contains_xy(road, *(q + v * .1).T)] *= -1; T, K = S["kstreet"]; a, dist = T.query_nearest(shapely.points(q), max_distance=16, return_distance=True, all_matches=False); st = np.full(len(q), -1); st[a[0]] = K[a[1]]; far = np.full(len(q), 99.); far[a[0]] = dist; kind = np.zeros(len(q), int)   # 1 red, 2 blue, 3 yellow
    R, G = S["R"], S["street"][1]; jd, ji = S["junc"].query(q); cd = S["zebra"].query(q)[0]; stops = S["busstop"]; near_ = stops.query_ball_point(q, 11)
    town, core = (shapely.contains_xy(g, *q.T) for g in S["ktown"])
    for k in np.unique(st):
        if k < 0: continue
        r = R[k]; I = np.flatnonzero((st == k) & town & (far < r["w"] / 2 + 2.5))
        if not len(I): continue
        g = G[k]; t = g.project(shapely.points(q[I])); A, B = (shapely.get_coordinates(shapely.line_interpolate_point(g, np.clip(t + o, 0, g.length))) for o in (-.5, .5)); D = B - A; hand = lambda x: np.sign(D[:, 0] * (x[:, 1] - A[:, 1]) - D[:, 1] * (x[:, 0] - A[:, 0])); side = hand(q[I])
        park = np.full(len(I), True) if r["p"] == 2 else (side == (-1 if r["one"] else 1)) if r["p"] else np.full(len(I), False); kd = np.where(park, np.where(core[I], 2, 0), 1 if r["k"] >= 3 else 0); kd[(jd[I] < 12 + S["jw"][ji[I]]) | (cd[I] < 12 + r["w"] / 2)] = 1
        for z, i in enumerate(I):
            if near_[i] and any(hand(np.repeat(stops.data[[b]], len(I), 0))[z] == side[z] for b in near_[i]): kd[z] = 3
        kind[I] = kd
    cut = np.flatnonzero(np.r_[True, (kind[1:] != kind[:-1]) | turn[1:-1] | (np.floor(d[1:-1] / 4) != np.floor(d[:-2] / 4)), True]); i0, i1 = cut[:-1], cut[1:]; I = np.flatnonzero(kind[i0] > 0); i0, i1 = i0[I], i1[I]; N = len(I)
    if not N: return
    # one long piece per straight bit: the class carries 100 + 8000 x colour + decimetres along the kerb, the page paints the stripes
    V = v[i0] * .012; A, B = P[i0] - V, P[i1] - V; W = v[i0] * .16; X = [A, B, A, B, A + W, B + W]; H = [Z(*A.T), Z(*B.T), *(up(*x.T) + .015 for x in X[2:])]; o = np.floor(d[i0] / 700) * 700; C = [(100 + (kind[i0] - 1) * 8000 + (d[x] - o) * 10).round() for x in (i0, i1)]
    b = np.arange(N); m.add(np.concatenate([np.column_stack([x, h]) for x, h in zip(X, H)]), np.concatenate(C * 3), np.concatenate([np.column_stack([x, y, z]) for x, y, z in ((b, b + N, b + 2 * N), (b + N, b + 3 * N, b + 2 * N), (b + 2 * N, b + 3 * N, b + 4 * N), (b + 3 * N, b + 5 * N, b + 4 * N))]))
def kerbdata(R, G, P):
    """what the paint of the kerbs depends on: junctions, crossings, bus stops, the towns"""
    from osm import cities; K = np.array([k for k, r in enumerate(R) if 1 <= r["k"] <= 4 and not r["br"]]); deg, wid = collections.Counter(), collections.defaultdict(float)
    for r in R:
        if r["k"] < 1 or r["br"]: continue
        c = [tuple(x) for x in r["xyz"][:, :2].round(1).tolist()]
        for n, x in enumerate(c): deg[x] += 1 if n in (0, len(c) - 1) else 2; wid[x] = max(wid[x], r["w"] / 2)
    J = [x for x, n in deg.items() if n > 2]; C = cities(); poly = {k: shapely.make_valid(C[k]) for k in CITY.values()}; town = shapely.union_all(list(poly.values())); core = safe(shapely.intersection, poly[HOME], shapely.box(-9000, -4500, 3200, 4500)); [shapely.prepare(g) for g in (town, core)]
    S.update(kstreet=(STRtree(G[K]), K), junc=cKDTree(np.array(J)), jw=np.array([wid[x] for x in J]), zebra=cKDTree(np.array([c[:2] for v in S["cross"].values() for c in v])), busstop=cKDTree(shapely.get_coordinates(P.g[P.sel(lambda t: t.get("highway") == "bus_stop")])[:, :2]), ktown=(town, core)); print("junctions for the kerbs", len(J), "bus stops", S["busstop"].n)
def tile(key):
    i, j = key; b = (i * TS, j * TS, (i + 1) * TS, (j + 1) * TS); box = shapely.box(*b); wide = shapely.box(b[0] - 24, b[1] - 24, b[2] + 24, b[3] + 24); m = Mesh(); own = lambda x, y: b[0] <= x < b[2] and b[1] <= y < b[3]
    B = S["bt"].get(key, np.zeros(0, int)); land = safe(shapely.difference, box, clip("sea", box)); shoal = safe(shapely.intersection, clip("shoal", box), safe(shapely.difference, box, land))
    if land.area < 40 and not len(B) and shoal.area < 40 and not len(near("deck", box)) and clip("break", box).area < 40: return None
    X, Y = np.meshgrid(b[0] + np.arange(0, TS, CELL), b[1] + np.arange(0, TS, CELL)); cells = shapely.box(X.ravel(), Y.ravel(), X.ravel() + CELL, Y.ravel() + CELL); tree = STRtree(cells); up = lambda x, y: Z(x, y) + .13
    R = S["R"]; ri = near("street", wide); ri = [k for k in ri if not R[k]["br"]]; cap = lambda k: S["cap"][k]
    main = [k for k in ri if R[k]["k"] >= 1]; way_ = clip("turns", box.buffer(12)); road = shapely.union_all([*(cap(k) for k in main), way_]) if main else shapely.Polygon(); road = road.buffer(4.5, quad_segs=6).buffer(-4.5, quad_segs=6).simplify(.02) if main else road; walk = road.buffer(3.0, quad_segs=3) if main else road
    med = safe(shapely.difference, medians(main, road), way_) if main else shapely.Polygon(); road = safe(shapely.difference, road, med)
    road = safe(shapely.intersection, road, land); left = safe(shapely.difference, land, road); lakes = shapely.segmentize(safe(shapely.intersection, clip("lake", box), left), 2.); left = safe(shapely.difference, safe(shapely.difference, left, lakes), clip("flight", box))   # no ground inside a flight of steps
    serv = [k for k in ri if R[k]["k"] == 0]; rail = [k for k in ri if R[k]["rail"]]; bed = lambda K, o: shapely.union_all([shapely.buffer(S["street"][1][k], 2.5, cap_style="flat", quad_segs=2) for k in K]).buffer(o, quad_segs=2).buffer(-o, quad_segs=2) if K else shapely.Polygon(); trams = bed([k for k in rail if R[k]["tram"]], 2.2); parts = [("ballast", bed([k for k in rail if not R[k]["tram"]], 1.6)), ("sidewalk", trams), ("service", shapely.union_all([cap(k) for k in serv]) if serv else None)]
    ways = {k: clip(k, box) for k in ("cycle", "path", "walkway")}; jaffa = clip("jaffa", box)   # Old Jaffa is paved in sandstone from wall to wall
    if not jaffa.is_empty: parts.insert(0, ("granite", shapely.union_all([safe(shapely.intersection, x, jaffa) for x in [ways["path"], ways["walkway"], clip("plaza", box), clip("yard", box), walk, *[cap(k) for k in serv]]]).difference(shapely.union_all([clip("grass", box), clip("bed", box), clip("pool", box)]))))
    parts.insert(0, ("timber", clip("timber", box))); parts.insert(0, ("slabs", clip("paving", box)))
    tay = clip("tayelet", box)
    if not tay.is_empty: parts.insert(0, ("esplanade", safe(shapely.difference, tay, shapely.union_all([clip(k, box) for k in ("grass", "bed", "pool", "timber", "parking")] + [ways["cycle"]]))))
    foot = clip("beachpath", box)
    if not foot.is_empty: parts.insert(0, ("plaza", foot))
    near_ = shapely.dwithin(cells, road, 2.5) if not road.is_empty else np.zeros(len(cells), bool); near_ |= shapely.dwithin(cells, lakes, 9) if not lakes.is_empty else False; near_ |= shapely.dwithin(cells, jerusalem.cuts()["edge"], 12) if JLM else False   # beside bridges and cuttings the ground bends more than an 8 m piece can follow: 4 m pieces there, 2 m where even that is not enough
    if near_.any():
        q = np.flatnonzero(near_); u = np.arange(5) / 4; U, V_ = np.meshgrid(u, u); x0, y0 = X.ravel()[q], Y.ravel()[q]; h = Z((x0[:, None] + U.ravel() * CELL).ravel(), (y0[:, None] + V_.ravel() * CELL).ravel()).reshape(len(q), 5, 5); flat = h[:, :1, :1] * ((1 - U) * (1 - V_)) + h[:, :1, 4:] * (U * (1 - V_)) + h[:, 4:, :1] * ((1 - U) * V_) + h[:, 4:, 4:] * (U * V_); dev = np.abs(h - flat).max((1, 2)); new = []
        for n, k in ((2, q[(dev > .12) & (dev <= .45)]), (4, q[dev > .45])): a, c = (np.repeat(v.ravel()[k], n * n) + np.tile(o, len(k)) * CELL / n for v, o in ((X, np.tile(np.arange(n), n)), (Y, np.repeat(np.arange(n), n)))); new.append(shapely.box(a, c, a + CELL / n, c + CELL / n))
        if (dev > .12).any(): cells = np.concatenate([np.delete(cells, q[dev > .12]), *new]); tree = STRtree(cells)
    if JLM and (q := np.flatnonzero(shapely.dwithin(cells, jerusalem.cuts()["edge"], 8))).size:
        P = list(cells[q])
        for g in jerusalem.cuts()["r"]: P = [r for p in P for w in (shapely.intersection(p, g), shapely.difference(p, g)) for r in polys(w) if r.area > .002] if shapely.intersects(g.boundary, box) else P
        cells = np.concatenate([np.delete(cells, q), np.array(P, object)]); tree = STRtree(cells)
    if not med.is_empty: parts.insert(0, ("grass", safe(shapely.intersection, safe(shapely.difference, med.buffer(-.35), trams), S["green"])))
    if not med.is_empty: parts.insert(1, ("sidewalk", safe(shapely.difference, safe(shapely.intersection, med, box), shapely.union_all([clip("grass", box), clip("bed", box), *[g for n, g in parts if n == "ballast" and g is not None]]))))
    rl = next(g for n, g in parts if n == "ballast")
    if not rl.is_empty and main: tram = safe(shapely.intersection, rl, road)   # trams run in the street: no ballast there
    parts += [("cycle", ways["cycle"]), ("path", ways["path"]), ("sidewalk", ways["walkway"])] + [(k, clip(k, box)) for k in ("pool", "track", "rubber", "court", "plaza", "rock", "bed", "sand", "scrub")]; parts += [("sidewalk", walk), ("service", clip("parking", box)), ("sidewalk", clip("market", box)), ("grass", clip("grass", box)), ("dirt", clip("dirt", box)), ("yard", clip("yard", box)), ("field", box)]
    drape(m, road, "road", Z, cells, tree); low = lambda x, y: Z(x, y) + .02
    parts.insert(next(i for i, q in enumerate(parts) if q[0] == "pool"), ("curb", clip("rim", box))); parts.insert(next(i for i, q in enumerate(parts) if q[0] == "pool") + 1, ("poolside", safe(shapely.intersection, clip("poolside", box), clip("swim", wide).buffer(1.6, join_style="mitre")))); parts.insert(next(i for i, q in enumerate(parts) if q[0] == "yard"), ("poolside", clip("poolside", box)))
    swim = clip("swim", box); ln = clip("lane", box)
    for k, g in parts:
        if g is None or g.is_empty: continue
        g = safe(shapely.intersection, g, left); left = safe(shapely.difference, left, g)
        if k == "pool" and not swim.is_empty:   # a hand below the rim, walls down to it
            s = safe(shapely.intersection, g, swim); g = safe(shapely.difference, g, swim); wl = lambda x, y: Z(x, y) + .01; drape(m, safe(shapely.difference, s, ln), "pool", wl, cells, tree); drape(m, safe(shapely.intersection, s, ln), "lane", wl, cells, tree)
            for p in polys(s):
                for r in (p.exterior, *p.interiors):
                    for l in lines(shapely.intersection(shapely.LineString(r.coords[::-1] if r.is_ccw else r.coords), box.buffer(-.01))):
                        if l.length > .05: m.strip(l, "curb", wl, up)
        drape(m, g, k, up, cells, tree)
    drape(m, shoal, "seabed", Z, cells, tree)
    for p in polys(clip("break", box)): boulders(m, p, b)
    inner = box.buffer(-.01)
    for p in polys(road):
        for r in (p.exterior, *p.interiors):
            r = shapely.LineString(r.coords[::-1]) if r.is_ccw else shapely.LineString(r.coords)
            for l in lines(shapely.intersection(r, inner)):
                if l.length > .05: m.strip(l, "curb", Z, up); kerbpaint(m, l, road, key, up)
    beach = clip("beach", wide).buffer(3)
    for p in polys(land):
        for r in (p.exterior, *p.interiors):
            r = shapely.LineString(r.coords if r.is_ccw else r.coords[::-1])
            for l in lines(shapely.difference(shapely.intersection(r, inner), beach)):
                if l.length > .05: m.strip(l, "masonry" if JLM else "bulkhead", (lambda x, y: Wl(x, y) - 1.2) if JLM else lambda x, y: np.full(len(x), -4.0), up)
    for f in S["steps"].get(key, []): stairs(m, f, "granite" if not jaffa.is_empty and shapely.intersects_xy(jaffa, *f[0][0]) else "sidewalk")
    drape(m, lakes, "lake", Wl, cells, tree)
    for p in polys(lakes):
        for r in (p.exterior, *p.interiors):
            r = shapely.LineString(r.coords[::-1]) if r.is_ccw else shapely.LineString(r.coords)
            for l in lines(shapely.intersection(r, inner)):
                if l.length > .05: m.strip(l, "curb" if JLM else "dirt", lambda x, y: Wl(x, y) - .3, up)
            planks = ways_timber(box)
            if not planks.is_empty:   # a boardwalk along the water has a timber fence on that side
                for l in lines(shapely.intersection(shapely.intersection(r, inner), planks.buffer(.7))):
                    if l.length > 3: railing(m, l, up, "timber")
    posts, lamps, sig = [], [], []
    def offroad(g, h):   # a boardwalk or pier stops where a street crosses at its height
        q = safe(shapely.intersection, g, road) if not road.is_empty else road
        if q.is_empty: return [g]
        c = q.representative_point(); return polys(safe(shapely.difference, g, road)) if h - float(Z(c.x, c.y)) < 1 else [g]
    for g, (c, h) in [(g, S["slabs"][k][:2]) for k in near("slab", box) for g in offroad(S["slab"][1][k], S["slabs"][k][1])]:   # piers and boardwalks over the water: flat, on piles, whatever the sea floor does below
        top = lambda x, y: np.maximum(np.full(len(x), h), Z(x, y) + .16); q = shapely.intersection(g, box); drape(m, q, c, top, cells, tree)
        for p in polys(q): m.poly(p, "under", lambda x, y: top(x, y) - .45, True)
        for r in (g.exterior, *g.interiors):
            r = shapely.LineString(r.coords if r.is_ccw else r.coords[::-1])
            for l in lines(shapely.intersection(r, inner)):
                if l.length > .05: m.strip(l, "deckedge", lambda x, y: top(x, y) - .45, top)
        for x, y in shapely.get_coordinates(shapely.line_interpolate_point(shapely.boundary(g.buffer(-.35)), np.arange(2, g.length, 6.0))) if g.area > 20 and not g.buffer(-.35).is_empty else []:
            if own(x, y) and h - float(Z([x], [y])[0]) > .8: m.strip(shapely.Point(x, y).buffer(.16, quad_segs=2).exterior, "deckedge", lambda x, y: np.full(len(x), -4.0), lambda x, y: np.full(len(x), h - .4))
    for k in near("deck", box):   # bridges: a slab, its edge, parapets, and columns where they do not stand on a street
        r = R[k]
        if r["wood"] and shapely.intersects(S["boardwalk"], S["street"][1][k]) and shapely.intersection(S["boardwalk"], S["street"][1][k]).length > .6 * S["street"][1][k].length: continue
        if r["stair"]:
            p = S["street"][1][k].interpolate(.5, normalized=True)
            if own(p.x, p.y) and abs(r["xyz"][0][2] - r["xyz"][-1][2]) > .3: climb(m, r)
            if abs(r["xyz"][0][2] - r["xyz"][-1][2]) > .3: continue
        zd = deckz(r); L = S["street"][1][k]; w = r["w"] / 2 + (.75 if r["id"] in bridges.AYALON and r["rail"] else .5 if not r["foot"] else .1); g = shapely.intersection(shapely.buffer(L, w, cap_style="flat", quad_segs=3), box); gone = shapely.Polygon()
        if r["foot"]:   # it ends beside the carriageway, on a car bridge as on the ground
            for o in near("deck", g):
                x = shapely.intersection(L, S["deck"][1][o]) if R[o]["k"] >= 0 and not R[o]["foot"] else None
                if x is None or x.is_empty: continue
                c = x.representative_point(); dz = float(zd([c.x], [c.y])[0]) - float(deckz(R[o])([c.x], [c.y])[0])
                if -.6 < dz < 1.6: gone = gone.union(shapely.buffer(S["street"][1][o], R[o]["w"] / 2 + .2, cap_style="flat"))
            for c in (r["xyz"][0], r["xyz"][-1]):
                if c[2] - float(Z(c[0], c[1])) < 1 and not road.is_empty: gone = gone.union(shapely.Point(c[:2]).buffer(5).intersection(road))
            g = safe(shapely.difference, g, gone)
        drape(m, g, "sidewalk" if r["tram"] else "ballast" if r["rail"] else "timber" if r["wood"] else "path" if r["foot"] else "road", lambda x, y: np.maximum(zd(x, y), Z(x, y) + .03), cells, tree); own_rail = r["foot"] and r["name"][0] in ("גשר ווקופ", "גשר התערוכה"); th = .25 if own_rail else .42 if r["id"] in bridges.GIRDERS else .5 if r["foot"] else 1.3   # these two are modelled by hand (src/seafront.js)
        for q, c in S["joint"].get(k, ()): q = shapely.difference(shapely.intersection(q, box), g); zj = deckz(dict(xyz=c)); drape(m, q, "ballast" if r["rail"] else "road", lambda x, y: np.maximum(zj(x, y), Z(x, y) + .03), cells, tree) if not q.is_empty else None
        n = max(1, round(L.length / 8))   # the underside in short pieces: one long polygon would cut straight through an arched deck
        for u in range(n):
            q = shapely.ops.substring(L, u / n, (u + 1) / n, normalized=True).buffer(w, cap_style="flat", quad_segs=3)
            if q.intersects(g):
                for p in polys(q.intersection(g)): m.poly(p, "deck", lambda x, y: zd(x, y) - th, True)
        fill = r["id"] in bridges.AYALON and g.intersects(bridges.FILL)
        if fill:   # stone walls down to the ground at both ends of the open spans
            for l in lines(shapely.intersection(shapely.boundary(bridges.FILL), g)): m.strip(l, "masonry", lambda x, y: Z(x, y) - .6, lambda x, y: zd(x, y) - th + .05)
        for sd in (-1, 1):
            e = shapely.offset_curve(L, w * sd); e = shapely.reverse(e) if sd > 0 else e   # outward is to the right
            for l in lines(shapely.difference(shapely.intersection(e, inner), gone)) if not e.is_empty else []:
                if l.length < .3: continue
                mid = l.interpolate(.5, normalized=True)
                other = [q for q in near("deck", mid.buffer(.6)) if q != k and shapely.buffer(S["street"][1][q], R[q]["w"] / 2 + .3).distance(mid) < .2 and abs(float(deckz(R[q])([mid.x], [mid.y])[0]) - float(zd([mid.x], [mid.y])[0])) < 1.5]
                hi = 0 if other or own_rail else .2 if r["id"] in bridges.OPEN else .08 if r["foot"] else .85; m.strip(l, "timber" if r["wood"] else "deck", lambda x, y: zd(x, y) - th, lambda x, y: zd(x, y) + hi)
                if r["foot"] and not other and not own_rail: railing(m, l, zd, "timber" if r["wood"] else "steel")
                if fill and not other:
                    for q in lines(shapely.intersection(l, bridges.FILL)): m.strip(q, "masonry", lambda x, y: Z(x, y) - .6, lambda x, y: np.maximum(zd(x, y) - th + .02, Z(x, y) - .6))
                if hi: m.strip(shapely.reverse(l), "deck", zd, lambda x, y: zd(x, y) + hi)
        for p, d in zip(*along(r["xyz"], 24, 12, L.length - 5)) if L.length > 20 and r["id"] not in bridges.OPEN and r["id"] not in bridges.GIRDERS else []:
            if not own(*p) or r["id"] in bridges.AYALON and shapely.contains_xy(bridges.FILL, *p): continue
            z1, z0 = float(zd([p[0]], [p[1]])[0]) - th, float(Z(p[0], p[1]))
            if z1 - z0 < 2.5: continue
            nn = np.array([-d[1], d[0]])
            for o in ([0] if w < 5 else [-w * .55, w * .55]):
                q = p + nn * o
                if road.distance(shapely.Point(q)) < .8 or any(shapely.Point(q).distance(S["street"][1][x]) < 2.6 for x in rail): continue
                s = .35 if r["foot"] else .6; c = np.array([q + d * s * u + nn * s * v for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]); m.strip(shapely.LineString(c[::-1] if shapely.is_ccw(shapely.linearrings(c)) is False else c), "deck", lambda x, y: np.full(len(x), z0 - .5), lambda x, y: np.full(len(x), z1))
    D = [k for k in near("deck", box) if R[k]["id"] in bridges.AYALON]
    if D and box.intersects(bridges.FILL):   # earth between the decks that lie side by side there
        G = shapely.union_all([shapely.buffer(S["street"][1][k], R[k]["w"] / 2 + (.75 if R[k]["rail"] else .5), cap_style="flat") for k in range(len(R)) if R[k]["id"] in bridges.AYALON]); q = shapely.intersection(shapely.difference(G.buffer(6).buffer(-6), G), bridges.FILL).buffer(.05)
        def soil(x, y): P = shapely.points(np.asarray(x, "f8"), np.asarray(y, "f8")); K = [k for k in range(len(R)) if R[k]["id"] in bridges.AYALON]; d = np.array([shapely.distance(S["street"][1][k], P) - R[k]["w"] / 2 for k in K]); h = np.array([deckz(R[k])(x, y) for k in K]); w = 1 / np.maximum(d, .3) ** 2; return np.maximum((h * w).sum(0) / w.sum(0) - .35, Z(x, y) + .05)
        drape(m, shapely.intersection(q, box), "field", soil, cells, tree)
    for k in near("street", box):   # the tracks: two rails, and sleepers where they do not run in a street
        r = R[k]
        if not r["rail"]: continue
        L = S["street"][1][k]; zf = deckz(r) if r["br"] else Z; top = lambda x, y, f=zf, h=(.03 if r["br"] else .13): f(x, y) + h
        l0 = shapely.intersection(L, inner); paved = shapely.Polygon() if r["br"] or road.is_empty else road.buffer(.4)   # in the asphalt, along a street or across it, the rails lie flush with it
        for l, flush in [(l, 1) for l in lines(shapely.intersection(l0, paved))] + [(l, 2 * r["tram"]) for l in lines(shapely.difference(l0, paved))]:   # 2: a tram between pavers
            if l.length < .5: continue
            c = shapely.get_coordinates(l); h = (lambda x, y: Z(x, y) + .02) if flush == 1 else (lambda x, y: top(x, y) + .02) if flush else (lambda x, y: top(x, y) + .17)
            for o in (-.75, .75):
                q = shapely.get_coordinates(shapely.offset_curve(l, o, quad_segs=2))
                for a, e in zip(q[:-1], q[1:]):
                    d = e - a; n = float(np.hypot(*d))
                    if n > .05:
                        d = d / n; ribbon(m, a, d, np.array([-d[1], d[0]]), n + .03, .09, "steel", h, 0)
                        if flush: ribbon(m, a, d, np.array([-d[1], d[0]]), n + .03, .19, "under", h, -.009)   # the dark groove and joint beside a rail in the paving
            if not flush:
                for p, d in zip(*along(c, .75, .3, l.length)): nn = np.array([-d[1], d[0]]); ribbon(m, p - d * .13, d, nn, .26, 2.5, "sleeper", top, .05)
    for k in near("street", box):   # paint
        r = R[k]; L = S["street"][1][k]; mid = L.interpolate(.5, normalized=True)
        if r["k"] < 0 or not own(mid.x, mid.y): continue
        zf = deckz(r) if r["br"] else Z; zz = (lambda x, y, f=zf: np.maximum(f(x, y), Z(x, y) + .03)) if r["br"] else Z; paint(m, b, r, zz, True, lamps)
    for x, y, d0, d1, w in S["cross"].get(key, ()):   # zebra crossings where they are mapped
        d = np.array([d0, d1]); n = np.array([-d1, d0]); k = max(3, int((w - .5) / 1.0)); wd = 3.4
        for f in np.arange(k) - (k - 1) / 2: ribbon(m, np.array([x, y]) - d * wd / 2 + n * f * 1.0, d, n, wd, .5, "white", Z, .025)
    for k in near("courtl", box):   # the lines of the sports pitches, every line in pieces of 2 m that lie on the ground
        q, w = S["courtw"][k]; n = len(q) - 1; d = np.diff(q, axis=0); l = np.hypot(*d.T)
        for a, e, s in zip(q[:-1], d, l):
            if s < .01: continue
            e = e / s; f = np.linspace(0, s, max(1, math.ceil(s / 2)) + 1); mid = a + np.outer((f[:-1] + f[1:]) / 2, e); on = (mid[:, 0] >= b[0]) & (mid[:, 0] < b[2]) & (mid[:, 1] >= b[1]) & (mid[:, 1] < b[3])
            for t in np.flatnonzero(on): ribbon(m, a + e * (f[t] - w / 2 * (t == 0)), e, np.array([-e[1], e[0]]), f[t + 1] - f[t] + w / 2 * ((t == 0) + (t == len(f) - 2)), w, "white", up, .035)
    V, C, I = m.out(); lane_ = safe(shapely.difference, shapely.union_all([cap(k) for k in serv]), road) if serv else shapely.Polygon()
    def lift(a, w): a = np.asarray(a, "f8").reshape(-1, w); return np.column_stack([a[:, :2], up(a[:, 0], a[:, 1]) if len(a) else np.zeros(0), a[:, 2:]])
    def mine(k, w):
        Q = S[k]; q = Q[(Q[:, 0] >= b[0]) & (Q[:, 0] < b[2]) & (Q[:, 1] >= b[1]) & (Q[:, 1] < b[3])]
        for g, far in ((lane_, 2.6), (shapely.union_all(list(ways.values())), 3.5), (road, 9 if k == "lamps" else 3.5)): q = kerb(q, g, box, far) if len(q) and not g.is_empty and (k != "benches" or g is road) else q
        if len(q) and not lane_.is_empty: q = q[~shapely.contains_xy(lane_.buffer(-.1), q[:, 0], q[:, 1])]   # out of one way and into the other: gone
        return q[np.sort(np.unique((q[:, :2] / .4).round(), axis=0, return_index=True)[1])] if len(q) else q
    np.savez(WORK / "tiles" / f"{i}_{j}.npz", gV=V, gC=C, gI=I, sea=shore_things(b), bench=lift(mine("benches", 3), 3), trees=lift(mine("trees", 5), 5), lamps=on_deck(lift(mine("lamps", 4), 4), box), b=B); return key, len(V), len(I)
def shore_things(b):
    q = np.concatenate([S["things"], np.column_stack([S["courtt"], np.full(len(S["courtt"]), np.nan)])]); q = q[(q[:, 1] >= b[0]) & (q[:, 1] < b[2]) & (q[:, 2] >= b[1]) & (q[:, 2] < b[3])]; z = np.where(np.isfinite(q[:, 5]), q[:, 5], Z(q[:, 1], q[:, 2]) + .13 if len(q) else 0); return np.column_stack([q[:, :3], z, q[:, 3:5]])   # kind, x, y, height, direction, scale
def kerb(q, road, box, far=3.5):
    """what stands on the asphalt by less than 3 m belongs just behind the kerb; anything further in is dropped"""
    on = shapely.contains_xy(road.buffer(.35), q[:, 0], q[:, 1])
    if not on.any(): return q
    q = q.copy(); keep = ~on; e = shapely.intersection(road.buffer(.5).boundary, box.buffer(-.6));
    if e.is_empty: return q[keep]
    n = shapely.get_coordinates(shapely.shortest_line(shapely.points(q[on, :2]), e)).reshape(-1, 2, 2)[:, 1]
    d = np.hypot(*(n - q[on, :2]).T); q[on, :2] = n; keep[on] = d < far; return q[keep]
def boulders(m, p, b):
    """breakwaters: a mound of rock, crest about 2 m over the sea"""
    from scipy.spatial import Delaunay
    e = p.boundary; x0, y0, x1, y1 = p.bounds; s = 1.6; X, Y = np.meshgrid(np.arange(np.floor(x0 / s) * s, x1, s), np.arange(np.floor(y0 / s) * s, y1, s)); q = np.column_stack([X.ravel(), Y.ravel()]); h = np.abs(np.sin(q[:, 0] * 12.9898 + q[:, 1] * 78.233) * 43758.5453) % 1; q = q + np.column_stack([h - .5, h * 7 % 1 - .5]) * s * .7; k = shapely.contains_xy(p, q[:, 0], q[:, 1]); q = np.concatenate([q[k], shapely.get_coordinates(shapely.segmentize(e, 2))]); q = np.unique(q.round(2), axis=0)
    if len(q) < 4: return
    t = Delaunay(q).simplices; t = t[shapely.contains_xy(p.buffer(.05), *q[t].mean(1).T)]; a = q[t]; cr = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0]); t = t[np.abs(cr) > 1e-3]; cr = cr[np.abs(cr) > 1e-3]; t[cr < 0] = t[cr < 0][:, ::-1]
    d = shapely.distance(S["breakall"], shapely.points(q)); h = np.abs(np.sin(q[:, 0] * 41.3 + q[:, 1] * 17.9) * 4375.5) % 1; m.add(np.column_stack([q, np.minimum(d * .62, 2.6) + SEA - .9 + h * .85]), "riprap", t)
SPECIES = [("פיקוס", 1), ("תמר", 5), ("וושינגטוניה", 6), ("קוקוס", 5), ("דקל", 5), ("זית", 2), ("ברוש", 4), ("אורן", 7), ("סיסם", 0), ("צאלון", 3), ("סיגלון", 3), ("מכנף", 3), ("אלביציה", 3), ("ברכיכיטון", 0), ("אקליפטוס", 8), ("קזוארינה", 7), ("הדר", 2), ("שיזף", 0)]   # 0 round shade tree, 1 ficus, 2 small olive, 3 airy flowering, 4 cypress, 5 date palm, 6 tall fan palm, 7 pine, 8 eucalyptus
def planted(Q, zone, solid, rng):
    """Where no city lists its trees the open canopy map finds about half of them. The rest by rule, up to the density measured in the neighbouring city (3,400 per km2):
    rows on the pavements of some streets, then single trees in the yards of the houses"""
    shapely.prepare(zone); have = cKDTree(Q[:, :2]); T, _ = solid; CT = STRtree(S["cap"]); keepout = [S[n] for n in ("court", "pool", "poolside", "lake", "sand", "parking", "track") if n in S]; N = []
    for k, r in enumerate(S["R"]):
        g = S["street"][1][k]
        if r["k"] not in (1, 2, 3) or r["br"] or g.length < 30 or not shapely.contains_xy(zone, *r["xyz"][0, :2]): continue
        toss = np.random.default_rng(int(abs(r["xyz"][[0, -1], :2]).round().sum()))   # its own dice for every street: a change elsewhere moves no tree here
        for s in (1, -1):
            if toss.random() < .45: continue
            p, d = along(r["xyz"], 8.5, 6, g.length - 6); ok = toss.random(len(p)) < .7; N.append((p + np.column_stack([-d[:, 1], d[:, 0]]) * s * (r["w"] / 2 + 1.0))[ok])
    def free(c, wall): c = c[shapely.contains_xy(zone, *c.T)]; P = shapely.points(c); bad = np.zeros(len(c), bool); bad[T.query(P, predicate="dwithin", distance=wall)[0]] = True; bad[CT.query(P, predicate="dwithin", distance=.5)[0]] = True; [bad.__setitem__(t.query(P, predicate="intersects")[0], True) for t, _ in keepout]; bad |= have.query(c)[0] < 4.5; return c[~bad]
    row = free(np.concatenate(N), 1.6) if N else np.zeros((0, 2)); x0, y0, x1, y1 = zone.bounds; q = Q[shapely.contains_xy(zone, Q[:, 0], Q[:, 1])][:, :2]; now = len(q) - len(np.unique(T.query(shapely.points(q), predicate="within")[0])) + len(row); want = max(0, int(3400 * zone.area / 1e6) - now); have = cKDTree(np.concatenate([Q[:, :2], row])); yard, n = [], 0
    while n < want and len(yard) < 30:
        c = np.column_stack([rng.uniform(x0, x1, 200000), rng.uniform(y0, y1, 200000)]); c = c[shapely.contains_xy(zone, *c.T)]; near = np.zeros(len(c), bool); near[T.query(shapely.points(c), predicate="dwithin", distance=11)[0]] = True; c = free(c[near], 2.4)[:want - n]; yard.append(c); n += len(c); have = cKDTree(np.concatenate([Q[:, :2], row, *yard]))
    c = np.concatenate([row, *yard]); kind = np.r_[rng.choice([0, 1, 2, 3], len(row), p=[.35, .25, .15, .25]), rng.choice([0, 1, 2, 3, 5, 6, 8], len(c) - len(row), p=[.42, .10, .20, .12, .06, .05, .05])]; h = np.r_[rng.uniform(5.5, 9.5, len(row)), rng.uniform(4, 9, len(c) - len(row))]; print("trees by rule: along streets", len(row), "in yards", n, "km2", round(zone.area / 1e6, 1)); return np.column_stack([c, h * 3.2, kind, h])
def arid(t): return JLM and (t.get("landuse") in ("forest", "orchard", "cemetery") or t.get("natural") == "wood")   # needles, stones and thistles, not lawn
def trees(solid):
    """x, y, trunk cm, species, height. Municipal survey and canopy outlines in Tel Aviv, mapped trees and canopy peaks elsewhere."""
    P = layer("point"); L = layer("line"); rng = np.random.default_rng(3); Q = []; i = P.sel(lambda t: t.get("natural") == "tree"); c = shapely.get_coordinates(P.g[i]); sp = [5 if (t := P.t[k]).get("leaf_type") == "palm" or "alm" in t.get("species", "") + t.get("genus", "") + t.get("taxon", "") else 1 if "icus" in t.get("genus", "") + t.get("species", "") else 0 for k in i]; ht = [num(P.t[k].get("height"), 0) for k in i]; Q += [(x, y, 0, s, h) for (x, y), s, h in zip(c, sp, ht)]
    for g, t in ((L.g[k], L.t[k]) for k in L.sel(lambda t: t.get("natural") == "tree_row")): n = max(1, int(g.length / 7)); Q += [(p.x, p.y, 0, 5 if t.get("leaf_type") == "palm" else 0, 0) for p in (g.interpolate(v / n, normalized=True) for v in range(n + 1))]
    if MUNI:
        for f in muni_read.features("trees"):
            g = f.get("geometry"); n = f["attributes"].get("tree_name") or ""
            if g and isinstance(g.get("x"), float): Q.append((g["x"] - OX, g["y"] - OY, 0, next((v for k, v in SPECIES if k in n), 0), 0))
    Q = np.array(Q, "f8"); A = [Q]; have = cKDTree(Q[:, :2]); city = cities()[HOME]; city = shapely.union(city, cities()["Ramat Gan"]) if (RAW / "muni/rg_canopies.json").exists() else city
    if MUNI and (RAW / "muni/canopies.json").exists():
        F = [f for n in ("canopies", "rg_canopies") if (RAW / f"muni/{n}.json").exists() for f in muni_read.features(n) if f.get("geometry")]; g = np.array([muni_read.poly(f["geometry"]) for f in F], object); ar = shapely.area(g); c = shapely.get_coordinates(shapely.point_on_surface(g)); r = np.sqrt(ar / np.pi); print("canopies", len(g), "area percentiles", np.percentile(ar, [5, 50, 95, 99.5]).round()); T = cKDTree(c); d, k = T.query(Q[:, :2]); ok = d < np.maximum(r[k], 1.5); Q[ok, 4] = np.clip(1.6 * r[k[ok]] + 3, 3.5, 17); A[0] = Q
        N = []
        for (x, y), q, a in zip(c, g, ar):
            if a < 5: continue
            n = max(1, int(round(a / 55)))   # joined crowns: one trunk for every 55 m2
            if n == 1: N.append((x, y, a)); continue
            x0, y0, x1, y1 = q.bounds; t = 0
            while n and t < 40:
                u = np.column_stack([rng.uniform(x0, x1, n * 3), rng.uniform(y0, y1, n * 3)]); u = u[shapely.contains_xy(q, *u.T)][:n]; N += [(*v, 55.) for v in u]; n -= len(u); t += 1
        N = np.array(N); far = have.query(N[:, :2])[0] > 3.2; N = N[far]; h = np.clip(1.7 * np.sqrt(N[:, 2] / np.pi) + 2.8, 3, 15) * rng.uniform(.85, 1.2, len(N)); kind = rng.choice([0, 1, 2, 3, 4, 5], len(N), p=[.42, .16, .14, .16, .03, .09]); A.append(np.column_stack([N[:, :2], np.zeros(len(N)), kind, h])); print("trees from canopy outlines", len(N))
    import rasterio; from scipy import ndimage as nd
    with rasterio.open(RAW / "canopy.tif") as s: a = s.read(1).astype("f4"); f = s.transform; tr = Transformer.from_crs(s.crs, CRS, always_xy=True)
    s_ = nd.gaussian_filter(a, .8); v = nd.maximum_filter(s_, 5); r, c = np.nonzero((s_ == v) & (s_ > .3))   # calibrated on the municipal canopies: 79 % of these stand at a real tree, but only 29 % of the real trees are found
    x, y = tr.transform(f.c + f.a * (c + .5), f.f + f.e * (r + .5)); q = np.column_stack([np.array(x) - OX, np.array(y) - OY]); h = np.maximum(a[r, c] * 1.1, 4); ok = have.query(q)[0] > 4
    if len(A) > 1: ok &= ~shapely.contains_xy(city, *q.T)
    q, h = q[ok], h[ok]; print("trees from the canopy height map", len(q)); A.append(np.column_stack([q, np.zeros(len(q)), rng.choice([0, 1, 2, 3, 4, 5, 7, 8], len(q), p=[.36, .1, .14, .12, .05, .06, .1, .07]), h])); Q = np.concatenate(A)
    hh = np.array([8.5, 9, 5, 7.5, 10, 9, 15, 12, 15]); k = Q[:, 4] <= 0; Q[k, 4] = hh[Q[k, 3].astype(int)] * rng.uniform(.8, 1.2, k.sum()); pal = np.isin(Q[:, 3], (5, 6)); Q[pal, 4] = np.maximum(Q[pal, 4], np.where(Q[pal, 3] == 6, 11, 6) * rng.uniform(.9, 1.25, pal.sum())); Q[:, 2] = Q[:, 4] * 3.2
    # nobody named the trees of the Yarkon's banks: street photographs show tall eucalyptus there more than anything else, with some palms
    Y = shapely.union_all(L.geo(lambda t: t.get("waterway") == "river" and "ירקון" in t.get("name", ""))); shapely.prepare(Y); k = np.flatnonzero((np.arange(len(Q)) >= len(A[0]) if len(A) > 1 else Q[:, 3] >= 0) & (Q[:, 4] > 5) & np.isin(Q[:, 3], (0, 1, 2, 3)) & shapely.dwithin(Y, shapely.points(Q[:, :2]), 75)); k = k[rng.random(len(k)) < .62]; Q[k, 3] = 8; Q[k, 4] = np.minimum(Q[k, 4] * 1.45, 19); Q[:, 2] = Q[:, 4] * 3.2; print("eucalyptus on the banks of the Yarkon", len(k))
    # boulevards: two rows of trees wherever the canopy map shows leaves over the walk (a peak finder sees one tree in a closed crown of ten)
    c = []
    for l in S["spine"]:
        z = np.asarray(l.coords)[:, :2]
        for o in (-4.4, 4.4): pt, d = along(z, 7.5, 3, l.length - 2); c.append(pt + np.column_stack([-d[:, 1], d[:, 0]]) * o)
    if c:
        c = np.concatenate(c); lon, lat = Transformer.from_crs(CRS, tr.source_crs, always_xy=True).transform(c[:, 0] + OX, c[:, 1] + OY); rr, cc = np.clip(((np.array(lat) - f.f) / f.e).astype(int), 0, a.shape[0] - 1), np.clip(((np.array(lon) - f.c) / f.a).astype(int), 0, a.shape[1] - 1); hc = nd.maximum_filter(a, 3)[rr, cc]; ok = shapely.contains_xy(S["median"], *c.T) & (hc > 2.5) & (cKDTree(Q[:, :2]).query(c)[0] > 5); c, hc = c[ok], hc[ok]; c, hc = c[(u := np.unique((c / 3).round(), axis=0, return_index=True)[1])], hc[u]
        print("trees added along boulevards", len(c)); Q = np.concatenate([Q, np.column_stack([c, np.zeros(len(c)), np.where(rng.random(len(c)) < .75, 1, 3), np.clip(hc * 1.25, 7.5, 14)])])
    m = shapely.contains_xy(S["median"], Q[:, 0], Q[:, 1]) & (np.arange(len(Q)) >= (len(A[0]) if MUNI else 0)) & np.isin(Q[:, 3], (0, 2)) & (Q[:, 4] > 6); Q[m, 3] = 1; Q[:, 2] = Q[:, 4] * 3.2   # big broad crowns nobody named on a boulevard are most often ficus
    c = []; dice = np.random.default_rng(14)   # the coastal scrub: broad evergreen bushes, a step or two apart
    for g in S["scrub"][1]: x0, y0, x1, y1 = g.bounds; X, Y = np.meshgrid(np.arange(x0, x1, 8.5), np.arange(y0, y1, 8.5)); q = np.column_stack([X.ravel(), Y.ravel()]) + dice.uniform(-4, 4, (X.size, 2)); c.append(q[(dice.random(len(q)) < .8) & shapely.contains_xy(shapely.buffer(g, -2), *q.T)])
    c = np.concatenate(c); c = c[(cKDTree(Q[:, :2]).query(c)[0] > 3.5) & (shapely.STRtree(S["street"][1]).query_nearest(shapely.points(c), return_distance=True, all_matches=False)[1] > 7)]; Q = np.concatenate([Q, np.column_stack([c, np.zeros(len(c)), np.full(len(c), 9), dice.uniform(1.9, 4.2, len(c))])]); wild = np.unique(S["scrub"][0].query(shapely.points(Q[:, :2]), predicate="within")[0]); wild = wild[~np.isin(Q[wild, 3], (7, 9))]; Q[wild, 3] = 2; print("bushes of the coastal scrub", len(c))   # no garden trees among them: carobs and other grey-green ones
    zone = detail_area() if len(A) < 3 else shapely.difference(detail_area(), city); Q = np.concatenate([Q, planted(Q, zone, solid, rng)])
    if JLM:   # the hills: Aleppo pine, cypress, olive and a few broad crowns; none of the coast's palms, ficus and jacaranda, or nearly none
        h = Q[:, 4]; wild = Q[:, 3] == 9; palm = (Q[:, 3] == 5) & (np.arange(len(Q)) < len(A[0])); u = rng.random(len(Q)); tall = np.select([u < .55, u < .78, u < .82], [7, 4, 8], 0); small = np.select([u < .38, u < .58, u < .72, u < .75], [2, 7, 4, 3], 0); Q[:, 3] = np.where(wild, 9, np.where(palm, 5, np.where(h > 8, tall, small)))
    T, G = solid; n0 = len(A[0]); i, k = T.query(shapely.points(Q[:n0, :2]), predicate="within"); e = shapely.boundary(G[k]); p = shapely.get_coordinates(shapely.shortest_line(shapely.points(Q[i, :2]), e)).reshape(-1, 2, 2); v = p[:, 1] - p[:, 0]; w = np.hypot(*v.T); ok = (w > .02) & (w < 3); Q[i[ok], :2] = p[ok, 1] + v[ok] / w[ok, None] * .6; print("surveyed trees moved out of walls", ok.sum())   # a survey is a metre or two off: a tree by the house, not in it
    # crowns hang over a bank, trunks do not stand in the water: back to the bank if it is near, else gone
    WT, WG = S["lake"]; i, k = WT.query(shapely.points(Q[:, :2]), predicate="within"); p = shapely.get_coordinates(shapely.shortest_line(shapely.points(Q[i, :2]), shapely.boundary(WG[k]))).reshape(-1, 2, 2); v = p[:, 1] - p[:, 0]; d = np.hypot(*v.T); ok = (d > .02) & (d < 5); Q[i[ok], :2] = p[ok, 1] + v[ok] / d[ok, None] * 1.2; Q = np.delete(Q, np.unique(np.r_[i[~ok], WT.query(shapely.points(Q[:, :2]), predicate="within")[0]]), 0); print("trees in the water: moved to the bank", ok.sum(), "dropped", (~ok).sum())
    hit = np.unique(T.query(shapely.points(Q[:, :2]), predicate="within")[0]); keep = np.ones(len(Q), bool); keep[hit] = False; w = S["street"][1][[k for k, r in enumerate(S["R"]) if r["rail"] and not r["br"]]]; on = np.unique(STRtree(w).query(shapely.points(Q[:, :2]), predicate="dwithin", distance=2.6)[0]); keep[on] = False; print("trees on railway tracks dropped", len(on)); print("trees", keep.sum(), "dropped inside buildings", (~keep).sum()); return Q[keep]
def setup():
    A, L, P = layer("area"), layer("line"), layer("point"); reg = lambda n, g: S.__setitem__(n, (STRtree(g := np.array([q for x in g for q in polys(x)], object)), g)); sel = lambda f: A.geo(f); R = pickle.load(open(WORK / "roads.pkl", "rb")); R = [r for r in R if len(r["xyz"]) > 1]
    for r in R:
        t = r["t"]; r["one"] = t.get("oneway") in ("yes", "1", "-1") or t.get("highway", "").startswith("motorway") or t.get("junction") == "roundabout"; r["lanes"] = max(1, int(num(t.get("lanes"))) or max(1 if r["one"] else 2, round((r["w"] - 2.05 * r["p"]) / 3.4) if r["k"] > 1 else 1)); r["sp"] = int(num(t.get("maxspeed"))) or {6: 90, 5: 80, 4: 50, 3: 50, 2: 50}.get(r["k"], 30); r["name"] = [t.get("name:he") or t.get("name", ""), t.get("name:en", ""), t.get("name:ar", "")]
        if t.get("oneway") == "-1": r["xyz"] = r["xyz"][::-1]
        if r["k"] >= 1: r["lanes"] = 1 if r["w"] < 6 and not r["one"] else __import__("roads").fits(r["lanes"], r["w"], r["p"], r["one"])
        r["wood"] = r["foot"] and t.get("surface") in ("wood", "wooden"); r["tram"] = t.get("railway") == "light_rail"; r["stair"] = r["foot"] and t.get("highway") == "steps"; r["ext"] = bool(r.get("ext")); r.pop("t"); r.pop("g")
    G = np.array([shapely.linestrings(r["xyz"][:, :2]) for r in R], object); S["R"] = R; S["street"] = (STRtree(G), G); S["cap"] = surfaces(R, G); S["joint"] = joints(R, G, S["cap"]); reg("turns", __import__("turns").corridors(R)[1]); D = np.array([shapely.buffer(g, r["w"] / 2 + 1) if r["br"] else shapely.Polygon() for g, r in zip(G, R)], object); S["deck"] = (STRtree(D), D); se = sea(); reg("sea", [se]); beach = sel(lambda t: t.get("natural") in ("beach", "shingle") or t.get("natural") == "sand"); reg("beach", beach); reg("shoal", [shapely.intersection(shapely.union_all(beach).buffer(34), se)])
    lk = lambda t: t.get("natural") == "water" and t.get("water") not in ("wastewater",) or t.get("landuse") == "basin" or t.get("waterway") in ("riverbank", "dock"); reg("lake", sel(lambda t: lk(t) and t.get("amenity") != "fountain")); [reg(k, g) for k, g in zip(("swim", "rim", "poolside", "lane"), pools(A))]; reg("pool", sel(lambda t: t.get("leisure") == "swimming_pool" or t.get("amenity") == "fountain" or t.get("water") == "wastewater")); reg("court", sel(lambda t: t.get("leisure") == "pitch" and t.get("surface") not in ("grass", "artificial_turf") and t.get("sport") != "soccer")); reg("track", sel(lambda t: t.get("leisure") == "track")); reg("rubber", sel(lambda t: t.get("leisure") in ("playground", "fitness_station")))
    # boulevards: a walk down the middle between two carriageways, with no house in between, is paved from kerb to kerb as Rothschild and Chen are
    walks = [k for k in L.sel(lambda t: t.get("highway") in ("footway", "pedestrian", "cycleway", "path") and t.get("footway") not in ("sidewalk", "crossing") and t.get("bridge", "no") == "no" and t.get("tunnel", "no") == "no")]; ck = [k for k, r in enumerate(R) if r["k"] >= 1 and not r["br"]]; cw = np.array([R[k]["w"] / 2 for k in ck]); CT = STRtree(G[ck]); HT = STRtree(np.array(A.geo(lambda t: t.get("building", "no") not in ("no", "roof")), object)); blvd, spine = [], []
    def side(p, n):   # distance to the kerb of a street that runs along on this side, within 17 m
        ray = shapely.linestrings([p, p + n * 26]); best = None
        for k in CT.query(ray, predicate="intersects"):
            g = G[ck[k]]; x = shapely.intersection(ray, g); z = shapely.distance(shapely.Point(p), x); s = g.project(shapely.Point(p + n * z)); u, v = g.interpolate(max(0, s - 2)), g.interpolate(min(g.length, s + 2)); e = np.array([v.x - u.x, v.y - u.y]); e /= np.hypot(*e) + 1e-9
            if abs(e @ n) < .45 and (best is None or z - cw[k] < best): best = z - cw[k]
        return best if best is not None and .8 < best < 17 and not len(HT.query(shapely.linestrings([p, p + n * best]), predicate="intersects")) else None
    for k in walks:
        g = L.g[k]
        if g.length < 14: continue
        n = max(1, int(round(g.length / 7))); c = np.array([[(q := g.interpolate(i / n, normalized=True)).x, q.y] for i in range(n + 1)]); run = []
        for i in range(n):
            m = c[i:i + 2].mean(0); e = c[i + 1] - c[i]; e /= np.hypot(*e) + 1e-9; v = np.array([-e[1], e[0]]); l, r = side(m, v), side(m, -v)
            if l is None or r is None or l + r > 26: continue
            blvd.append(shapely.Polygon([c[i] - e * .6 + v * (l + .3), c[i] - e * .6 - v * (r + .3), c[i + 1] + e * .6 - v * (r + .3), c[i + 1] + e * .6 + v * (l + .3)])); run.append((c[i], c[i + 1], l + r))
        spine += [shapely.linestrings(np.array([a, b])) for a, b, w in run if w > 5]
    blvd = [b for b in polys(shapely.union_all(blvd).buffer(2.5).buffer(-2.5)) if b.area > 350]; sp = shapely.line_merge(shapely.union_all(spine)); keepb = shapely.union_all(blvd); shapely.prepare(keepb); spine = [l for l in lines(sp) if l.length > 20 and shapely.intersects(keepb, l)]; S["median"], S["spine"] = keepb, spine
    fl = [k for k in L.sel(lambda t: t.get("highway") == "steps" and t.get("tunnel", "no") == "no" and t.get("bridge", "no") == "no" and t.get("indoor") != "yes" and t.get("covered") != "yes" and num(t.get("layer")) >= 0) if L.g[k].length > .8]; S["steps"] = collections.defaultdict(list); raised = shapely.union_all([shapely.buffer(shapely.linestrings(r["xyz"][:, :2]), r["w"] / 2 + .2, cap_style="flat") for r in R if r["ext"]]); shapely.prepare(raised); fl = [k for k in fl if not (shapely.intersects(raised, L.g[k]) and shapely.intersection(raised, L.g[k]).length > .5 * L.g[k].length)]; cut = []; q = [k for k, r in enumerate(R) if r["k"] >= 0 and not r["br"]]; caps = (STRtree(S["cap"][q]), S["cap"][q])
    fly = [(L.g[k], float(np.clip(num(L.t[k].get("width")) or 3.0, 1.2, 14))) for k in fl if not JLM or int(L.id[k]) != 26493216] + ([(shapely.LineString(q), w - .1) for q, w in jerusalem.STAIRS] if JLM else [])   # those of the plaza run on through its wall
    for g, w in fly: p = g.interpolate(.5, normalized=True); f = flight(g, w, caps); cut += [] if f is None else [shapely.make_valid(shapely.Polygon(np.concatenate([f[0], f[1][::-1]])))]; S["steps"][int(p.x // TS), int(p.y // TS)] += [] if f is None else [f]
    reg("flight", cut); print("flights of steps", len(fl), "built", len(cut)); print("boulevard strips paved", len(blvd), "km of path", round(sum(x.length for x in spine) / 1000, 1))
    fk = L.sel(lambda t: t.get("highway") in ("footway", "cycleway", "path", "steps", "pedestrian") and t.get("bridge", "no") == "no" and t.get("tunnel", "no") == "no" and t.get("footway") not in ("sidewalk", "crossing") and t.get("indoor") != "yes"); foot = {"path": [], "walkway": [], "cycle": [], "timber": []}
    for k in fk:   # asphalt only where it is mapped, or in parks; bicycle lanes keep theirs through the paved boulevards
        t = L.t[k]; g = shapely.buffer(L.g[k], {"footway": 1.3, "cycleway": 1.3, "path": .8, "steps": 1.5, "pedestrian": 2.6}[t["highway"]], cap_style="flat", quad_segs=2); c = "cycle" if t["highway"] == "cycleway" else "timber" if t.get("surface") in ("wood", "wooden") else "path" if t.get("surface") in ("asphalt", "concrete", "compacted", "fine_gravel", "gravel", "dirt", "ground", "unpaved") or t["highway"] == "path" else "walkway"
        if shapely.intersects(raised, g): g = safe(shapely.difference, g, raised)   # it hangs in the air there, as the way down from a footbridge
        if c != "cycle" and shapely.intersects(keepb, L.g[k]): g = safe(shapely.difference, g, keepb)
        if not g.is_empty: foot[c].append(g)
    wood = lambda t: t.get("surface") in ("wood", "wooden"); over = lambda t: t.get("man_made") == "pier" or t.get("bridge") == "boardwalk"; foot["timber"].extend(sel(lambda t: wood(t) and not over(t) and "building" not in t))
    import tayelet; foot["timber"].extend(tayelet.decks())   # the oval decks of the promenade
    for c in foot: reg(c, foot[c])
    sl = [(g, "timber" if wood(t) or t.get("bridge") == "boardwalk" else "pier", 2.6 if t.get("bridge") == "boardwalk" else .75) for g, t in zip(A.g, A.t) if over(t)] + [(shapely.buffer(g, 1.1, cap_style="flat"), "timber" if wood(t) else "pier", .75) for g, t in zip(L.g, L.t) if t.get("man_made") == "pier" and not (g.is_closed)]
    G2, S["slabs"] = [], []
    for g, c, h in sl:
        for p in polys(g):
            q = p.representative_point(); w = float(Wl(np.array([q.x]), np.array([q.y]))[0]); inland = not shapely.dwithin(se, q, 60) and w > .3; G2.append(p); S["slabs"].append((c, w + .7 if inland else h, 0))
    G2 = np.array(G2, object); S["slab"] = (STRtree(G2), G2); S["boardwalk"] = shapely.union_all([g for g, c, h in sl if h > 2]); print("piers and boardwalks", len(G2))
    reg("plaza", [*sel(lambda t: t.get("highway") in ("pedestrian", "footway") or t.get("place") == "square" or t.get("man_made") == "quay"), *blvd, *[g.buffer(16) for g in sel(lambda t: t.get("name") == "קניון ביאליק")]]); reg("rock", sel(lambda t: t.get("natural") in ("bare_rock", "scree", "cliff"))); reg("pier", sel(lambda t: t.get("man_made") == "pier")); reg("bed", sel(lambda t: t.get("landuse") == "flowerbed" and not JLM)); reg("sand", beach); import fuel; reg("parking", [*sel(lambda t: t.get("amenity") in ("parking", "fuel") and t.get("parking") not in ("underground", "multi-storey", "rooftop") or t.get("highway") in ("service", "residential")), *fuel.forecourt()])
    reg("paving", [g.difference(shapely.union_all(sel(lambda t: t.get("leisure") == "garden" or t.get("landuse") == "flowerbed" or t.get("leisure") == "swimming_pool" or t.get("name") == "" ))) for g in sel(lambda t: t.get("paved") == "square")]); S["green"] = shapely.union_all([shapely.buffer(L.g[k], 14) for k in L.sel(lambda t: t.get("name") == "אבן גבירול" and t.get("highway") in ("primary", "secondary"))])   # medians planted with grass and palms
    walk_, foot_ = tayelet.areas(); reg("tayelet", polys(walk_)); reg("beachpath", polys(foot_))
    import landmarks; LN = layer("line"); reg("market", polys(shapely.union_all([LN.g[i].buffer(6.5) for i in range(len(LN.id)) if LN.id[i] in (5013381, *landmarks.ALLEYS)])))   # paved from wall to wall, no lawn under the stalls
    reg("jaffa", sel(lambda t: t.get("name:en") == "Old Jaffa, Jaffa Port" and t.get("place")) if not JLM else [A.g[i] for i in range(len(A.id)) if abs(int(A.id[i])) == 5862586])   # and so is the Old City of Jerusalem
    reg("scrub", sel(lambda t: t.get("natural") in ("scrub", "heath")))
    reg("grass", sel(lambda t: t.get("leisure") in ("park", "garden", "dog_park", "golf_course") or t.get("leisure") == "pitch" or t.get("landuse") in ("grass", "village_green", "forest", "recreation_ground", "orchard", "cemetery") or t.get("natural") in ("wood", "shrubbery", "wetland")) if not JLM else sel(lambda t: not arid(t) and (t.get("leisure") in ("park", "garden", "dog_park") or t.get("landuse") == "flowerbed" or t.get("leisure") == "pitch" or t.get("landuse") in ("grass", "village_green", "recreation_ground")))); reg("dirt", sel(lambda t: arid(t) or t.get("landuse") in ("construction", "brownfield", "farmland", "quarry") or t.get("natural") == "grassland" and (t.get("attraction") == "animal" or t.get("barrier") == "fence")))
    W = json.loads((WORK / "buildings.json").read_text(encoding="utf8")); O = shapely.from_wkb(np.load(WORK / "outlines.npy", allow_pickle=True)); solid = (STRtree(O), O); xy = np.array([(a["x"], a["n"]) for a in W]); bk = collections.defaultdict(list)
    for n, (i, j) in enumerate(np.floor(xy / TS).astype(int).tolist()): bk[i, j].append(n)
    if JLM:   # the middle of town is paved from house to house along the light rail and its walking streets
        mid = shapely.box(-2450, -150, -750, 950); c = [L.g[k].buffer(24 if L.t[k].get("railway") else 9) for k in L.sel(lambda t: t.get("railway") == "light_rail" and t.get("bridge", "no") == "no" and t.get("tunnel", "no") == "no" or t.get("highway") == "pedestrian") if L.g[k].intersects(mid)]
        c = shapely.difference(shapely.intersection(shapely.union_all(c), mid), shapely.union_all([*S["grass"][1], *S["dirt"][1], *S["parking"][1]])); reg("plaza", [*S["plaza"][1], *polys(c)]); print("paved along the light rail", round(c.area / 1e4, 1), "ha")
    S["bt"] = {k: np.array(v) for k, v in bk.items()}; q = np.unique(np.floor(xy / 40).astype(int), axis=0); reg("yard", shapely.get_parts(shapely.union_all(shapely.box(q[:, 0] * 40, q[:, 1] * 40, q[:, 0] * 40 + 40, q[:, 1] * 40 + 40).tolist()).buffer(22, join_style="mitre")))
    br = [*sel(lambda t: t.get("man_made") in ("breakwater", "groyne")), *[shapely.buffer(L.g[k], 5) for k in L.sel(lambda t: t.get("man_made") in ("breakwater", "groyne"))]]; br = shapely.union_all(br); cr = [k for k, r in enumerate(R) if r["k"] >= 0 and not r["br"]]; cr = [shapely.buffer(G[k], R[k]["w"] / 2 + 1) for k in np.array(cr)[STRtree(G[cr]).query(br, predicate="intersects")]]; br = br.difference(shapely.union_all(cr)) if cr else br; reg("break", [br]); S["breakall"] = shapely.boundary(br)   # a road on a breakwater runs between the rocks, not under them
    # crossings and signals: turned to the street they stand on
    dry = [k for k, r in enumerate(R) if r["k"] >= 1 and not r["br"]]; T = STRtree(G[dry]); C, sg = collections.defaultdict(list), collections.defaultdict(list); i = P.sel(lambda t: t.get("highway") == "crossing" and t.get("crossing") != "unmarked" and t.get("crossing:markings") != "no"); a, d = T.query_nearest(P.g[i], max_distance=1.5, return_distance=True, all_matches=False)
    for x, y in zip(*a): p = P.g[i[x]]; g = G[dry[y]]; r = R[dry[y]]; s = g.project(p); u, v = g.interpolate(max(0, s - 1)), g.interpolate(min(g.length, s + 1)); e = np.array([v.x - u.x, v.y - u.y]); e /= np.hypot(*e) + 1e-9; C[int(p.x // TS), int(p.y // TS)].append((p.x, p.y, *e, r["w"]))
    i = P.sel(lambda t: t.get("highway") == "traffic_signals" or t.get("crossing") == "traffic_signals"); a = T.query_nearest(P.g[i], max_distance=2, all_matches=False)
    for x, y in zip(*a):
        p = P.g[i[x]]; g = G[dry[y]]; r = R[dry[y]]; s = g.project(p); u, v = g.interpolate(max(0, s - 1)), g.interpolate(min(g.length, s + 1)); e = np.array([v.x - u.x, v.y - u.y]); e /= np.hypot(*e) + 1e-9
        for sd in ((1,) if r["one"] else (1, -1)): n = np.array([e[1], -e[0]]) * sd; q = np.array([p.x, p.y]) + n * (r["w"] / 2 + .7); sg[int(q[0] // TS), int(q[1] // TS)].append((*q, math.atan2(e[1] * sd, e[0] * sd), min(r["w"] / 2, 5)))
    kinds_ = [(t, g) for t, g in zip(A.t, A.g) if t.get("leisure") == "pitch"]; built = shapely.union_all(O[STRtree(O).query([g for _, g in kinds_], predicate="intersects")[1]]).buffer(-1); QL, QT, QN = courts.layout(kinds_, built); S["courtw"] = QL; g_ = np.array([shapely.LineString(q) for q, _ in QL], object); S["courtl"] = (STRtree(g_), g_); S["courtt"] = np.array(QT, "f8").reshape(-1, 5); print("courts", QN, flush=True)
    S["cross"] = dict(C); S["sig"] = {k: np.array(v) for k, v in sg.items()}; kerbdata(R, G, P)
    S["things"] = seaside(A, L, P, se, O, shapely.union_all(br)); S["benches"] = benches(P, L, spine, T, dry, G, solid)
    # lamps: x, y, direction to the street, kind
    M = [(p.x, p.y, 0) for p in P.geo(lambda t: t.get("highway") == "street_lamp")]
    if MUNI: M += [(f["geometry"]["x"] - OX, f["geometry"]["y"] - OY, {13: 1, 9: 2, 10: 0}.get(int(num(f["attributes"].get("k_sug"))), 0)) for f in muni_read.features("lamps") if isinstance((f.get("geometry") or {}).get("x"), float) and num(f["attributes"].get("k_sug")) != 11 and num(f["attributes"].get("ms_panasim"), 1) > 0]
    kt = cKDTree(np.array(M)[:, :2]); M += [(x, y, 0) for x in (580, 652) for y in range(196, 345, 24) if kt.query((x, y))[0] > 14]   # Rabin Square: the masts along its long sides are not mapped, their spacing is assumed
    if JLM: M += jerusalem.lamps([(L.g[k], num(L.t[k].get("width")) or 3.2) for k in L.sel(lambda t: t.get("highway") in ("footway", "pedestrian", "steps", "path", "living_street") and t.get("tunnel", "no") == "no" and t.get("indoor", "no") == "no" and t.get("bridge", "no") == "no")], solid)
    for g in (A.g[k] for k in A.sel(lambda t: t.get("highway") == "pedestrian" and t.get("surface") == "wood")):   # the wooden deck of the port: no lamp is mapped there, one every 24 m along its edges is assumed
        if g.area < 3000: continue
        q = [r for p in polys(g.buffer(-3)) for r in (p.exterior, *p.interiors) if r.length > 40]; c = np.array([r.interpolate(d).coords[0][:2] for r in q for d in np.arange(0, r.length, 4.)]); c = c[kt.query(c)[0] > 18]; k = []; [k.append(v) for v in c if all(math.hypot(*(v - u)) > 24 for u in k)]; c = k; M += [(*v, 2) for v in c]; print("lamps on the wooden deck", len(c))
    M = np.array(M); kt = cKDTree(M[:, :2]); N = []
    for k in dry:   # streets nobody mapped a lamp on: one every 30 m, as is usual
        r = R[k]; c = r["xyz"]
        if G[k].length < 25: continue
        p, d = along(c, 30, 12, G[k].length - 6); s = 1 if k % 2 and not r["one"] else -1; q = p + np.column_stack([-d[:, 1], d[:, 0]]) * s * (r["w"] / 2 + .6); far = kt.query(p)[0] > (22 if r["k"] >= 2 else 34); N += [(*v, 0) for v in q[far]]
    print("lamps mapped", len(M), "filled in", len(N)); N = np.array(N).reshape(-1, 3); T2 = cKDTree(N[:, :2]); drop = {b for a, b in T2.query_pairs(9)}; N = N[[k for k in range(len(N)) if k not in drop]]; M = np.concatenate([M, N]); a = T.query_nearest(shapely.points(M[:, :2]), all_matches=False); f = np.zeros(len(M))
    for x, y in zip(*a): g = G[dry[y]]; p = shapely.Point(M[x, :2]); q = g.interpolate(g.project(p)); f[x] = math.atan2(q.y - p.y, q.x - p.x)
    S["lamps"] = np.column_stack([M[:, :2], f, M[:, 2]]); S["trees"] = trees(solid); S["trees"] = S["trees"][~np.any([shapely.contains_xy(g.buffer(1.5), S["trees"][:, 0], S["trees"][:, 1]) for g in fuel.outlines()], 0)]; S["lamps"] = S["lamps"][~np.any([shapely.contains_xy(g.buffer(.5), S["lamps"][:, 0], S["lamps"][:, 1]) for g in fuel.outlines()], 0)]   # nothing grows through the roof of a filling station
    if JLM:   # no trees under the canopy of Mamilla
        at = {int(k): i for i, k in enumerate(layer("area").id)}; g = [g for k, g in zip(layer("line").id, layer("line").g) if int(k) == 29256018]
        if g and 900158063849 in at: hall = shapely.intersection(g[0].buffer(6.5), shapely.union_all([layer("area").g[at[k]] for k in (158063849, 900158063849)]).convex_hull); S["trees"] = S["trees"][~shapely.contains_xy(hall, S["trees"][:, 0], S["trees"][:, 1])]; S["lamps"] = S["lamps"][~shapely.contains_xy(hall, S["lamps"][:, 0], S["lamps"][:, 1])]
    import squares; S["trees"] = squares.clear(S["trees"]); S["lamps"] = squares.free(S["lamps"]); import parks; S["trees"] = parks.plant(parks.free(S["trees"])); S["lamps"] = parks.lit(parks.free(S["lamps"]))
    if not MUNI: hit = np.unique(S["timber"][0].query(shapely.points(S["trees"][:, :2]), predicate="within")[0]); S["trees"] = np.delete(S["trees"], hit, 0); print("trees taken off wooden decks", len(hit))   # peaks of the satellite canopy map, not surveyed ones
    hit = np.unique(solid[0].query(shapely.points(S["lamps"][:, :2]), predicate="within")[0]); S["lamps"] = np.delete(S["lamps"], hit, 0); print({k: len(S[k][1]) for k in ("grass", "path", "plaza", "sand", "lake", "break", "yard", "deck")}, "crossings", sum(map(len, C.values())), "signals", sum(map(len, sg.values())))
def benches(P, L, spine, T, dry, G, solid):
    """x, y, direction faced: the mapped benches, and pairs along the paved boulevards where none are mapped (real boulevards have them; their exact places are not known)"""
    q = shapely.get_coordinates(P.g[P.sel(lambda t: t.get("amenity") == "bench")]); w = [k for k in L.sel(lambda t: t.get("highway") in ("footway", "pedestrian", "path"))]; W = STRtree(L.g[w]); out = []; n, d = W.query_nearest(shapely.points(q), return_distance=True, all_matches=False); near = {a: (L.g[w[b]], z) for a, b, z in zip(*n, d)}; m = T.query_nearest(shapely.points(q), all_matches=False); st = {a: G[dry[b]] for a, b in zip(*m)}
    for k, (x, y) in enumerate(q):
        g = near[k][0] if k in near and near[k][1] < 9 else st.get(k); p = shapely.Point(x, y); r = g.interpolate(g.project(p)); s = 1 if g is not st.get(k) else -1; out.append((x, y, math.atan2((r.y - y) * s, (r.x - x) * s)))
    have = cKDTree(q); n0 = len(out)
    for l in spine:
        if l.length < 20: continue
        for p, d in zip(*along(np.asarray(l.coords), 17, 8, l.length - 6)):
            for s in (1, -1):
                v = np.array([-d[1], d[0]]) * s; z = p + v * 2.9
                if have.query(z)[0] > 9: out.append((*z, math.atan2(-v[1], -v[0])))
    out = np.array(out); hit = np.unique(solid[0].query(shapely.points(out[:, :2]), predicate="within")[0]); w = S["street"][1][[k for k, r in enumerate(S["R"]) if r["rail"] and not r["br"]]]; hit = np.union1d(hit, STRtree(w).query(shapely.points(out[:, :2]), predicate="dwithin", distance=2.6)[0]); print("benches mapped", n0, "along boulevards", len(out) - n0); return np.delete(out, hit, 0)
def init(p): global S; S.update(pickle.load(open(p, "rb")))
if __name__ == "__main__":
    t0 = time.time(); (WORK / "tiles").mkdir(exist_ok=True); p = WORK / "tiles_state.pkl"
    if sys.argv[1:2] == ["only"]: init(p); [print(tile(tuple(map(int, a.split(","))))) for a in sys.argv[2:]]; sys.exit()
    setup(); pickle.dump(S, open(p, "wb"), 5); print("setup", round(time.time() - t0, 1), flush=True); x0, y0, x1, y1 = box(CONTEXT); K = [(i, j) for i in range(math.floor(x0 / TS), math.ceil(x1 / TS)) for j in range(math.floor(y0 / TS), math.ceil(y1 / TS))]; n, bad = [], []
    with cf.ProcessPoolExecutor(12, initializer=init, initargs=(p,)) as ex:
        fs = {ex.submit(tile, k): k for k in K}
        for f in cf.as_completed(fs):
            if f.exception(): bad.append((fs[f], repr(f.exception()))); continue
            if f.result(): n.append(f.result())
    print("failed", len(bad), bad[:3]); (WORK / "tiles.json").write_text(json.dumps([r[0] for r in n])); a = np.array([r[1:] for r in n]); print("tiles", len(n), "ground vertices/triangles", a.sum(0), "max", a.max(0), round(time.time() - t0, 1), "s")
    if bad: sys.exit("tiles are missing: stopping")

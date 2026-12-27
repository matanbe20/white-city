"""Ben Gurion Airport -> public/tiles/airport/{airport.json,ground.bin,flights.bin}: everything src/airport.js draws.
  uv run --no-sync python pipeline/airport.py          (first run reads the OpenStreetMap extract, 40 s; later runs use data/airport/osm.pkl; --osm reads it again)
Run it again after the city's buildings were rebuilt: `hide` holds their numbers.
From the map: runways, taxiways, aprons, stands, jet bridges, holding points, terminals, hangars, towers, service roads. Made up: which aircraft stands where, the timetable, light masts, windsocks, most of the fence, most heights."""
import os, sys, json, pickle, gzip, math, heapq, random, time
from pathlib import Path
import numpy as np, shapely, shapely.ops, shapely.affinity as aff, mapbox_earcut as earcut
from shapely.geometry import LineString, Point, Polygon, box
from scipy.ndimage import gaussian_filter, distance_transform_edt, map_coordinates
ROOT = Path(__file__).resolve().parent.parent; OPEN = os.environ.get("TLV_OPEN") == "1"; WORK = ROOT / ("data/work_open" if OPEN else "data/work"); DATA = ROOT / "data/airport"; OUT = ROOT / ("data/site_open/tiles/airport" if OPEN else "public/tiles/airport"); X0, X1, Y0, Y1 = 7296, 12768, -10496, -6144; CELL = 32
KIND = {k: i for i, k in enumerate("grass runway shoulder concrete asphalt road white yellow".split())}; t0 = time.time()
def say(*a): print(f"{time.time() - t0:5.1f}s", *a, flush=True)

def osm():
    p = DATA / "osm.pkl"
    if p.exists() and "--osm" not in sys.argv: return pickle.load(open(p, "rb"))
    argv, sys.argv = sys.argv, ["x"]; from config import RAW0, to_m, OX, OY; import osm_extract as X; sys.argv = argv
    X.AREAS = [(34.835, 31.960, 34.945, 32.045)]; h = X.H(); h.apply_file(str(RAW0 / "israel.osm.pbf"), locations=True); out = {}
    for k, rows in (("area", h.a), ("line", h.l), ("point", h.p)):
        g = np.array([r[2] for r in rows], dtype=object); g = shapely.transform(g, lambda c: np.stack(to_m.transform(c[:, 0], c[:, 1]), 1) - (OX, OY)); out[k] = [(r[0], r[1], q) for r, q in zip(rows, g)]
    DATA.mkdir(parents=True, exist_ok=True); pickle.dump(out, open(p, "wb")); return out
D = osm(); A = {i: (t, g) for i, t, g in D["area"]}; air = lambda L, k: [(i, t, g) for i, t, g in D[L] if t.get("aeroway") == k]; say("map read")
polys = lambda g: [p for p in shapely.get_parts(shapely.make_valid(g)) if p.geom_type == "Polygon" and p.area > .02] if g.geom_type != "Polygon" else ([g] if g.area > .02 else [])
def flatpolys(g):
    out = []
    for p in shapely.get_parts(g): out += flatpolys(p) if p.geom_type in ("GeometryCollection", "MultiPolygon") else ([p] if p.geom_type == "Polygon" and p.area > .02 else [])
    return out

# ---- runways: a, b = the two ends of the paved length; da, db = how far the threshold is set back from each
RW = {}
for ref, w in (("12/30", 45), ("08/26", 45), ("03/21", 60)):
    L = [(t, g) for i, t, g in air("line", "runway") if t["ref"] == ref]; P = np.concatenate([np.array(g.coords) for _, g in L]); c = P.mean(0); u = np.linalg.svd(P - c)[2][0]; n = int(ref[:2]) * 10; h = np.array([math.sin(math.radians(n)), math.cos(math.radians(n))]); u = u if u @ h > 0 else -u; s = (P - c) @ u; a, b = c + u * s.min(), c + u * s.max(); da = db = 0
    for t, g in L:
        if t.get("runway") == "displaced_threshold": q = np.sort((np.array(g.coords) - c) @ u); (da, db) = (q[-1] - s.min(), db) if abs(q[0] - s.min()) < 1 else (da, s.max() - q[0])
    st = [np.sort((np.array(g.coords) - c) @ u) for i, t, g in air("line", "stopway") if t.get("ref", "08/26") == ref]; sa = max([s.min() - q[0] for q in st if q[0] < s.min() - 5] + [0]); sb = max([q[-1] - s.max() for q in st if q[-1] > s.max() + 5] + [0])
    RW[ref] = dict(ref=ref, a=a, b=b, u=u, L=float(s.max() - s.min()), w=w, da=float(da), db=float(db), sa=float(sa), sb=float(sb)); say(ref, "length", round(RW[ref]["L"]), "thresholds set back", round(da), round(db), "stopways", round(sa), round(sb))
def rpt(r, s, t=0): return r["a"] + r["u"] * s + np.array([-r["u"][1], r["u"][0]]) * t  # s metres from end a, t metres to the left
def rquad(r, s0, s1, t0_, t1): return Polygon([rpt(r, s0, t0_), rpt(r, s1, t0_), rpt(r, s1, t1), rpt(r, s0, t1)])

# ---- pavement, one class each, no overlaps
taxi = [(i, t, g) for i, t, g in air("line", "taxiway") + air("line", "taxilane")]; tl = shapely.unary_union([g for *_, g in taxi]); stands = [(t.get("ref", ""), g) for i, t, g in air("line", "parking_position") if g.length > 25]; rwy = shapely.unary_union([rquad(r, 0, r["L"], -r["w"] / 2, r["w"] / 2) for r in RW.values()])
stopw = shapely.unary_union([rquad(r, -r["sa"], r["L"] + r["sb"], -r["w"] / 2, r["w"] / 2) for r in RW.values()]); apron = shapely.unary_union([shapely.make_valid(g) for i, t, g in air("area", "apron")])
runS = shapely.unary_union([rquad(r, -r["sa"], r["L"] + r["sb"], -r["w"] / 2 - 7.5, r["w"] / 2 + 7.5) for r in RW.values()]); taxiP = tl.buffer(11.5); taxiS = tl.buffer(19); standP = shapely.unary_union([g.buffer(9) for _, g in stands])
pave = shapely.unary_union([runS, taxiS, apron, standP]).buffer(6).buffer(-6)  # closes slivers between aprons and taxiways
T3 = [83890387, 198241811, -9908588, 83890390, 23165896, 610312635]; BLD = {k: shapely.make_valid(A[k][1]) for k in [*T3, 198226344, 95030829, 1332576003]}; term = shapely.unary_union([BLD[k] for k in T3])
aero = A[198356187][1]; mead = shapely.unary_union([shapely.make_valid(g) for i, t, g in D["area"] if t.get("landuse") == "meadow" and shapely.intersects(g, pave.buffer(60)) and g.area < 6e5]); mead = shapely.intersection(mead, pave.buffer(300))
cover = shapely.unary_union([pave, mead, stopw.buffer(60), tl.buffer(32), term.buffer(14)]).buffer(45).buffer(-45)
others = shapely.unary_union([shapely.make_valid(g).buffer(3) for i, t, g in D["area"] if t.get("building") and i not in T3 and g.intersects(cover)]); land = shapely.unary_union([g.buffer(6) for i, t, g in D["line"] if t.get("highway") in ("motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "motorway_link", "secondary_link") and g.intersects(cover) and not t.get("tunnel")] + [shapely.make_valid(g) for i, t, g in D["area"] if t.get("amenity") == "parking" and g.intersects(cover)])
cover = shapely.intersection(cover, box(X0 + 40, Y0 + 40, X1 - 40, Y1 - 40)); cover = max(flatpolys(shapely.unary_union([cover.difference(shapely.unary_union([others.buffer(1), land]).difference(pave)).buffer(-4).buffer(4), pave])), key=lambda p: p.area); cover = Polygon(cover.exterior, [r for r in cover.interiors if Polygon(r).area > 900 and (others.intersects(Polygon(r).buffer(-3)) or land.intersection(Polygon(r)).area > 400)]).simplify(.3) # nothing of the city shows through between the runways
roads = shapely.unary_union([g.buffer(3.6, cap_style="flat") for i, t, g in D["line"] if t.get("highway") in ("service", "track", "unclassified") and not t.get("tunnel") and g.intersects(cover)])
CL = {}; done = None
for k, g in (("runway", rwy), ("concrete", shapely.unary_union([taxiP, apron, standP]).union(pave.difference(shapely.unary_union([runS, taxiS])))), ("asphalt", stopw), ("shoulder", shapely.unary_union([runS, taxiS])), ("road", roads), ("grass", cover)):
    g = shapely.intersection(g, cover); CL[k] = shapely.set_precision(g if done is None else g.difference(done), .01); done = g if done is None else done.union(g)
say("pavement", {k: round(g.area / 1e4, 1) for k, g in CL.items()}, "ha")

# ---- heights: the city's ground without the lumps the survey left where buildings stand, smoothed, bent to the real ground along the edge
m = json.loads((WORK / "dem.json").read_text()); dem = np.load(WORK / "dem.npy", mmap_mode="r")
def G(x, y): return map_coordinates(dem[int((m["y1"] - Y1) / 2) - 40:int((m["y1"] - Y0) / 2) + 40, int((X0 - m["x0"]) / 2) - 40:int((X1 - m["x0"]) / 2) + 40], [(Y1 + 80 - np.asarray(y)) / 2, (np.asarray(x) - X0 + 80) / 2], order=1, mode="nearest")
R8 = 8; nx, ny = (X1 - X0) // R8 + 1, (Y1 - Y0) // R8 + 1; gx, gy = np.meshgrid(X0 + np.arange(nx) * R8, Y1 - np.arange(ny) * R8); g8 = G(gx, gy); shapely.prepare(cover); inside = shapely.contains_xy(cover, gx, gy)
lump = shapely.unary_union([term, others]).buffer(45); shapely.prepare(lump); bad = shapely.contains_xy(lump, gx, gy); w = np.where(bad, 1e-4, 1.); sm = lambda a, s: gaussian_filter(a * w, s) / gaussian_filter(w, s); base = np.where(bad, sm(g8, 12), g8); F8 = gaussian_filter(base, 7)
for r in RW.values(): # a runway has one long even profile, and no cross fall
    s = np.arange(-r["sa"] - 60, r["L"] + r["sb"] + 60, 8); P = np.array([rpt(r, v) for v in s]); prof = map_coordinates(F8, [(Y1 - P[:, 1]) / 8, (P[:, 0] - X0) / 8], order=1, mode="nearest"); prof = gaussian_filter(prof, 22, mode="nearest"); q = np.stack([gx, gy], -1) - r["a"]; S = q @ r["u"]; T = np.abs(q @ np.array([-r["u"][1], r["u"][0]])); k = np.clip(1 - (T - r["w"] / 2 - 30) / 130, 0, 1) * np.clip(1 - np.maximum(-r["sa"] - S, S - r["L"] - r["sb"]) / 120, 0, 1); k = k * k * (3 - 2 * k); F8 = F8 * (1 - k) + np.interp(S, s, prof) * k
F8 = gaussian_filter(F8, 3); edge = distance_transform_edt(inside) * 8; e = np.clip(edge / 56, 0, 1); e = e * e * (3 - 2 * e); near = shapely.contains_xy(term.buffer(60), gx, gy); e = np.where(near, 1, e); F8 = F8 * e + (g8 + .06) * (1 - e); F8 = gaussian_filter(F8, 1.2)
st = CELL // R8; F = F8[::st, ::st].astype("f4"); say("ground", F.shape, "lowest/highest on the runways", [(round(float(F8[inside].min()), 1), round(float(F8[inside].max()), 1))], "moved against the city's ground: median, 99%", np.round(np.percentile(np.abs(F8 - g8)[inside], [50, 99]), 2))
def H(x, y): # the drawn surface: cells of 32 m cut from upper left to lower right
    c = (np.asarray(x, "f8") - X0) / CELL; r = (Y1 - np.asarray(y, "f8")) / CELL; i = np.clip(np.floor(c).astype(int), 0, F.shape[1] - 2); j = np.clip(np.floor(r).astype(int), 0, F.shape[0] - 2); a, b = c - i, r - j; p, q, s, t = F[j, i], F[j, i + 1], F[j + 1, i], F[j + 1, i + 1]; return np.where(a > b, p + (q - p) * a + (t - q) * b, p + (t - s) * a + (s - p) * b)

# ---- light masts on the aprons (their places are a guess: every 105 m along the edge, away from taxiways and stands)
masts = []; keep = shapely.unary_union([tl.buffer(42), shapely.unary_union([LineString([g.coords[0], *g.coords[1:]]).buffer(9) for _, g in stands]), runS.buffer(60)]); shapely.prepare(keep); shapely.prepare(term)
for p in sorted(flatpolys(apron.buffer(4)), key=lambda p: -p.area):
    if p.area < 12000: continue
    for s in np.arange(20, p.exterior.length, 18):
        q = p.exterior.interpolate(s)
        if keep.contains(q) or term.distance(q) < 3 or others.distance(q) < 2 or any(math.hypot(q.x - a[0], q.y - a[1]) < 105 for a in masts): continue
        masts.append((q.x, q.y))
mz = np.array(masts); say(len(masts), "light masts")
def lit(x, y): d2 = (np.asarray(x)[:, None] - mz[:, 0]) ** 2 + (np.asarray(y)[:, None] - mz[:, 1]) ** 2; return np.clip((1 / (1 + d2 / 38 ** 2) ** 1.5).sum(1), 0, 1)

# ---- paint
def stroke(P, w): return LineString(P).buffer(w / 2, cap_style="flat", join_style="mitre")
DIG = {"0": [[(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]], "1": [[(.5, 0), (.5, 1), (.22, .8)]], "2": [[(0, 1), (1, 1), (1, .5), (0, .5), (0, 0), (1, 0)]], "3": [[(0, 1), (1, 1), (1, 0), (0, 0)], [(.25, .5), (1, .5)]], "6": [[(1, 1), (0, 1), (0, 0), (1, 0), (1, .5), (0, .5)]], "8": [[(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)], [(0, .5), (1, .5)]]}
WHITE, YEL, OF = [], [], {}
for r in RW.values():
    n0 = len(WHITE)
    L, w = r["L"], r["w"]; half = w / 2
    for e, back, num in ((0, r["da"], r["ref"][:2]), (1, r["db"], r["ref"][3:])):
        Q = lambda s0, s1, t0_, t1: rquad(r, *((back + s0, back + s1) if not e else (L - back - s1, L - back - s0)), *((t0_, t1) if not e else (-t1, -t0_))); f = lambda s, t: rpt(r, back + s if not e else L - back - s, t if not e else -t)
        n = 6 if w < 50 else 8
        for i in range(n):
            for sg in (1, -1): c = sg * (1.9 + (i + .5) * 3.4 * (w / 2 - 4) / (n * 3.4)); WHITE.append(Q(6, 36, c - .9, c + .9))
        for i, d in enumerate(num): # 18 m tall figures, read by a pilot on approach
            for part in DIG[d]: WHITE.append(LineString([f(49 + v * 15, (.0 if len(num) < 2 else (4.6, -4.6)[i]) + 2.6 - u * 5.2) for u, v in part]).buffer(.95, cap_style="square", join_style="mitre"))
        for t in (1, -1):
            WHITE.append(Q(400, 460, *sorted((t * 9, t * 18))))
            for s, k in ((150, 3), (300, 3), (600, 2), (750, 1), (900, 1)):
                for q in range(k): WHITE.append(Q(s, s + 22.5, *sorted((t * (9 + q * 3.3), t * (9 + q * 3.3 + 1.8)))))
        if back > 50: # displaced threshold: bar and arrows
            WHITE.append(Q(0, 1.8, -half + 1, half - 1))
            for s in np.arange(60, back - 10, 60): WHITE += [Q(-s, -s + 28, -.45, .45), Polygon([f(-s + 40, 0), f(-s + 27, 2.4), f(-s + 27, -2.4)])]
        sw = r["sb"] if e else r["sa"]
        for s in np.arange(18, sw - 4, 30): YEL += [stroke([f(-back - s - 15, half - 3), f(-back - s, 0), f(-back - s - 15, -half + 3)], 1.0)]
    for s in np.arange(r["da"] + 78, L - r["db"] - 100, 50): WHITE.append(rquad(r, s, s + 30, -.45, .45))
    for t in (1, -1): WHITE.append(rquad(r, 0, L, *sorted((t * (half - 1.9), t * (half - 1)))))
    OF[r["ref"]] = WHITE[n0:]
strip = {k: rquad(r, 0, r["L"], -r["w"] / 2, r["w"] / 2) for k, r in RW.items()}; WH = shapely.unary_union([shapely.unary_union(OF[k]).difference(shapely.unary_union([strip[q] for q in list(RW)[:i]])) if i else shapely.unary_union(OF[k]) for i, k in enumerate(RW)]) # at crossings the first runway keeps its paint
def ease(g): # the map's lines have corners where a painter's have none
    d = np.arange(0, g.length, 2.0); P = np.array([g.interpolate(v).coords[0] for v in [*d, g.length]]); n = 12
    if len(P) < 6: return g
    a = P[0] + (P[0] - P[1]) * np.arange(n, 0, -1)[:, None]; b = P[-1] + (P[-1] - P[-2]) * np.arange(1, n + 1)[:, None]; return LineString(gaussian_filter(np.concatenate([a, P, b]), (2.2, 0))[n:-n]).simplify(.03)
YEL += [ease(g).buffer(.16, cap_style="flat") for *_, g in taxi] + [ease(g).buffer(.13, cap_style="flat") for _, g in stands]
holds = []
for i, t, p in D["point"]:
    if t.get("aeroway") != "holding_position": continue
    L = min((g for *_, g in taxi), key=lambda g: g.distance(p))
    if L.distance(p) > 3: continue
    s = L.project(p); a, b = np.array(L.interpolate(max(s - 1, 0)).coords[0]), np.array(L.interpolate(min(s + 1, L.length)).coords[0]); u = (b - a) / np.hypot(*(b - a)); c = np.array(L.interpolate(s).coords[0]); r = min(RW.values(), key=lambda r: LineString([r["a"], r["b"]]).distance(p)); u = u if (r["a"] + r["u"] * ((c - r["a"]) @ r["u"]) - c) @ u > 0 else -u; v = np.array([-u[1], u[0]]); holds.append((*c, *u, r["ref"]))
    for o in (0, .9): YEL.append(stroke([c - v * 11 + u * o, c + v * 11 + u * o], .3))
    for o in (1.8, 2.7): YEL += [stroke([c + v * q + u * o, c + v * (q + .9) + u * o], .3) for q in np.arange(-11, 10.5, 1.8)]
for ref, g in stands: a, b = np.array(g.coords[-2]), np.array(g.coords[-1]); u = (b - a) / np.hypot(*(b - a)); v = np.array([-u[1], u[0]]); YEL.append(stroke([b - v * 2.5, b + v * 2.5], .4))
rd = roads.intersection(CL["road"].union(CL["concrete"])); rp = shapely.unary_union(flatpolys(CL["road"])); WHr = rp.boundary.buffer(.18).intersection(rp)
YL = shapely.unary_union(YEL).difference(rwy); WHa = shapely.intersection(shapely.unary_union([WH, WHr]), cover); YL = shapely.intersection(YL, cover); say(len(holds), "holding points painted")

# ---- triangles: every class cut along the height cells, so that all layers lie exactly on one surface
cells, cw = [], []
for j in range(F.shape[0] - 1):
    for i in range(F.shape[1] - 1): x, y = X0 + i * CELL, Y1 - j * CELL; cells += [Polygon([(x, y), (x + CELL, y - CELL), (x + CELL, y)]), Polygon([(x, y), (x, y - CELL), (x + CELL, y - CELL)])]
cells = np.array(cells, dtype=object); tree = shapely.STRtree(cells)
def mesh(g, k, dy, fine=None):
    V, I, n = [], [], 0
    for p in flatpolys(g):
        shapely.prepare(p); hit = tree.query(p, predicate="intersects"); full = shapely.contains_properly(p, cells[hit]); cut = shapely.intersection(p, cells[hit][~full])
        for q in [*cells[hit][full], *[z for c in cut for z in flatpolys(c)]]:
            R = [np.asarray(q.exterior.coords)[:-1]] + [np.asarray(r.coords)[:-1] for r in q.interiors]; v = np.concatenate(R); t = earcut.triangulate_float64(v, np.cumsum([len(r) for r in R]).astype(np.uint32)).reshape(-1, 3)
            if len(t): a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; o = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1]); t[o < 0] = t[o < 0][:, ::-1]; I.append(t[np.abs(o) > 1e-4] + n); V.append(v); n += len(v)
    if not V: return np.zeros((0, 5)), np.zeros((0, 3), int)
    V, I = np.concatenate(V), np.concatenate(I); u, inv = np.unique(np.round(V, 2), axis=0, return_inverse=True); V = u; I = inv.reshape(-1)[I]; return np.column_stack([V[:, 0], H(V[:, 0], V[:, 1]) + dy, V[:, 1], np.full(len(V), KIND[k]), lit(V[:, 0], V[:, 1]) * 255]), I
def join(L):
    V, I, n = [], [], 0
    for v, i in L: V.append(v); I.append(i + n); n += len(v)
    return np.concatenate(V), np.concatenate(I)
ground = [mesh(CL[k], k, 0) for k in CL]; sk = [] # and a skirt round the edge
for ring in [cover.exterior, *cover.interiors]:
    P = np.array(ring.segmentize(8).coords); y = H(P[:, 0], P[:, 1]); n = len(P); v = np.concatenate([np.column_stack([P[:, 0], y, P[:, 1]]), np.column_stack([P[:, 0], y - 2.5, P[:, 1]])]); a = np.arange(n - 1); s = Polygon(ring).exterior.is_ccw == (ring is cover.exterior); t = np.concatenate([np.stack([a, a + n, a + 1], 1), np.stack([a + 1, a + n, a + n + 1], 1)]); t = np.concatenate([t, t[:, ::-1]]); sk.append((np.column_stack([v, np.zeros(len(v)), np.zeros(len(v))]), t))
GV, GI = join(ground + sk); PV, PI = join([mesh(WHa, "white", .025), mesh(YL, "yellow", .02)]); say("surface", len(GI), "triangles, paint", len(PI))
def pack(V, I): V = V.copy(); V[:, 2] *= -1; return [V[:, :3].astype("<f4").tobytes(), np.round(np.column_stack([V[:, 3], V[:, 4]])).astype("u1").tobytes(), I.astype("<u4").tobytes()]
OUT.mkdir(parents=True, exist_ok=True); mask = np.where(inside & (distance_transform_edt(inside) >= 1), 1, 0).astype("u1"); blob = pack(GV, GI) + pack(PV, PI) + [np.round(F * 100).astype("<i2").tobytes(), mask.tobytes()]; pad = lambda b: b + b"\0" * (-len(b) % 4); (OUT / "ground.bin").write_bytes(gzip.compress(b"".join(map(pad, blob)), 9, mtime=0))

# ---- aircraft: outline seen from above, nose wheel at the origin, x forward; pivot = point between the main wheels
TYPES = dict(narrow=dict(L=37.6, S=35.8, base=12.6, front=5.1), wide=dict(L=62.8, S=60.1, base=25.6, front=5.9), jet=dict(L=20.8, S=19.6, base=8.6, front=3.0), prop=dict(L=27.2, S=27.1, base=10.8, front=2.0))
def shape(k, x, y, a, grow=0): q = TYPES[k]; f, L, S = q["front"], q["L"], q["S"]; w = L * .055; p = Polygon([(f, -w), (f, w), (-L * .30, w), (-L * .52, S / 2), (-L * .60, S / 2), (-L * .52, w), (f - L + 6, w), (f - L, S * .18), (f - L, -S * .18), (f - L + 6, -w), (-L * .52, -w), (-L * .60, -S / 2), (-L * .52, -S / 2), (-L * .30, -w)]); p = aff.translate(aff.rotate(p, a, origin=(0, 0), use_radians=True), x, y); return p.buffer(grow) if grow else p
solid = shapely.unary_union([term, others, BLD[95030829]]); shapely.prepare(solid); rnd = random.Random(7); ST = []; box_ap = apron.buffer(8); shapely.prepare(box_ap)
for ref, g in stands:
    P = np.array(g.coords); a = math.atan2(*(P[-1] - P[-2])[::-1]); near = min((p for p in apron.geoms), key=lambda p: p.distance(Point(P[-1]))) if hasattr(apron, "geoms") else apron; c = near.representative_point()
    ST.append(dict(ref=ref, x=P[-1][0], y=P[-1][1], a=a, g=g))
for s in ST: # the largest aircraft that fits
    s["kinds"] = []
    for k in ("wide", "narrow", "prop", "jet"):
        for back in range(0, 16, 3):
            x, y = s["x"] - math.cos(s["a"]) * back, s["y"] - math.sin(s["a"]) * back; p = shape(k, x, y, s["a"], 2.5)
            if not solid.intersects(p) and box_ap.intersection(p).area > p.area * .93: s["kinds"].append((k, x, y)); break
jb = [(i, np.array(g.coords)) for i, t, g in air("line", "jet_bridge")]
def zone(s): i = "ABCDE".find(s["ref"][:1]) if s["ref"] else -1; return "gate" if term.distance(Point(s["x"], s["y"])) < 60 else "far"

# ---- the taxiways as a network; a route may not turn sharply
N = {}; E = {}; key = lambda c: (round(c[0], 1), round(c[1], 1))
def link(a, b, w=1.): d = math.dist(a, b); d > .05 and (E.setdefault(a, []).append((b, d * w)), E.setdefault(b, []).append((a, d * w)))
def lines(L, w=1.):
    for g in L:
        P = [key(c) for c in g.coords]
        for a, b in zip(P, P[1:]): link(a, b, w)
lines([g for *_, g in taxi]); lines([g for _, g in stands], 1.6)
def route(src, goal, head=None, no=(), maxturn=62):
    Q = [(0, src, None)]; best = {(src, None): 0}; prev = {}
    while Q:
        d, n, p = heapq.heappop(Q)
        if d > best.get((n, p), 1e18): continue
        if goal(n, p):
            out = [(n, p)]
            while out[-1] in prev: out.append(prev[out[-1]])
            return [q[0] for q in out[::-1]], d
        h = head if p is None else math.atan2(n[1] - p[1], n[0] - p[0])
        for q, w in E.get(n, ()):
            if q == p or q in no: continue
            t = 0 if h is None else abs((math.atan2(q[1] - n[1], q[0] - n[0]) - h + math.pi) % (2 * math.pi) - math.pi)
            if t > math.radians(maxturn): continue
            e = d + w + max(0, t - .35) * 60
            if e < best.get((q, n), 1e18): best[(q, n)] = e; prev[(q, n)] = (n, p); heapq.heappush(Q, (e, q, n))
    return None, 1e18
R12, R26 = RW["12/30"], RW["08/26"]; on = lambda r, lo, hi: [n for n in E if lo < (np.array(n) - r["a"]) @ r["u"] < hi and abs((np.array(n) - r["a"]) @ np.array([-r["u"][1], r["u"][0]])) < 3]
say("network", len(E), "points; on 12:", len(on(R12, 0, 9e9)), "on 26 near its start:", len(on(R26, R26["L"] - 700, 9e9)))

# ---- flights: a timetable that repeats every P seconds, tried out here so that nobody meets anybody
P_ = 2352; NF = 14; rng = np.random.default_rng(5); DT = 2.0
SPD = dict(narrow=(68, 73, 1.9), wide=(72, 80, 1.6), jet=(60, 62, 2.2), prop=(54, 55, 1.7)) # approach, rotation, thrust
def dense(P, step=1., smooth=6):
    P = np.array(P, "f8"); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; k = np.r_[True, np.diff(d) > 1e-6]; P, d = P[k], d[k]; s = np.linspace(0, d[-1], max(3, int(d[-1] / step) + 1)); Q = np.column_stack([np.interp(s, d, P[:, i]) for i in (0, 1)]); n = 40; a = Q[0] + (Q[0] - Q[1]) * np.arange(n, 0, -1)[:, None]; b = Q[-1] + (Q[-1] - Q[-2]) * np.arange(1, n + 1)[:, None]; return gaussian_filter(np.concatenate([a, Q, b]), (smooth, 0))[n:-n]
def follow(Q, main, base): # the main wheels are towed behind the nose wheel
    M = np.empty_like(Q); q = np.array(main, "f8")
    for i, n in enumerate(Q): v = n - q; q = n - v / np.hypot(*v) * base; M[i] = q
    return M
def speeds(Q, v0, v1, top, acc=.55, dec=.6, caps=(), fast=None):
    ds = np.hypot(*np.diff(Q, axis=0).T); d = np.r_[0, np.cumsum(ds)]; a = np.unwrap(np.arctan2(*np.gradient(Q, axis=0).T[::-1])); k = gaussian_filter(np.abs(np.gradient(a, d + np.arange(len(d)) * 1e-9)), 4); v = np.minimum(np.sqrt(.75 / np.maximum(k, 1e-4)), top if fast is None else np.where(fast, 30, top))
    for s0, s1, c in caps: v[(d >= s0) & (d <= s1)] = np.minimum(v[(d >= s0) & (d <= s1)], c)
    v = np.maximum(v, 2.2); v[0], v[-1] = v0, v1
    for i in range(1, len(v)): v[i] = min(v[i], math.sqrt(v[i - 1] ** 2 + 2 * acc * ds[i - 1]))
    for i in range(len(v) - 2, -1, -1): v[i] = min(v[i], math.sqrt(v[i + 1] ** 2 + 2 * dec * ds[i]))
    if v0 > v[0]: # landing roll: braking harder than on a taxiway
        w = v0; 
        for i in range(len(v)):
            if w <= v[i]: break
            v[i] = w; w = math.sqrt(max(w * w - 2 * 1.9 * ds[min(i, len(ds) - 1)], 4))
    return np.r_[0, np.cumsum(ds / np.maximum((v[1:] + v[:-1]) / 2, .25))], v
hr = lambda r, s: float(H(*rpt(r, s))); ang = lambda u: math.atan2(u[1], u[0])
def arrival(st, kind, side):
    app_, _, _ = SPD[kind]; base = TYPES[kind]["base"]; r = R12; u = r["u"]; c = st["g"].coords; end, prv = key(c[-1]), key(c[-2]); thr = r["da"]; best = (None, 1e18)
    for n in on(R12, thr + (1650 if kind in ("wide", "narrow") else 1250), thr + 2900):
        p, d = route(n, lambda q, b: q == end and b == prv, ang(u)); s = (np.array(n) - r["a"]) @ u
        if p and d + s * .6 < best[1]: best = (p, d + s * .6, s)
    if not best[0]: return None
    p, _, sx = best; k, x, y = st["use"]; off = math.hypot(x - st["x"], y - st["y"]); sf, td = 130, 401; Q = dense([tuple(rpt(r, thr + td + base)), *[tuple(rpt(r, v)) for v in np.arange(thr + td + base + 40, sx - 30, 40)], *p]); Q = Q[:len(Q) - int(round(off))] if off > .5 else Q; M = follow(Q, rpt(r, thr + td), base); T, v = speeds(Q, app_, 0, 11, caps=[(max(0, len(Q) - 70), 1e9, 3.2)], fast=np.abs((Q - r['a']) @ np.array([-u[1], u[0]])) < 9, dec=.9); K = []
    t = np.arange(0, T[-1] + 1, 1.); i = np.interp(t, T, np.arange(len(T))); mx, my, qx, qy = (np.interp(i, np.arange(len(T)), a) for a in (M[:, 0], M[:, 1], Q[:, 0], Q[:, 1])); hd = np.unwrap(np.arctan2(qy - my, qx - mx)); ym, yn = H(mx, my), H(qx, qy); pt = np.arcsin(np.clip((yn - ym) / base, -.1, .1)); f = np.clip(1 - t / 5.5, 0, 1); f = f * f * (3 - 2 * f); g = np.column_stack([t, mx, my, ym, hd, pt * (1 - f) + math.radians(5.5) * f, 0 * t, 0 * t + 1]); vac = float(t[np.argmax(np.abs((np.column_stack([mx, my]) - r["a"]) @ np.array([-u[1], u[0]])) > 62)])
    # backwards from touchdown into the sky
    A, tt, s = [], 0., float(td); xy = np.array(rpt(r, thr + td)); h0 = hr(r, thr); a = ang(u); dt = .5; F_ = 17000 + 900 * side; turn = side * math.radians(62); rad = 5200; far = 0.; hh = a
    while far < 40000:
        d = -s; hgt = 15 - s * .0524 if s < sf else (15 - sf * .0524) * ((td - s) / (td - sf)) * (.265 + .735 * (td - s) / (td - sf)); hgt = min(hgt, 905 + max(0, d - 17000) * .012) if d < 18500 else 905 + (d - 17000) * .012
        grd = hr(r, thr + s) if s > 0 else h0; V = app_ + 26 * min(1, max(0, d - 7000) / 12000); bank = 0.
        if d > F_ and abs(hh - a) < abs(turn): bank = math.atan(V * V / 9.81 / rad) * -np.sign(turn) * min(1, (d - F_) / 700, (abs(turn) - abs(hh - a)) * rad / 500 + .15)
        q = max(0, min(1, (s - 60) / 330)); pit = math.radians(2.6 + 2.9 * q * q * (3 - 2 * q)); A.append((tt, *xy, grd + hgt, hh, pit, bank, 1. if d < 9000 else 0. if d > 9700 else 1 - (d - 9000) / 700))
        V_ = V if s < sf else app_; tt -= dt; w = V_ * dt; hh += 0 if not bank else np.sign(turn) * w / rad; xy = xy - np.array([math.cos(hh), math.sin(hh)]) * w; s -= w; far += w
    A = np.array(A)[::-1][:-1]; keep_ = np.r_[[i for i in range(len(A)) if A[i, 0] > -24 or i % 6 == 0]]; return dict(K=np.concatenate([A[keep_], g]), Q=Q, M=M, thr=-(td / app_), vac=vac, path=p)
def departure(st, kind, arr, side):
    _, vr, thrust = SPD[kind]; base = TYPES[kind]["base"]; Q, M = arr["Q"], arr["M"]; r = R26; u = -r["u"]; goalset = set(on(R26, r["L"] - 260, 9e9)); L = len(Q)
    for back in range(60, 460, 8): # pushed back along the way it came until it can roll forward towards the runway
        q = Q[L - 1 - back]; h = ang(Q[L - 1 - back] - M[L - 1 - back]); cand = sorted(E, key=lambda n: math.dist(n, q))[:6]
        if arr["path"] is None: return None
        for n in cand:
            if not 4 < math.dist(n, q) < 60 or abs((math.atan2(n[1] - q[1], n[0] - q[0]) - h + math.pi) % (2 * math.pi) - math.pi) > .22: continue
            lane = min(g.distance(Point(q)) for *_, g in taxi)
            if lane > 1.5: continue
            p, d = route(n, lambda a, b: a in goalset, h)
            if p: break
        else: continue
        break
    else: return None
    Rv = np.arange(back + 1); T1 = np.interp(Rv, *(lambda T, v: (np.arange(len(T)), T))(*speeds(Q[L - 1 - back:][::-1], 0, 0, 1.7, .25, .25))); t1 = np.arange(0, T1[-1], 1.); i = L - 1 - np.interp(t1, T1, Rv); I = np.arange(L); g1 = np.column_stack([np.interp(i, I, a) for a in (M[:, 0], M[:, 1], Q[:, 0], Q[:, 1])]); wait = 45.
    far = np.array(p[-1]); s0 = (far - r["a"]) @ r["u"]; F2 = dense([tuple(q), *p, *[tuple(rpt(r, s0 - v)) for v in range(60, 141, 20)]]); M2 = follow(F2, M[L - 1 - back], base); T2, _ = speeds(F2, 0, 0, 11); t2 = np.arange(0, T2[-1] + .01, 1.); j = np.interp(t2, T2, np.arange(len(T2))); J = np.arange(len(T2)); g2 = np.column_stack([np.interp(j, J, a) for a in (M2[:, 0], M2[:, 1], F2[:, 0], F2[:, 1])])
    g_ = np.concatenate([np.column_stack([t1, g1]), np.column_stack([t2 + T1[-1] + wait, g2])]); hd = np.unwrap(np.arctan2(g_[:, 4] - g_[:, 2], g_[:, 3] - g_[:, 1])); ym, yn = H(g_[:, 1], g_[:, 2]), H(g_[:, 3], g_[:, 4]); G_ = np.column_stack([g_[:, 0], g_[:, 1], g_[:, 2], ym, hd, np.arcsin(np.clip((yn - ym) / base, -.1, .1)), 0 * ym, 0 * ym + 1]); t = G_[-1, 0] + 7; hold = 7
    xy = M2[-1].copy(); a = hd[-1]; a += ((ang(u) - a + math.pi) % (2 * math.pi) - math.pi); v = 0.; pit = 0.; gam = 0.; y = float(H(*xy)); fly = False; out = 0.; dt = .5; tl_ = None; bank = 0.; turn = 0.; K = [(t, *xy, y, a, G_[-1, 5], 0, 1)]; t_roll = t; cl = 0
    lat = (xy - r["a"]) @ np.array([-r["u"][1], r["u"][0]]); n_ = np.array([-r["u"][1], r["u"][0]])
    while out < 42000:
        v += min(thrust * min(1, (t - t_roll + 1) / 5), 9) * dt if v < vr + 12 else (.35 * dt if v < 128 else 0); t += dt
        if v > vr: pit = min(pit + math.radians(2.6) * dt, math.radians(11.5) if cl < 900 else max(math.radians(8), pit - .002))
        if not fly and pit > math.radians(7.5): fly = True; tl_ = t
        if fly: G0 = math.radians(6.8 if cl < 900 else 3.6); gam += np.clip(G0 - gam, -.006, .010) * dt * 2
        if out > 15500 and abs(turn) < math.radians(48): w = min(1, (out - 15500) / 900, (math.radians(48) - abs(turn)) * 6500 / 700 + .12); bank = side * w * math.atan(v * v / 9.81 / 6500); da = side * w * v * dt / 6500; turn += da; a += da
        else: bank = 0.
        if out < 900: k = lat * (1 - min(1, out / 700)); 
        xy = xy + np.array([math.cos(a), math.sin(a)]) * v * dt; out += v * dt
        if out < 900: xy = xy - n_ * ((xy - r["a"]) @ n_ - lat * (1 - min(1, out / 700)))
        if fly: cl += math.sin(gam) * v * dt; y += math.sin(gam) * v * dt
        else: y = float(H(*xy))
        gr = 1. if not fly else min(1, max(0, 1 - (t - tl_ - 4) / 6)); K.append((t, *xy, y, a, pit, -bank, gr))
    K = np.array(K); keep_ = [i for i in range(len(K)) if K[i, 0] < tl_ + 14 or i % 6 == 0]; x12 = np.abs((G_[:, 1:3] - R12["a"]) @ np.array([-R12["u"][1], R12["u"][0]])) < 75; s12 = (G_[:, 1:3] - R12["a"]) @ R12["u"]; x12 &= (s12 > -50) & (s12 < R12["L"] + 50); c12 = np.argmin(np.abs((K[:, 1:3] - R12["a"]) @ np.array([-R12["u"][1], R12["u"][0]]))); return dict(K=np.concatenate([G_, K[keep_]]), cross=(float(G_[x12, 0].min()), float(G_[x12, 0].max())) if x12.any() else None, roll=float(t_roll), over=float(K[c12, 0]), push=float(T1[-1]), swept=(np.concatenate([M2]), F2))
def at(K, t): return np.column_stack([np.interp(t, K[:, 0], K[:, i], left=np.nan, right=np.nan) for i in range(1, 5)])
AR, DE = [], []; tg = np.arange(0, P_, DT); placed = []; want = [k for k in ("narrow wide narrow narrow wide narrow prop narrow narrow wide narrow jet narrow wide narrow").split()][:NF]; pool = [s for s in ST if s["kinds"]]; rnd.shuffle(pool); used = set()
def clash(a, ka, b, kb):
    d = np.hypot(a[:, 0] - b[:, 0], a[:, 1] - b[:, 1]); near = np.where((d < 95) & (np.abs(a[:, 2] - b[:, 2]) < 60))[0]
    mv = np.hypot(np.diff(a[:, 0], append=np.nan), np.diff(a[:, 1], append=np.nan)) + np.hypot(np.diff(b[:, 0], append=np.nan), np.diff(b[:, 1], append=np.nan))
    for i in near:
        if not mv[i] > .05: continue
        if d[i] < 24: return True
        f = lambda q, k: shape(k, q[0] + math.cos(q[3]) * TYPES[k]["base"], q[1] + math.sin(q[3]) * TYPES[k]["base"], q[3], 3)
        if f(a[i], ka).intersects(f(b[i], kb)): return True
    return bool(((d < 700) & (np.abs(a[:, 2] - b[:, 2]) < 150) & (np.maximum(a[:, 2], b[:, 2]) > 75)).any())
T0S = [i * P_ / NF + (rnd.random() - .5) * 24 for i in range(len(want))]
for i, kind in enumerate(want):
    ok = False; T0 = T0S[i]
    for st in pool:
        if st["ref"] in used or not st["ref"] or kind not in [k for k, *_ in st["kinds"]]: continue
        if kind in ("narrow", "wide") and zone(st) != "gate" and rnd.random() < .7 or kind == "wide" and st["kinds"][0][0] != "wide" or kind == "jet" and zone(st) == "gate": continue
        st["use"] = next(k for k in st["kinds"] if k[0] == kind); ar = arrival(st, kind, 1 if i % 2 else -1)
        if not ar: continue
        de = departure(st, kind, ar, 1 if i % 3 else -1)
        if not de: continue
        for dwell in range(150, 900, 12):
            t1 = ar["K"][-1, 0] + dwell; K = np.concatenate([ar["K"], de["K"] + [t1, 0, 0, 0, 0, 0, 0, 0]]); span = K[-1, 0] - K[0, 0]
            if span > P_ - 5: break
            jump = K[len(ar["K"]), 4] - K[len(ar["K"]) - 1, 4]; K[len(ar["K"]):, 4] -= round(jump / 2 / math.pi) * 2 * math.pi; lo, hi = T0 + ar["thr"] - 45, T0 + ar["vac"] + 6; ov = lambda a, b, c, d: (lambda s: s < b - a or s > P_ - (d - c))((c - a) % P_); de_ = [(T0 + t1 + a, T0 + t1 + b) for a, b in ([de["cross"]] if de["cross"] else [])]; ov_ = T0 + t1 + de["over"]; thr_ = T0 + ar["thr"]; roll = T0 + t1 + de["roll"]
            if any(ov(lo, hi, *x) for x in de_) or any(ov(q - 51, q + 80, *x) for q in T0S for x in de_) or any(ov(a - 40, a + 14, b - 2, b + 2) for a, b in [(q - 6, ov_) for q in T0S]) or any(ov(q["roll"], q["roll"] + 75, roll, roll + 75) for q in placed): continue
            pos = at(K, (tg - T0 - K[0, 0]) % P_ + K[0, 0])
            if any(clash(pos, kind, q["pos"], q["kind"]) for q in placed): continue
            ok = True; break
        if ok: break
    if not ok: say("no room for flight", i, kind); continue
    used.add(st["ref"]); placed.append(dict(kind=kind, K=K, T0=T0, pos=pos, lo=lo, hi=hi, de=de_, roll=roll, thr=thr_, over=ov_, ref=st["ref"], st=st, na=len(ar["K"]), M=np.concatenate([ar["M"], de["swept"][0]]), Q=np.concatenate([ar["Q"], de["swept"][1]]))); say(f"flight {i}: {kind} to {st['ref']}, taxi in {ar['K'][-1, 0]:.0f} s, stands {dwell} s, away after {span:.0f} s")
sw = []
for q in placed:
    a = np.arctan2(*(q["Q"] - q["M"]).T[::-1]); sw.append(shapely.unary_union([shape(q["kind"], *q["Q"][j], a[j], 3) for j in range(0, len(a), 6)]))
swept = shapely.unary_union(sw); shapely.prepare(swept); static = []; taken = []
for s in sorted([s for s in ST if s["kinds"] and s["ref"] not in used], key=lambda s: (zone(s) != "gate", rnd.random())):
    if rnd.random() < (.12 if zone(s) == "gate" else .42): continue
    for k, x, y in s["kinds"][rnd.randrange(2) if len(s["kinds"]) > 1 and zone(s) != "gate" else 0:]:
        p = shape(k, x, y, s["a"], 2)
        if swept.intersects(p) or any(p.intersects(q) for q in taken): continue
        taken.append(p); b = TYPES[k]["base"]; mx, my = x - math.cos(s["a"]) * b, y - math.sin(s["a"]) * b; static.append([list(TYPES).index(k), round(mx, 2), round(float(H(mx, my)), 3), round(-my, 2), round(s["a"], 4), round(math.asin((float(H(x, y)) - float(H(mx, my))) / b), 5), s["ref"]]); break
say(len(placed), "flights every", P_, "s,", len(static), "aircraft standing"); bufs, J, n = [], [], 0
for q in placed: K = q["K"].copy(); K[:, 2] *= -1; K = K[:, [0, 1, 3, 2, 4, 5, 6, 7]]; bufs.append(K.astype("<f4").tobytes()); J.append(dict(kind=list(TYPES).index(q["kind"]), T0=round(q["T0"], 2), at=n, n=len(K), stand=q["ref"], park=q["na"])); n += len(K)
(OUT / "flights.bin").write_bytes(gzip.compress(b"".join(bufs), 9, mtime=0))

# ---- buildings
def ring(g, tol=.4): p = max(flatpolys(g), key=lambda p: p.area).simplify(tol); p = shapely.geometry.polygon.orient(p); return [[round(x, 2), round(-y, 2)] for x, y in p.exterior.coords[:-1]]
gnd = lambda g, q=50: round(float(np.percentile(G(*np.array(g.exterior.segmentize(6).coords).T), q)), 2); poly = lambda i: max(flatpolys(A[i][1]), key=lambda p: p.area)
KEYS = dict(air=83890387, disc=198241811, B=-9908588, C=83890390, D=23165896, E=610312635, land=198226344, t1=95030829, tower=293272283, apronTower=238353593, t1tower=1165663129); bl = {}
for k, i in KEYS.items():
    if i in A: g = poly(i); c = g.centroid; bl[k] = dict(ring=ring(g), y=round(float(H(c.x, c.y)), 2) if cover.contains(c) else gnd(g, 30), top=gnd(g, 80), c=[round(c.x, 2), round(-c.y, 2)])
han = []
for i, t, g in air("area", "hangar") + [(i, t, g) for i, t, g in D["area"] if t.get("building") == "hangar" and t.get("aeroway") != "hangar"]:
    p = max(flatpolys(g), key=lambda p: p.area)
    if p.distance(pave) < 90 and p.area > 350 and p.area / p.minimum_rotated_rectangle.area > .8:
        R = np.array(p.minimum_rotated_rectangle.exterior.coords)[:4]; e = [(R[j] + R[(j + 1) % 4]) / 2 for j in range(4)]; d = [pave.distance(Point(q)) - .02 * math.dist(R[j], R[(j + 1) % 4]) for j, q in enumerate(e)]; j = int(np.argmin(d)); a, b = R[j], R[(j + 1) % 4]; c = R.mean(0); dep = math.dist(R[(j + 1) % 4], R[(j + 2) % 4]); u = (b - a) / math.dist(a, b); han.append(dict(id=i, c=[round(c[0], 2), round(-c[1], 2)], w=round(math.dist(a, b), 2), d=round(dep, 2), out=round(math.atan2(e[j][1] - c[1], e[j][0] - c[0]), 4), y=gnd(p, 30)))
BJ = json.loads((WORK / "buildings.json").read_text(encoding="utf8")); O = shapely.from_wkb(np.load(WORK / "outlines.npy", allow_pickle=True)); mod = shapely.unary_union([shapely.make_valid(A[i][1]) for i in KEYS.values() if i in A] + [shapely.make_valid(A[h["id"]][1]) for h in han]).buffer(1.5); idx = shapely.STRtree(O).query(mod, predicate="intersects"); hide = sorted(int(i) for i in idx if shapely.intersection(O[i], mod).area > O[i].area * .5 or cover.contains(O[i]) and O[i].area < 400)
say(len(hide), "generic buildings replaced:", [(BJ[i]["osm"], round(BJ[i]["h"], 1), BJ[i]["name"]) for i in hide][:40])
# jet bridges: the last piece reaches for the forward door on the left of the aircraft that stands there, or stops short of it
RAD = dict(narrow=1.98, wide=2.94, jet=1.16, prop=1.36); SILL = dict(narrow=3.35, wide=4.75, jet=1.6, prop=1.5); bridges = []; PL = [(list(TYPES)[p[0]], p[1], -p[3], p[4]) for p in static] + [(q["kind"], *q["K"][q["na"] - 1, [1, 2]], q["K"][q["na"] - 1, 4]) for q in placed]; ndock = 0
JB = [[tuple(p) for p in P] for _, P in jb]; JB = [P[::-1] if term.distance(Point(P[-1])) < term.distance(Point(P[0])) else P for P in JB]
def docks():
    pairs = []
    for j, P in enumerate(JB): # a bridge can stretch: every door within 33 m that it reaches from the aircraft's left, nearest first, each door once
        for q, (k, x, y, a) in enumerate(PL):
            if k not in ("narrow", "wide"): continue
            c, s_ = math.cos(a), math.sin(a); T = TYPES[k]
            for m, back in enumerate((6.1,) if k == "narrow" else (9.2, 19.5)): # a wide aircraft has a second door behind the first
                dx = T["base"] + T["front"] - back; dy = RAD[k] + .15; door = (x + c * dx - s_ * dy, y + s_ * dx + c * dy); d = math.dist(door, P[-1]); side = (P[-2][0] - door[0]) * -s_ + (P[-2][1] - door[1]) * c
                if d < 33 and side > 2 and math.dist(door, P[-2]) < 48: pairs.append((d + 9 * m, j, q, m, door, k))
    dock = {}; busy = []
    for d, j, q, m, door, k in sorted(pairs):
        if j in dock or any(b[:2] == (q, m) for b in busy): continue
        L_ = LineString([*JB[j][:-1], door]); t = L_.length; run = shapely.ops.substring(L_, 0, max(t - 1.2, .1)).buffer(1.7); hull = shapely.unary_union([shape(K, X + math.cos(A_) * TYPES[K]["base"], Y + math.sin(A_) * TYPES[K]["base"], A_, .2) for r, (K, X, Y, A_) in enumerate(PL) if r != q and math.hypot(X - door[0], Y - door[1]) < 90])
        c, s_ = math.cos(PL[q][3]), math.sin(PL[q][3]); T = TYPES[k]; body = LineString([(PL[q][1] - c * T["L"] * .4, PL[q][2] - s_ * T["L"] * .4), (PL[q][1] + c * (T["base"] + T["front"]), PL[q][2] + s_ * (T["base"] + T["front"]))]).buffer(RAD[k] * .8)
        if run.intersects(hull) or L_.intersects(body) or any(run.intersects(b[2]) for b in busy): continue
        dock[j] = (door, k); busy.append((q, m, run))
    return dock
dock = docks()
for j, P in enumerate(JB):
    P = list(P); e = P[-1]; h = 4.2
    if j in dock: P[-1] = dock[j][0]; h = SILL[dock[j][1]]; ndock += 1
    else:
        near_ = shapely.unary_union([shape(k, x + math.cos(a) * TYPES[k]["base"], y + math.sin(a) * TYPES[k]["base"], a, 3) for k, x, y, a in PL if math.hypot(x - e[0], y - e[1]) < 80]); v = np.array(P[-1]) - P[-2]; l = np.hypot(*v)
        for f in np.arange(1, .3, -.05):
            if not LineString([*P[:-1], tuple(P[-2] + v * f)]).buffer(2).intersects(near_): break
        P[-1] = tuple(P[-2] + v * f)
    bridges.append(dict(p=[[round(float(x), 2), round(-float(y), 2)] for x, y in P], y=round(float(H(*P[-1])), 2), h=h))
say(ndock, "of", len(bridges), "jet bridges reach a door")
# lights: x, height, z, kind (0 white edge 1 runway centre 2 green threshold 3 red end 4 approach 5 blue taxiway edge 6 green taxiway centre 7 amber hold), direction it shines
LT = []; add = lambda q, k, h=.35, a=9.: LT.append((q[0], float(H(*q)) + h if cover.contains(Point(q)) else float(G([q[0]], [q[1]])[0]) + h, -q[1], k, a))
for r in RW.values():
    L, w = r["L"], r["w"] / 2 + 1.5
    for s in np.arange(0, L + 1, 60): [add(rpt(r, s, t), 0) for t in (w, -w)]
    for s in np.arange(15, L, 30): add(rpt(r, s), 1, .12)
    for e in (0, 1):
        thr = r["da"] if not e else L - r["db"]; end = 0 if not e else L; dr = 1 if not e else -1; a = ang(r["u"] * dr)
        for t in np.arange(-w, w + .1, 3): add(rpt(r, thr - dr * 1, t), 2, .2, a + math.pi); add(rpt(r, end - dr * 2, t), 3, .2, a)
        for d in np.arange(60, 780, 30):
            q = rpt(r, thr - dr * d)
            if -1 < (q - r["a"]) @ r["u"] < L + 1 and cover.contains(Point(q)): add(q, 4, .15, a + math.pi); continue
            for t in ([-13.5, -10.5, -7.5, -4.5, 4.5, 7.5, 10.5, 13.5] if d == 300 else []) + [-2, -1, 0, 1, 2]: add(rpt(r, thr - dr * d, t), 4, 1.4, a + math.pi)
tb = taxiP.difference(shapely.unary_union([runS, apron.buffer(-4)])).boundary
for g in (tb.geoms if hasattr(tb, "geoms") else [tb]):
    for s in np.arange(0, g.length, 34):
        q = g.interpolate(s)
        if apron.distance(q) > 6 and not taxiP.buffer(-1).contains(q) and rwy.distance(q) > 16: add((q.x, q.y), 5, .3)
net = shapely.unary_union([g for *_, g in taxi]); net = shapely.ops.linemerge(net) if net.geom_type != "LineString" else net
for g in getattr(net, "geoms", [net]):
    for s in np.arange(8, g.length, 24): q = g.interpolate(s); rwy.distance(q) > 1 and add((q.x, q.y), 6, .1)
for x, y, ux, uy, _ in holds: [add((x - uy * t, y + ux * t), 7, .4, math.atan2(-uy, -ux)) for t in (-13, 13)]
(OUT / "lights.bin").write_bytes(gzip.compress(np.array(LT, "<f4").tobytes(), 9, mtime=0)); papi = []
for r in RW.values():
    for e in (0, 1): thr = r["da"] if not e else r["L"] - r["db"]; dr = 1 if not e else -1; q = [rpt(r, thr + dr * 330, (r["w"] / 2 + 15 + i * 9) * dr) for i in range(4)]; papi.append(dict(p=[[round(a[0], 2), round(float(H(*a)) + .8, 2), round(-a[1], 2)] for a in q], d=[round(float(-r["u"][0] * dr), 4), round(float(r["u"][1] * dr), 4)]))
# fence: the mapped pieces near the field, and along the rest of its edge an assumed one; open where a building or pavement closes the line
def fencing():
    solid_ = shapely.unary_union([others, term, BLD[95030829]]).buffer(1.5); no = shapely.unary_union([solid_, pave.buffer(3), roads.buffer(1.5), land.buffer(2)]); own = [g if g.geom_type == "LineString" else LineString(g.exterior) for k in ("line", "area") for i, t, g in D[k] if t.get("barrier") == "fence" and g.geom_type in ("LineString", "Polygon") and g.intersects(aero.buffer(60))]
    own = shapely.unary_union(own); edge_ = shapely.unary_union([cover.buffer(-3).simplify(1.2).boundary]).difference(own.buffer(45)); L_ = [g for q in (own.difference(shapely.unary_union([solid_, pave, roads.buffer(1), land])), edge_.difference(no)) for g in shapely.get_parts(shapely.line_merge(q)) if g.geom_type == "LineString" and g.length > 12]; out = []
    for g in L_:
        g = g.segmentize(12); xy = np.array(g.coords); ins = shapely.contains_xy(cover, *xy.T); y = np.where(ins, H(xy[:, 0], xy[:, 1]), G(xy[:, 0], xy[:, 1])); out.append([[round(float(a), 1), round(float(h_), 2), round(-float(b), 1)] for (a, b), h_ in zip(xy, y)])
    return out
fence = fencing(); say("fence", len(fence), "pieces", round(sum(math.dist(a, b) for f in fence for a, b in zip(f, f[1:]))), "m")
socks = [[float(v) for v in (q[0], H(*q), -q[1])] for r in RW.values() for q in (rpt(r, r["da"] + 330, 78), rpt(r, r["L"] - r["db"] - 330, -78)) if cover.contains(Point(q)) and not pave.buffer(6).contains(Point(q))]; signs = []
for cx, cy, ux, uy, ref in holds:
    for sd in (1, -1):
        for off in (15, 18, 22, 27):
            q = (cx - uy * off * sd, cy + ux * off * sd)
            if cover.contains(Point(q)) and not shapely.unary_union([taxiP, rwy]).buffer(1.5).contains(Point(q)): signs.append([round(q[0], 1), round(float(H(*q)), 2), round(-q[1], 1), round(math.atan2(uy, ux), 3), ref.replace("/", "-")]); break
say(len(socks), "windsocks", len(signs), "signs")
js = dict(fence=fence, socks=socks, signs=signs, x0=X0, z0=-Y1, cell=CELL, nx=F.shape[1], ny=F.shape[0], m8=[nx, ny], n=[len(GV), len(GI), len(PV), len(PI)], runways=[dict(ref=r["ref"], a=[round(r["a"][0], 2), round(-r["a"][1], 2)], u=[round(float(r["u"][0]), 6), round(-float(r["u"][1]), 6)], L=round(r["L"], 1), w=r["w"], da=round(r["da"], 1), db=round(r["db"], 1)) for r in RW.values()], P=P_, types=TYPES, flights=J, parked=static, buildings=bl, hangars=han, bridges=bridges, masts=[[round(x, 1), round(float(H(x, y)) if cover.contains(Point(x, y)) else float(G([x], [y])[0]), 2), round(-y, 1)] for x, y in masts], papi=papi, hide=hide)
(OUT / "airport.json").write_text(json.dumps(js, separators=(",", ":"), ensure_ascii=False), encoding="utf8"); say("written:", ", ".join(f"{f.name} {f.stat().st_size // 1024} KB" for f in OUT.iterdir()), "|", len(LT), "lights,", len(han), "hangars")

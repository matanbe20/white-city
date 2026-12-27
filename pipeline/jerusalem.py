"""Jerusalem: ground made by hand where the free height data cannot know it, and what src/jerusalem*.js needs to draw its landmarks -> tiles/jlm/landmarks.json.
Local frame of the region (see config.py): metres from beside the Dome of the Rock, heights above 400 m."""
import json, math, pickle, numpy as np, shapely, rasterio.features
from rasterio.transform import from_origin
from scipy import ndimage as nd
from osm import *
B0 = 400.
MOUNT, UPPER, PLAZA, WWALL, CITY = 5862584, 137725307, 26492734, 817206833, 5862586
ESPLANADE, PLATFORM, SQUARE = 738.0 - B0, 742.0 - B0, 721.0 - B0   # the esplanade as published (about 740 m), the platform of the Dome 4 m above it, the plaza 19 m below the top of the Western Wall
def shelf(z, m, v, r):
    """level inside m, but the last metres before its edge belong to the ground outside: the step is hidden behind the wall that is drawn there (src/jerusalem.js), instead of a slope leaning on it"""
    core = nd.distance_transform_edt(m) * r > 4.9; j, i = nd.distance_transform_edt(m, return_distances=False, return_indices=True); out = z[j, i]; return np.where(core, v, np.where(m, out, z))
STAIRS = [([(-141.4, -216.5), (-147.3, -217.6), (-152.9, -218.7), (-166.7, -221.4)], 3.6), ([(-127.2, -293.4), (-131.1, -298.5), (-134.1, -302.0), (-132.7, -310.1), (-135.9, -310.9)], 2.6)]   # the ways up from the plaza to the Jewish Quarter: mapped lines, assumed widths
def bank(f, x, y):
    """west and north of the plaza the ground stands behind a wall, with two flights of steps cut into it"""
    c = cuts(); z = np.array(f(x, y), "f8"); X, Y = np.broadcast_arrays(np.asarray(x, "f8"), np.asarray(y, "f8")); x0, y0, x1, y1 = c["pw"].bounds; k = (X > x0 - 40) & (X < x1 + 12) & (Y > y0 - 16) & (Y < y1 + 12)
    if not k.any(): return z
    P = shapely.points(X[k], Y[k]); w = z[k]; p, q0 = c["p"], c["pw"]; d = shapely.distance(q0, P); i = np.flatnonzero((d < 9) & ~shapely.contains(p, P) & (d < shapely.distance(c["prest"], P) + 1e-6))
    if len(i): q = shapely.get_coordinates(shapely.shortest_line(q0, P[i])).reshape(-1, 2, 2); v = q[:, 1] - q[:, 0]; o = q[:, 0] + v / np.maximum(d[i], 1e-6)[:, None] * 8.5; top = np.maximum(np.asarray(f(o[:, 0], o[:, 1])), w[i]); g = np.clip((d[i] - 3) / 5.5, 0, 1); w[i] = np.where(d[i] < .25, SQUARE, top * (1 - g) + w[i] * g)
    i = np.flatnonzero(shapely.contains(p, P) & (d < 9)); w[i] = SQUARE
    for l, a, e in c["st"]:
        i = np.flatnonzero(shapely.contains(a, P))
        if len(i): e1 = float(np.asarray(f(np.array([e[0]]), np.array([e[1]])))[0]); w[i] = SQUARE + (e1 - SQUARE) * shapely.line_locate_point(l, P[i], normalized=True)
    z[k] = w; return z
def step(f, x, y):
    """f(x, y), but with the terraces' edges as sharp as the walls that are drawn there: outside level until 2.35 m behind the wall, the terrace from 4.85 m on"""
    z = bank(f, x, y); X, Y = np.broadcast_arrays(np.asarray(x, "f8"), np.asarray(y, "f8")); c = cuts()
    for g, high in ((c["m"], ESPLANADE), (c["u"], PLATFORM)):
        x0, y0, x1, y1 = g.bounds; k = (X > x0) & (X < x1) & (Y > y0) & (Y < y1)
        if not k.any(): continue
        P = shapely.points(X[k], Y[k]); i = shapely.contains(g, P)
        if not i.any(): continue
        P = P[i]; e = shapely.boundary(g); q = shapely.get_coordinates(shapely.shortest_line(P, e)).reshape(-1, 2, 2); v = q[:, 1] - q[:, 0]; d = np.hypot(*v.T); n = v / np.maximum(d, 1e-6)[:, None]; o = q[:, 1] + n * 1.5; low = np.asarray(f(o[:, 0], o[:, 1])) if high == ESPLANADE else np.full(len(P), ESPLANADE)
        t = np.clip((d - 2.35) / 2.5, 0, 1); w = z[k]; w[i] = low + (high - low) * t; z[k] = w
    return z
SOUK = {26506018: 1, 26611965: 1, 291836769: 1, 123231486: 1, 362070010: 1, 508241135: 1, 277508274: 1, 290722441: 0}   # covered lanes with goods in front of the shops
def souks(W, Z, O, T, mount, city, step=2.):
    """The vaulted lanes of the Old City: every two metres the middle of the lane, its ground and the room to the walls on both sides. Lanes that run under a house or deep below the ground are left out."""
    out, done = [], None; pick = []
    for i, (g, t) in enumerate(zip(W.g, W.t)):
        k = int(W.id[i])
        if not t.get("highway") or not city.intersects(g): continue
        if k not in SOUK and not ((t.get("covered") in ("yes", "arcade") or t.get("tunnel") in ("yes", "building_passage")) and g.length > 9 and k not in (147608622, 291970362, 26492735) and not t.get("highway") in ("residential", "service") and not mount.buffer(-2).intersects(g)): continue
        pick.append((k not in SOUK, -g.length, k, g))
    for _, _, k, g in sorted(pick, key=lambda q: q[:3]):
        run = []; n = max(2, int(g.length / step)); D = np.linspace(0, g.length, n + 1); P = shapely.get_coordinates(shapely.line_interpolate_point(g, D)); d = np.gradient(P, axis=0); d /= np.hypot(*d.T)[:, None] + 1e-9; y = Z(*P.T); y = np.convolve(np.pad(y, 2, "edge"), np.ones(5) / 5, "valid")
        for p, t, v in zip(P, d, y):
            q = shapely.Point(p); h = np.array([-t[1], t[0]]); room = []
            for s in (1, -1): r = shapely.LineString([p, p + s * h * 4.6]); j = T.query(r, predicate="intersects"); room.append(min([q.distance(shapely.intersection(O[a], r)) for a in j], default=9.))
            if len(T.query(q, predicate="within")) or min(room) < .4 or max(room) > 8 and min(room) > 3.4 or done is not None and done.distance(q) < 3.2:
                if len(run) > 3: out.append(dict(goods=SOUK.get(k, 0), p=run))
                run = []; continue
            run.append([round(float(p[0]), 2), round(float(-p[1]), 2), round(float(v), 2), round(float(t[0]), 3), round(float(-t[1]), 3), *(round(min(r, 2.4) if r > 8 else r, 2) for r in room), *(int(r > 8) for r in room)])
        if len(run) > 3: out.append(dict(goods=SOUK.get(k, 0), p=run))
        done = g if done is None else shapely.union(done, g)
    print("vaulted lanes", len(out), "metres", sum(len(r["p"]) - 1 for r in out) * step); q = out[0]["p"][0]; return dict(ring=[], x=q[0], z=q[1], g=q[2], h=0, hide=[], lanes=out)
def lamps(alleys, solid):
    """lanterns of the Old City: along its alleys, over the esplanade and round the plaza. Nobody mapped them; one every 20 to 30 m is assumed"""
    A, at = _at(); city = A.g[at[CITY]]; c = cuts(); shapely.prepare(city); out = []
    for k, (g, w) in enumerate(alleys):
        if g.length < 9 or not city.intersects(g): continue
        for d in np.arange(6 + (k * 7) % 9, g.length - 1, 21):
            a, b = g.interpolate(d - .5), g.interpolate(d + .5); n = np.array([a.y - b.y, b.x - a.x]); n /= np.hypot(*n) + 1e-9; out.append((*(np.array([a.x, a.y]) + n * (w / 2 - .3) * (1 if int(d) % 2 else -1)), 2))
    x0, y0, x1, y1 = c["m"].bounds; T, G = solid
    for x in np.arange(x0, x1, 33):
        for y in np.arange(y0, y1, 33):
            p = shapely.Point(x, y)
            if c["m"].contains(p) and c["m"].exterior.distance(p) > 8 and c["u"].boundary.distance(p) > 7 and not len(T.query(p, predicate="dwithin", distance=4)): out.append((x, y, 2))
    q = max(polys(A.g[at[PLAZA]]), key=lambda g: g.area).buffer(-3); q = max(polys(q), key=lambda g: g.area).exterior; out += [(*q.interpolate(d).coords[0][:2], 0) for d in np.arange(0, q.length, 26)]
    out = np.array(out); keep = []; t = shapely.STRtree(shapely.points(out[:, :2])); gone = set()
    for i in range(len(out)):
        if i in gone: continue
        keep.append(i); gone |= set(t.query(shapely.Point(out[i, :2]), predicate="dwithin", distance=11).tolist())
    print("lanterns of the Old City", len(keep)); return [tuple(v) for v in out[keep]]
_c = {}
def cuts():
    """lines along which the ground is cut into pieces, so that no triangle spans the terrace's wall"""
    if not _c:
        A, at = _at(); m = max(polys(A.g[at[MOUNT]]), key=lambda q: q.area); u = A.g[at[UPPER]]; _c["edge"] = shapely.union_all([m.boundary, u.boundary]); _c["r"] = [shapely.Polygon(m.exterior).buffer(o) for o in (-.1, -2.3, -5.)] + [u.buffer(o) for o in (-.1, -2.3, -5.)]; _c["m"], _c["u"] = shapely.Polygon(m.exterior), u
        p = max(polys(A.g[at[PLAZA]]), key=lambda q: q.area); e = p.exterior; cut = lambda q: e.project(shapely.Point(q)); s = shapely.segmentize(e, 1.); on = np.array([shapely.Point(q) for q in s.coords[:-1]]); xy = np.array(s.coords[:-1]); west = (xy[:, 0] < -106.5) | (xy[:, 1] > -210) & (xy[:, 0] < -83)   # the walled part of its edge: west and north
        seg = np.array([shapely.LineString([a, b]) for a, b in zip(xy, np.roll(xy, -1, 0))]); two = west & np.roll(west, -1); _c["p"], _c["pw"], _c["prest"] = p, shapely.line_merge(shapely.union_all(seg[two])), shapely.union_all(seg[~two])
        _c["st"] = [(l := shapely.LineString(q), l.buffer(w / 2, cap_style="flat", join_style="mitre"), q[-1]) for q, w in STAIRS]; _c["edge"] = shapely.union_all([_c["edge"], _c["pw"], *[a.boundary for _, a, _ in _c["st"]]]); _c["r"] += [p, p.buffer(.3)] + [a for _, a, _ in _c["st"]]
        way = [g for k, g in zip(layer("line").id, layer("line").g) if int(k) == 29256018]
        if way and 900158063849 in at: _c["edge"] = shapely.union_all([_c["edge"], shapely.intersection(way[0].buffer(6), shapely.union_all([A.g[at[k]] for k in (158063849, 900158063849)]).convex_hull).boundary])   # small pieces of ground along the shops of Mamilla
        for g in (*_c["r"], _c["m"], _c["u"], _c["pw"], _c["prest"]): shapely.prepare(g)
    return _c
def terrace(B):
    """houses on the esplanade are low; the atlas mixes them up with the walls below"""
    c = cuts(); P = np.array([o["c"] for o in B], object); k = np.flatnonzero(shapely.contains(c["m"], P))
    for i in k: B[i]["gz"] = PLATFORM if shapely.contains(c["u"], P[i]) else ESPLANADE; B[i]["h"] = min(B[i]["h"], 6.5); B[i]["fl"] = min(B[i]["fl"], 2)
    print("houses on the Temple Mount", len(k)); return set(k.tolist())
def _at():
    A = layer("area"); return A, {abs(int(k)): i for i, k in enumerate(A.id)}
def ground(a, x0, y1, r=2):
    """the Temple Mount is a terrace held by walls: level inside, steep outside. Height models smear it into a hill"""
    A, at = _at(); a = a.copy()
    if MOUNT not in at: return a
    H, W = a.shape; m = shapely.Polygon(A.g[at[MOUNT]].geoms[0].exterior if A.g[at[MOUNT]].geom_type != "Polygon" else A.g[at[MOUNT]].exterior); X0, Y0, X1, Y1 = m.buffer(90).bounds; j0, j1, i0, i1 = int((X0 - x0) / r), int((X1 - x0) / r), int((y1 - Y1) / r), int((y1 - Y0) / r); s = np.s_[i0:i1, j0:j1]; z = a[s]; tr = from_origin(x0 + j0 * r - r / 2, y1 - i0 * r + r / 2, r, r); ras = lambda g: rasterio.features.rasterize([(q, 1) for q in g], z.shape, transform=tr, dtype="u1").astype(bool)
    X, Y = np.meshgrid(x0 + (np.arange(j0, j1)) * r, y1 - np.arange(i0, i1) * r); inn, up, pl = ras([m]), ras([A.g[at[UPPER]]]), ras([A.g[at[PLAZA]]]); d = nd.distance_transform_edt(~inn) * r
    # the foot of the outer walls: falling from the north to the southern corners
    foot = np.where(X > 160, np.interp(Y, [-300, -200, -60, 60, 180], [706, 716, 724, 727, 731]), np.where(Y < -285, np.interp(X, [-50, 60, 240], [718, 714, 705]), np.interp(Y, [-330, -200, -150, 0, 150], [719, 721, 731, 736, 741]))) - B0
    R = pickle.load(open(WORK / "roads.pkl", "rb")); st = ras([shapely.buffer(shapely.linestrings(q["xyz"][:, :2]), q["w"] / 2 + 2) for q in R if q["k"] >= 1 and not q["br"] and len(q["xyz"]) > 1]); keep = np.clip(nd.distance_transform_edt(~st) * r / 14, 0, 1)
    low = np.minimum(z, foot + np.maximum(d - 22, 0) * .6); t = np.clip(1 - (d - 24) / 40, 0, 1) * keep; z = z + (low - z) * np.where(d > 0, t, 0)
    dp = nd.distance_transform_edt(~pl) * r; k = np.clip(1 - dp / 7, 0, 1); z = np.where(inn, z, z + (SQUARE - z) * k); z = shelf(shelf(z, inn, ESPLANADE, r), up, PLATFORM, r); a[s] = z
    s = [g for k, g in zip(layer("line").id, layer("line").g) if int(k) == 29256018]
    if s:   # the street of Mamilla lies level between its shops, though the hill falls across it
        g = s[0]; X0, Y0, X1, Y1 = g.buffer(14).bounds; j0, j1, i0, i1 = int((X0 - x0) / r), int((X1 - x0) / r), int((y1 - Y1) / r), int((y1 - Y0) / r); w = a[i0:i1, j0:j1]; X, Y = np.meshgrid(x0 + np.arange(j0, j1) * r, y1 - np.arange(i0, i1) * r); P = shapely.points(X, Y); d = shapely.distance(g, P); D = np.arange(0, g.length, 2.); c = shapely.get_coordinates(shapely.line_interpolate_point(g, D)); zl = nd.uniform_filter1d(a[np.round((y1 - c[:, 1]) / r).astype(int), np.round((c[:, 0] - x0) / r).astype(int)].astype("f8"), 15, mode="nearest"); lv = np.interp(shapely.line_locate_point(g, P), D, zl); t = np.clip((d - 8.3) / 4, 0, 1); near = shapely.distance(shapely.union_all([A.g[at[k]] for k in (158063849, 900158063849, 21816834) if k in at]), P); t = np.maximum(t, np.clip((near - 6) / 8, 0, 1)); a[i0:i1, j0:j1] = lv * (1 - t) + w * t
    print("Temple Mount levelled", round(m.area / 1e4, 1), "ha, platform", round(A.g[at[UPPER]].area / 1e4, 1), "ha, plaza", round(A.g[at[PLAZA]].area / 1e4, 2), "ha"); return a
# name in src/jerusalem*.js: outlines of the map it is drawn from. Everything that stands inside them is replaced
SITES = dict(domerock=[4709536], aqsa=[280309331], ascdome=[137729566], sepulchre=[1022672085], hurva=[45081545], dormition=[3925223], citadel=[136164], redeemer=[29268902], allnations=[137729554], magdalene=[280347366], saviour=[106249447], christchurch=[126755060], stanne=[126864879], ascension=[156839219], voznesensky=[192383786], gallicantu=[376137590], flevit=[280345343], absalom=[137729556], notredame=[55496091],
    knesset=[551414758], court=[7116646], library=[1056806872], shrine=[136009915], binyanei=[92671534], mamilla=[158063849, 900158063849, 21816834], cbs=[119441769], navon=[5963179], greatsyn=[119441045], ymca=[44169052], kingdavid=[38548747], trinity=[29881867], generali=[155220501], cityhall=[4709578], belz=[156059468], market=[44123755], teddy=[13419132, 36273995], arena=[277019172], tolerance=[1005788918], holylandtower=[183055405], bankisrael=[684093608], augusta=[5377902], davidson=[414843107], goldengate=[291836693])
KEEP = {"citadel", "market", "arena", "holylandtower", "davidson", "bankisrael", "notredame", "tolerance", "cityhall", "kingdavid", "ymca", "augusta"}   # stays as the block it is; the model only adds to it
SPOTS = dict(windmill=343653197, rehaviamill=1686243685, menorah=712772918, davidka=2925280014)
GATES = dict(jaffa=(561157424, 0), newgate=(561085431, 0), damascus=(616186088, 1), herod=(291746174, 1), lions=(288395731, 1), dung=(29944308, 0), zion=(5003920348, 0), tanners=(5003920349, 0))
WALLS = (137726904, 391433907, 391433911, 391433919, 511655205, 511655207, 137726908, 1080613976)
def ring(g): p = max(polys(g), key=lambda q: q.area); p = shapely.geometry.polygon.orient(shapely.simplify(p, .12), 1.0); return [[round(x, 2), round(-y, 2)] for x, y in np.asarray(p.exterior.coords)[:-1, :2]]
def model(Z, O, by, A):
    L, at = _at(); P, W = layer("point"), layer("line"); T = shapely.STRtree(O); oa = shapely.area(O); out = {}; z1 = lambda x, y: round(float(Z(np.array([x]), np.array([y]))[0]), 2)
    def rec(g, hide=(), **k): c = g.centroid; q = shapely.get_coordinates(shapely.segmentize(g, 4)); z = Z(q[:, 0], q[:, 1]); return dict(ring=ring(g) if g.area > 0 else [], x=round(c.x, 2), z=round(-c.y, 2), g=round(float(np.median(z)), 2), lo=round(float(z.min()), 2), hi=round(float(z.max()), 2), h=0, hide=list(hide), **k)
    for n, ids in SITES.items():
        G = [L.g[at[i]] for i in ids if i in at]
        if len(G) < len(ids): print("not found", n); continue
        u = shapely.union_all(G); q = T.query(u, predicate="intersects"); inside = [int(i) for i in q if shapely.area(shapely.intersection(O[i], u)) > .5 * oa[i]]; out[n] = rec(max(polys(G[0]), key=lambda p: p.area), [] if n in KEEP else inside); out[n]["r"] = [ring(p) for g in G for p in polys(g) if p.area > 8]; out[n]["at"] = inside; out[n]["top"] = [A[i]["top"] for i in inside]; out[n]["holes"] = [ring(shapely.Polygon(h)) for g in G for p in polys(g) for h in p.interiors if shapely.Polygon(h).area > 20]
    for n, k in SPOTS.items():
        for i in np.nonzero(P.id == k)[0]: p = P.g[i]; out[n] = dict(ring=[], x=round(p.x, 2), z=round(-p.y, 2), g=z1(p.x, p.y), h=0, hide=[int(j) for j in T.query(p.buffer(1), predicate="intersects") if oa[j] < 160])
    # the walls of the Old City: line, ground on either side, crown; openings at the gates
    lines_ = {int(k): W.g[i] for i, k in enumerate(W.id) if int(k) in WALLS}; city = shapely.Polygon(L.g[at[CITY]].exterior if L.g[at[CITY]].geom_type == "Polygon" else max(polys(L.g[at[CITY]]), key=lambda p: p.area).exterior); shapely.prepare(city); gates = {}
    for n, (k, area) in GATES.items(): i = np.nonzero(L.id == k)[0] if area else np.nonzero(P.id == k)[0]; gates[n] = (L.g[i[0]].centroid if area else P.g[i[0]]) if len(i) else None
    Q = []
    for g in lines(shapely.line_merge(shapely.MultiLineString([shapely.get_coordinates(v) for v in lines_.values()]))):
        s = np.unique(np.r_[np.arange(0, g.length, 3.), [g.project(shapely.Point(c)) for c in g.coords], g.length]); s = s[np.r_[True, np.diff(s) > .4]]; c = shapely.get_coordinates(shapely.line_interpolate_point(g, s)); d = np.gradient(c, axis=0); d /= np.hypot(*d.T)[:, None] + 1e-9; n = np.column_stack([-d[:, 1], d[:, 0]]); side = np.where(shapely.contains_xy(city, *(c + n * 4).T), 1, -1)[:, None]; side = np.sign(np.median(side)) or 1; i, o = Z(*(c + n * side * 4).T), Z(*(c - n * side * 4).T); top = np.maximum(np.maximum(i + 7.5, o + 10.5), np.minimum(o + 14, i + 11)); w = 9; top = nd.uniform_filter1d(nd.maximum_filter1d(top, w, mode="nearest"), w, mode="nearest"); top = np.round(top / 1.2) * 1.2
        Q.append(dict(p=[[round(float(v), 2) for v in (x, -y, min(a, b) - 1.2, t, a)] for (x, y), a, b, t in zip(c, i, o, top)], inn=int(side)))   # inn: the town lies to the left (1) or right of the line's direction
    out["citywalls"] = dict(ring=[], x=-250, z=150, g=0, h=0, hide=[], w=Q, gates={n: [round(p.x, 2), round(-p.y, 2), z1(p.x, p.y)] for n, p in gates.items() if p is not None})
    for n in ("damascus", "herod", "lions"): out["citywalls"]["hide"] += [int(i) for i in T.query(L.g[at[GATES[n][0]]], predicate="intersects") if shapely.intersection(O[i], L.g[at[GATES[n][0]]]).area > .5 * oa[i]]
    if at.get(GATES["damascus"][0]): out["citywalls"]["dam"] = ring(L.g[at[GATES["damascus"][0]]])
    # the Temple Mount: retaining walls, platform, gates and arcades; what the map calls buildings there are walls
    m = max(polys(L.g[at[MOUNT]]), key=lambda p: p.area); e = shapely.Polygon(m.exterior); c = shapely.get_coordinates(shapely.segmentize(shapely.simplify(e, 1.5), 6)); q = shapely.geometry.polygon.orient(shapely.Polygon(c), 1.); c = shapely.get_coordinates(q)[:-1]; d = np.roll(c, -1, 0) - np.roll(c, 1, 0); d /= np.hypot(*d.T)[:, None]; o = c + np.column_stack([d[:, 1], -d[:, 0]]) * 5; zo = Z(*o.T)
    skin = [i for i in range(len(L.id)) if L.t[i].get("building") == "wall" and L.g[i].distance(e) < 6] + [at[k] for k in (291836677, 291836685, 291836686, 291836687, 291836688, 291836689, 291836690, 291836692, 291836695, 291836716, 508175929, 620130982) if k in at]; hide = sorted({int(j) for i in skin for j in T.query(L.g[i], predicate="intersects") if shapely.intersection(O[j], L.g[i]).area > .5 * oa[j]})
    cm = cuts()["m"]
    for j in T.query(cm, predicate="contains"):   # free-standing arches and stairs that the map draws as buildings
        b = shapely.minimum_rotated_rectangle(O[j]); e = shapely.get_coordinates(b); w = sorted((math.dist(e[0], e[1]), math.dist(e[1], e[2])))
        if w[0] < 4.2 and w[1] > 2.2 * w[0] and int(j) not in hide: hide.append(int(j))
    out["mount"] = dict(ring=[], x=60, z=70, g=ESPLANADE, up=PLATFORM, sq=SQUARE, h=0, hide=hide, edge=[[round(float(x), 2), round(float(-y), 2), round(float(v), 2)] for (x, y), v in zip(c, zo)], plat=ring(L.g[at[UPPER]]), gates=[[round(L.g[at[k]].centroid.x, 2), round(-L.g[at[k]].centroid.y, 2)] for k in (291836677, 291836685, 291836687, 291836688, 291836689, 291836690, 291836695, 291836716, 620130982) if k in at], west=ring(L.g[at[WWALL]]), plaza=ring(L.g[at[PLAZA]]))
    # the walls round the plaza and beside its stairs: x, z, foot, top
    c = cuts(); runs = []; free = shapely.union_all([a for _, a, _ in c["st"]])
    for g in shapely.get_parts(shapely.difference(c["pw"], free.buffer(.05))):
        if g.length < 1: continue
        q = shapely.get_coordinates(shapely.segmentize(g, 2.5));
        e = []
        for p in q: a = shapely.Point(p).buffer(1.1).difference(c["p"].buffer(.5)).difference(free); o = a.representative_point() if not a.is_empty else shapely.Point(p); e.append([round(float(p[0]), 2), round(float(-p[1]), 2), SQUARE, z1(o.x, o.y)])
        runs.append(e)
    for l, a, _ in c["st"]:
        for s in (1, -1):
            for g in shapely.get_parts(shapely.difference(l.offset_curve(s * (a.area / l.length / 2 + .12)), c["p"])):
                if g.length < 1: continue
                e = []
                for p in shapely.get_coordinates(shapely.segmentize(g, 1.5)): v = shapely.Point(p); t = l.interpolate(l.project(v)); o = np.array([p[0] - t.x, p[1] - t.y]); o = p + o / (np.hypot(*o) + 1e-9) * .7; e.append([round(float(p[0]), 2), round(float(-p[1]), 2), z1(t.x, t.y), z1(*o)])
                h = [p[3] for p in e]; [p.__setitem__(3, round(max(h[max(0, n - 1):n + 2]) if p[3] < p[2] + .3 else float(np.median(h[max(0, n - 2):n + 3])), 2)) for n, p in enumerate(e)]; runs.append(e)
    out["plazawall"] = dict(ring=[], x=-135, z=250, g=SQUARE, h=0, hide=[], runs=runs); print("walls round the plaza", [len(r) for r in runs], "highest", round(max(q[3] - q[2] for r in runs for q in r), 1))
    way = [g for k, g in zip(W.id, W.g) if int(k) == 29256018]
    if way and "mamilla" in out:
        g = way[0]; e = shapely.union_all([L.g[at[k]] for k in (158063849, 900158063849)]).convex_hull; D = np.arange(0, g.length, 3.); c = shapely.get_coordinates(shapely.line_interpolate_point(g, D)); t = np.gradient(c, axis=0); t /= np.hypot(*t.T)[:, None]; y = Z(*c.T); hall = shapely.contains_xy(e.buffer(-2), *c.T); out["mamilla"]["line"] = [[round(float(v), 2) for v in (p[0], -p[1], h, q[0], -q[1])] for p, q, h, o in zip(c, t, y, hall) if o]; out["mamilla"]["w"] = 5.2; print("Mamilla", len(out["mamilla"]["line"]), "steps of 3 m, street", y[hall].min().round(1), y[hall].max().round(1), "tops", out["mamilla"]["top"], "station", out["cbs"]["top"], out["cbs"]["lo"], out["cbs"]["hi"])
    out["souks"] = souks(W, Z, O, T, shapely.Polygon(m.exterior), L.g[at[CITY]])
    # Mahane Yehuda: a place for a stall every few metres, with the room there is on either side
    M = {263066823: 1, 263064567: 0, 44088311: 0, 44088313: 0, 44088320: 0, 44360331: 0, 44360344: 0, 263066467: 0, 366318541: 1}; U = {k: g for i, g in enumerate(W.g) if (k := int(W.id[i])) in M}; U[366318541] = shapely.LineString([(-2098., 702.), (-2101., 735.), (-2104.5, 775.)]); st = []
    for k, g in U.items():
        others = shapely.union_all([q for j, q in U.items() if j != k])
        for d in np.arange(2.5, g.length - 2, 3.3):
            p, q = g.interpolate(d), g.interpolate(min(d + .5, g.length)); t = np.array([q.x - p.x, q.y - p.y]); t /= np.hypot(*t) + 1e-9; n = np.array([-t[1], t[0]]); w = []
            if p.distance(others) < 4: continue
            for s in (1, -1): r = shapely.LineString([(p.x, p.y), tuple(np.array([p.x, p.y]) + s * n * 5)]); j = T.query(r, predicate="intersects"); w.append(round(min([p.distance(shapely.intersection(O[a], r)) for a in j], default=5.), 2))
            st.append([round(p.x, 2), round(-p.y, 2), z1(p.x, p.y), round(float(t[0]), 3), round(float(-t[1]), 3), *w, M[k]])
    if "ymca" in out and 546089880 in at: g = L.g[at[546089880]]; out["ymca"]["hide"] = sorted({int(i) for i in T.query(g, predicate="intersects") if shapely.area(shapely.intersection(O[i], g)) > .6 * oa[i]})   # the tower has a model of its own
    if "market" in out: out["market"]["stalls"] = st; print("market stalls", len(st))
    # the bridge of strings: the two tracks and the footpath of its deck
    R = pickle.load(open(WORK / "roads.pkl", "rb")); b = {k: [[round(float(v), 2) for v in (x, -y, z)] for x, y, z in r["xyz"]] for r in R for k, i in (("a", 75517167), ("b", 255019640), ("walk", 397713632)) if r["id"] == i}
    if len(b) == 3: out["chords"] = dict(ring=[], x=-3300, z=-1110, g=z1(-3300, 1110), h=0, hide=[], **b)
    else: print("not found: the bridge", list(b))
    # platforms of the light rail, as long strips
    S = []; tr = shapely.union_all([W.g[i] for i in W.sel(lambda t: t.get("railway") == "light_rail")])
    for l, i in [(W, i) for i in W.sel(lambda t: t.get("railway") == "platform")] + [(L, i) for i in L.sel(lambda t: t.get("railway") == "platform")]:
        g = l.g[i]; t = l.t[i]
        if g.distance(tr) > 12 or t.get("tunnel") == "yes" or num0(t.get("layer")) < 0: continue
        r = np.asarray(shapely.minimum_rotated_rectangle(g.buffer(.05)).exterior.coords)[:4, :2]; u, v = r[1] - r[0], r[2] - r[1]; a, w = (u, np.hypot(*v)) if np.hypot(*u) > np.hypot(*v) else (v, np.hypot(*u)); ln = np.hypot(*a); a = a / ln; c = r.mean(0)
        if not 20 < ln < 110: continue
        near = shapely.shortest_line(shapely.Point(c), tr).coords[1]; f = np.array(near) - c; off = np.hypot(*f); n = np.array([-a[1], a[0]]); sd = 1 if f @ n > 0 else -1; wd = min(max(w, 2.6), 5.); c = c if w > 2 else np.array(near) - n * sd * (1.42 + wd / 2); q = [c + a * k for k in np.linspace(-ln / 2, ln / 2, 9)]; zz = [z1(*p) for p in q]
        S.append(dict(x=round(c[0], 2), z=round(-c[1], 2), a=[round(a[0], 4), round(-a[1], 4)], l=round(ln, 1), w=round(wd, 2), s=int(sd), y=zz, n=[t.get("name:en", ""), t.get("name:he", t.get("name", ""))]))
    # minarets and bell towers wherever the map has one; the famous ones are drawn with their church
    Tw = []
    for l in (P, L):
        for i in l.sel(lambda t: t.get("tower:type") in ("minaret", "bell_tower") or t.get("man_made") == "minaret"):
            p = l.g[i].centroid; Tw.append([round(p.x, 2), round(-p.y, 2), z1(p.x, p.y), int(l.t[i].get("tower:type") == "bell_tower"), num0(str(l.t[i].get("height", 0)).split()[0]), round(math.sqrt(l.g[i].area), 1)])
    out["towers"] = dict(ring=[], x=0, z=0, g=0, h=0, hide=[], at=Tw); print("minarets and bell towers", len(Tw))
    # the graves of the Mount of Olives and Har HaMenuchot: rows along the slope
    Gr = []; dice = np.random.default_rng(8)
    for i in L.sel(lambda t: t.get("landuse") == "cemetery" and t.get("religion") == "jewish"):
        g = L.g[i]; x0, y0, x1, y1 = g.bounds; near = g.centroid.distance(shapely.Point(400, -350)) < 700
        if g.area < 1500: continue
        s = 2.9 if near else 4.6; X, Y = np.meshgrid(np.arange(x0, x1, s), np.arange(y0, y1, s * 1.05)); q = np.column_stack([X.ravel(), Y.ravel()]); q = q[shapely.contains_xy(shapely.buffer(g, -1.5), *q.T)]; q = q[dice.random(len(q)) < .86]; q = np.delete(q, np.unique(T.query(shapely.points(q), predicate="dwithin", distance=1.2)[0]), 0); Gr.append(np.column_stack([q + dice.uniform(-.25, .25, q.shape), Z(*q.T)]))
    R3 = [r for r in R if len(r["xyz"]) > 1]; Rt = shapely.STRtree([shapely.buffer(shapely.linestrings(r["xyz"][:, :2]), r["w"] / 2 + .8) for r in R3]); Gr = np.concatenate(Gr) if Gr else np.zeros((0, 3)); Gr = np.delete(Gr, np.unique(Rt.query(shapely.points(Gr[:, :2]), predicate="within")[0]), 0); (OUT / "graves.bin").write_bytes(np.round(Gr[:, [0, 2, 1]] * [3, 50, -3]).astype("<i2").tobytes()); print("graves", len(Gr))
    # the Wohl Rose Park: beds along its paths. That it is full of roses is known, where each bed lies is assumed
    park = L.g[at[44288303]] if 44288303 in at else None; beds = []
    if park is not None:
        near = [g for g, t in zip(W.g, W.t) if t.get("highway") and g.intersects(park)]; no = shapely.union_all([g.buffer(1.7) for g in near] + [g.buffer(1) for g, t in zip(L.g, L.t) if t.get("natural") == "water" and g.intersects(park)] + [O[i].buffer(1.5) for i in T.query(park, predicate="intersects")]); shapely.prepare(no); inner = park.buffer(-3); done = []
        for k, g in enumerate(near):
            for d in np.arange(6, g.length - 5, 10.5):
                a, b = g.interpolate(d - 1), g.interpolate(d + 1); v = np.array([b.x - a.x, b.y - a.y]); v /= np.hypot(*v) + 1e-9
                for s in (1, -1):
                    c = np.array([a.x + b.x, a.y + b.y]) / 2 + np.array([-v[1], v[0]]) * s * 3.1; r = shapely.Polygon([c + v * 3.6 + np.array([-v[1], v[0]]) * 1.0, c - v * 3.6 + np.array([-v[1], v[0]]) * 1.0, c - v * 3.6 - np.array([-v[1], v[0]]) * 1.0, c + v * 3.6 - np.array([-v[1], v[0]]) * 1.0])
                    if inner.contains(r) and not no.intersects(r) and not any(r.intersects(q) for q in done): done.append(r); beds.append([round(c[0], 1), round(-c[1], 1), z1(*c), round(math.atan2(v[1], v[0]), 2), k * 3 % 7])
    # flower beds elsewhere (the forecourt of the Knesset has the largest): grass with a border of flowers just inside its edge
    for g, t in zip(L.g, L.t):
        if t.get("landuse") != "flowerbed" or g.area < 150 or not np.hypot(g.centroid.x + 1800, g.centroid.y) < 3500: continue
        for p in polys(g.buffer(-1.6)):
            e = p.exterior
            for d in np.arange(4, e.length - 3, 8.6):
                a, b, c = e.interpolate(d - 3.6), e.interpolate(d + 3.6), e.interpolate(d); v = np.array([b.x - a.x, b.y - a.y]); w = np.hypot(*v)
                if w > 7: v /= w; beds.append([round(c.x, 1), round(-c.y, 1), z1(c.x, c.y), round(math.atan2(v[1], v[0]), 2), int(d) % 7])
    out["roses"] = dict(ring=[], x=-2973, z=-105, g=0, h=0, hide=[], beds=beds); print("rose beds", len(beds))
    out["graves"] = dict(ring=[], x=0, z=0, g=0, h=0, hide=[], n=len(Gr))
    out["tramstops"] = dict(ring=[], x=-1500, z=-500, g=0, h=0, hide=[], p=S); print("tram platforms", len(S)); return out
def num0(v):
    try: return float(v)
    except (TypeError, ValueError): return 0.

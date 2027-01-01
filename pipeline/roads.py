"""Streets from OpenStreetMap centrelines: widths, heights that respect bridges, and the terrain fitted to them.
-> work/roads.pkl (segments with heights, decks), work/dem.npy + dem.json (2 m bare ground that meets every street)"""
import json, math, pickle, sys, time, numpy as np, shapely, rasterio, rasterio.features
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from scipy import ndimage as nd, sparse as sp
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
from osm import *
CLASS = {"motorway": 6, "trunk": 5, "primary": 4, "secondary": 3, "tertiary": 2, "unclassified": 1, "residential": 1, "living_street": 1, "road": 1, "service": 0}
def fits(n, w, p, one):
    """no more lanes than have 2.3 m each"""
    use = w - 2.05 * p; return min(n, max(1, int(use / 2.3 + .15))) if one else min(n, max(1, 2 * int(use / 4.6 + .15)))
def num(v, d=0):
    try: return float(str(v).split(";")[0].split()[0])
    except (ValueError, IndexError, AttributeError): return d
def kind(t): h = t.get("highway", ""); return CLASS.get(h.replace("_link", ""), -1)
def width(t):
    """carriageway width between kerbs (m), with kerbside parking where such streets have it here; the parked sides"""
    k, link, one = kind(t), t["highway"].endswith("_link"), t.get("oneway") in ("yes", "1", "-1") or t["highway"].startswith("motorway") or t.get("junction") == "roundabout"
    if num(t.get("width")) > 2.4: return num(t["width"]), 0
    n = int(num(t.get("lanes"))) or (1 if link else {6: 3, 5: 3, 4: 2, 3: 2, 2: 1, 1: 1, 0: 1}[k] * (1 if one else 2 if k > 0 else 1))
    if k == 6: return n * 3.6 + (2.4 if link else 3.6), 0
    if k == 5: return n * 3.5 + 1.6, 0
    if k >= 3: return n * 3.25 + .8, 0
    if k == 0: return {"parking_aisle": 5.4, "driveway": 3.4}.get(t.get("service"), 4.2), 0
    no = all(t.get(f"parking:{s}", "") in ("no", "separate") for s in ("left", "right")) or t.get("parking:both") in ("no", "separate"); p = 0 if no or t.get("junction") == "roundabout" else 2 if n <= 2 else 0
    return (n * 3.05 + p * 2.05 + (.4 if n == 1 else 0)) * (.88 if k < 3 and p == 2 else 1), p   # .88: what 500 streets with surveyed lamps and trees on both kerbs measure
def base_dem():
    x0, y0, x1, y1 = box(CONTEXT); x0, y0, x1, y1 = (math.floor(x0 / 512) * 512 - 512, math.floor(y0 / 512) * 512 - 512, math.ceil(x1 / 512) * 512 + 512, math.ceil(y1 / 512) * 512 + 512); W, H = (x1 - x0) // 2 + 1, (y1 - y0) // 2 + 1
    with rasterio.open(RAW / "gedtm.tif") as r: a = r.read(1).astype("f4"); a = np.where(a > 1e6, np.nan, a); tr, crs = r.transform, r.crs
    wet = ~np.isfinite(a); i = nd.distance_transform_edt(wet, return_distances=False, return_indices=True); a = a[i[0], i[1]]
    out = np.zeros((H, W), "f4"); reproject(a, out, src_transform=tr, src_crs=crs, dst_transform=from_origin(x0 + OX - 1, y1 + OY + 1, 2, 2), dst_crs=CRS, resampling=Resampling.cubic_spline)
    out -= SHIFT[2] if JLM else 0   # heights are counted from the region's own level
    low = no_towers(out, x0, y1); out = (lambda a, *_: a if JLM else dug(a, *_))(low - np.maximum(low - no_roofs(low, x0, y1) - np.maximum(out - low, 0), 0), x0, y1);   # what was taken off for a tower is not taken off again for its roof
    import tayelet; out = survey(nd.gaussian_filter(out, 9), x0, y1); return tayelet.lift(out if JLM else terminal(out, x0, y1), x0, y1), x0, y1   # 18 m: the 30 m model carries bumps the size of buildings
def terminal(a, x0, y1, at=(8700, -9080, 9720, -7900)):
    """The global model holds Terminal 3 of the airport, its concourses and car parks as hills of up to 18 m: take off whatever is narrower than 300 m and stands out of the ground around it."""
    c0, r1, c1, r0 = int((at[0] - x0) / 2), int((y1 - at[1]) / 2), int((at[2] - x0) / 2), int((y1 - at[3]) / 2); p = a[r0:r1, c0:c1]; q = p[::4, ::4]; y, x = np.ogrid[-19:20, -19:20]; low = nd.grey_opening(q, footprint=x * x + y * y <= 361, mode="nearest")
    d = nd.gaussian_filter(np.minimum(low + .4 - q, 0), 3); h, w = q.shape; i, j = np.mgrid[0:h, 0:w]; e = np.clip(np.minimum(np.minimum(i, h - 1 - i), np.minimum(j, w - 1 - j)) / 12, 0, 1); d = d * e * e * (3 - 2 * e); i, j = np.mgrid[0:p.shape[0], 0:p.shape[1]].astype("f4") / 4
    a[r0:r1, c0:c1] = p + nd.map_coordinates(d.astype("f4"), [i, j], order=1, mode="nearest"); print("ground at the airport's terminal lowered by up to", round(-float(d.min()), 1)); return a
def dug(a, x0, y1, pit=(500, 125, 705, 372)):
    """Rabin Square was a pit with heaps of earth (light rail works) when the satellites passed: stretch the ground between the streets around it"""
    c0, r1, c1, r0 = int((pit[0] - x0) / 2), int((y1 - pit[1]) / 2), int((pit[2] - x0) / 2), int((y1 - pit[3]) / 2); p = a[r0:r1, c0:c1].copy(); s = p.copy(); p[1:-1, 1:-1] = np.median(np.r_[p[0], p[-1], p[:, 0], p[:, -1]])
    for _ in range(12000): p[1:-1, 1:-1] = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4
    print("Rabin Square levelled, moved by", np.percentile(p - s, [1, 50, 99]).round(1), "to", np.percentile(p, [0, 50, 100]).round(1)); a[r0:r1, c0:c1] = p; return a
def no_towers(a, x0, y1):
    """The satellites behind the global model saw the roofs of tall buildings: there it is up to 18 m too high. Bridge those spots from the ground around them, and only ever downwards."""
    L = layer("area"); K = L.sel(lambda t: (t.get("building") or t.get("building:part")) and max(num(t.get("height")), num(t.get("building:levels")) * 3.5) > 45); q = 4; b = a[::q, ::q]; h, w = b.shape
    m = rasterio.features.rasterize(((shapely.buffer(L.g[k], 60), 1) for k in K), (h, w), transform=from_origin(x0 - q, y1 + q, 2 * q, 2 * q), dtype="u1").astype(bool); f = np.zeros((h, w)); n = np.zeros((h, w))
    for s in (6, 14, 35): g = nd.gaussian_filter(np.where(m, 0, 1.), s); v = nd.gaussian_filter(np.where(m, 0, b), s); c = g * (1 - np.minimum(n, 1)); f += c * v / np.maximum(g, 1e-9); n += c   # near ground first, farther ground where there is none
    d = np.where(m, np.minimum(f / np.maximum(n, 1e-9) - b, 0), 0); d = nd.gaussian_filter(d, 2); y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype("f4") / q; print("tall buildings", len(K), "ground lowered by up to", round(-float(d.min()), 1)); return a + nd.map_coordinates(d.astype("f4"), [y, x], order=1, mode="nearest")
def no_roofs(a, x0, y1):
    """The global model also saw a part of the ordinary roofs: it lies higher the more of the ground is built over. How much is read from the model itself (steps between built and open ground at up to 128 m); against 2 m surveyed ground in Tel Aviv the mean error falls from 2.5 to 1.4 m."""
    import pyarrow.parquet as pq; q = 8; b = a[::q, ::q].astype(float); h, w = b.shape; k = 4; r = 2 * q / k; L = layer("area"); t = pq.read_table(RAW / "gba.parquet", columns=["wkb"]); g = shapely.transform(shapely.from_wkb(np.array(t["wkb"].to_pylist(), object)), lambda c: c - (OX, OY))
    G = [L.g[i] for i in L.sel(lambda t: t.get("building", "no") not in ("no", "roof", "construction", "demolished"))] + list(g); m = rasterio.features.rasterize(((s, 1) for s in G if not s.is_empty), (h * k, w * k), transform=from_origin(x0 - r / 2, y1 + r / 2, r, r), dtype="u1")
    c = nd.gaussian_filter(m.reshape(h, k, w, k).mean((1, 3)), 3); land = b > 2; hp = lambda v: v - nd.gaussian_filter(v, 8); x, y = hp(c)[land], hp(b)[land]; s = float((x * y).sum() / (x * x).sum()); d = -np.clip(s, 0, 14) * c; d = np.maximum(d, np.minimum(1.5 - b, 0))   # never below the shore
    i, j = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype("f4") / q; print("ground lowered where houses stand: metres at full cover", round(s, 1), "on average in built-up places", round(-float(d[c > .15].mean()), 1)); return a + nd.map_coordinates(d.astype("f4"), [i, j], order=1, mode="nearest")
def survey(a, x0, y1):
    """The global model runs about 2 m high in the built-up city. Where the municipality measured the ground at a building, bend it to those levels."""
    from muni_read import MUNI, buildings
    if not MUNI: return a
    g, A = buildings(); c = shapely.get_coordinates(shapely.centroid(g)); lo = np.array([np.nan if v.get("min_height") in (None, "") else float(v["min_height"]) for v in A]); ok = np.isfinite(lo) & (lo > .5) & (lo < 95); c, lo = c[ok], lo[ok]
    q = cKDTree(c).query(c, 9)[1][:, 1:]; ok = np.abs(lo - np.median(lo[q], 1)) < 2; c, lo = c[ok], lo[ok]; r = lo - Dem(a, x0, y1)(*c.T); reg = np.median(r[cKDTree(c).query(c, 60)[1]], 1); ok = (r < 12) & (r > -45) & (r - reg < 4.5);   # levels measured on a podium's roof make a false hill; the global model itself has hills where towers stand
    c, r = c[ok], r[ok]; k = 8; h, w = a.shape[0] // (k // 2) + 1, a.shape[1] // (k // 2) + 1
    i, j = np.clip(((y1 - c[:, 1]) / k).astype(int), 0, h - 1), np.clip(((c[:, 0] - x0) / k).astype(int), 0, w - 1); S, W = np.zeros((h, w)), np.zeros((h, w)); np.add.at(S, (i, j), r); np.add.at(W, (i, j), 1); out = np.zeros((h, w))
    for m, eps in ((1200, 2e-5), (400, 2e-4), (120, 2e-3), (40, 3e-3), (20, 8e-3)):   # wide to narrow: each step refines the last where there are enough points
        s, n = nd.gaussian_filter(S, m / k), nd.gaussian_filter(W, m / k); f = n / (n + eps); out = out * (1 - f) + s / np.maximum(n, 1e-12) * f
    y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype("f4") / (k / 2); d = nd.map_coordinates(out.astype("f4"), [y, x], order=1, mode="nearest"); wet = a < .3; print("ground levels used", len(r), "correction percentiles", np.percentile(d, [1, 50, 99]).round(1), "left over", np.percentile(np.abs(r - nd.map_coordinates(out, [(y1 - c[:, 1]) / k, (c[:, 0] - x0) / k], order=1)), [50, 90]).round(2), flush=True); return np.where(wet, a, np.maximum(a + d, .3)).astype("f4")
class Dem:
    def __init__(s, a, x0, y1): s.a, s.x0, s.y1 = a, x0, y1
    def __call__(s, x, y):
        a = s.a; c = np.clip((np.asarray(x, "f8") - s.x0) / 2, 0, a.shape[1] - 1.001); r = np.clip((s.y1 - np.asarray(y, "f8")) / 2, 0, a.shape[0] - 1.001); c0, r0 = c.astype(int), r.astype(int); fc, fr = c - c0, r - r0
        return (a[r0, c0] * (1 - fc) + a[r0, c0 + 1] * fc) * (1 - fr) + (a[r0 + 1, c0] * (1 - fc) + a[r0 + 1, c0 + 1] * fc) * fr
def counted(L):
    """A piece of a one-way main street the map gives no number of lanes has as many as the same street right before and after it (the fewer, if they differ; both ends must be known unless it is short)."""
    way = [i for i, t in enumerate(L.t) if kind(t) >= 3 and t.get("oneway") == "yes" and t.get("name") and not t["highway"].endswith("_link")]; end = lambda i, k: tuple(np.round(shapely.get_coordinates(L.g[i])[k, :2], 1)); out, into, n = {}, {}, {i: int(num(L.t[i].get("lanes"))) for i in way}; new = {}
    for i in way: out.setdefault((L.t[i]["name"], end(i, 0)), []).append(i); into.setdefault((L.t[i]["name"], end(i, -1)), []).append(i)
    for _ in range(6):   # several such pieces in a row
        add = {}
        for i in way:
            if n[i]: continue
            a, b = ([n[j] for j in D.get((L.t[i]["name"], end(i, k)), []) if j != i and n[j]] for D, k in ((into, 0), (out, -1)))
            if a and b or (a or b) and L.g[i].length < 60: add[i] = min(a + b)
        if not add: break
        n.update(add); new.update(add)
    return new
def network():
    L = layer("line"); x0, y0, x1, y1 = box(CONTEXT); R = []; new = counted(L); print("main streets given the lanes of their neighbours", len(new), "km", round(sum(L.g[i].length for i in new) / 1000, 1), "more than two", sum(v > 2 for v in new.values()))
    for i, t in enumerate(L.t):
        if i in new: t = {**t, "lanes": str(new[i])}
        h = t.get("highway", ""); rail = t.get("railway") in ("rail", "light_rail"); foot = h in ("footway", "pedestrian", "cycleway", "path", "steps") and t.get("bridge", "no") != "no"
        if not (kind(t) >= 0 or rail or foot) or t.get("area") == "yes" or t.get("tunnel", "no") != "no" or t.get("covered") == "yes" or h in ("construction", "proposed"): continue
        if num(t.get("layer")) < 0 and rail: continue
        g = L.g[i]; b = t.get("bridge", "no") != "no"; lay = num(t.get("layer")); w, p = (width(t) if kind(t) >= 0 else (3.4 if rail else max(2.6, num(t.get("width"), 3)), 0))
        R.append(dict(id=int(L.id[i]), g=g, t=t, k=kind(t), rail=rail, foot=foot, br=b, lay=max(lay, 1) if b else lay, w=w, p=p))
    return R
def curves(R, most=.7):
    """The map draws bends as corners between straight pieces. Each corner no other street hangs on becomes an arc that leaves the mapped line by at most .7 m, at a right angle by 2.3 m: a car cannot turn tighter."""
    import collections; C = [shapely.get_coordinates(r["g"])[:, :2] for r in R]; n = collections.Counter(p for c in C for p in map(tuple, c.round(2))); made = 0
    for r, c in zip(R, C):
        if len(c) < 3: continue
        out = [c[0]]
        for i in range(1, len(c) - 1):
            a, p, b = c[i - 1], c[i], c[i + 1]; u, v = p - a, b - p; l, m = np.hypot(*u), np.hypot(*v)
            if n[tuple(p.round(2))] > 1 or min(l, m) < .8: out.append(p); continue
            u, v = u / l, v / m; w = math.atan2(abs(u[0] * v[1] - u[1] * v[0]), u @ v)
            if not .06 < w < 2.3: out.append(p); continue
            t = min(.46 * l, .46 * m, 2 * (most + 1.6 * min(max(w - .6, 0), 1)) / math.sin(w / 2), 14); k = max(2, int(math.ceil(w / .11))); k = min(k, max(2, int(2 * t / .8))); s = np.linspace(0, 1, k + 1)[:, None]; out += list((p - u * t) * (1 - s) ** 2 + 2 * p * s * (1 - s) + (p + v * t) * s ** 2); made += 1
        out.append(c[-1]); r["g"] = shapely.linestrings(np.array(out))
    print("bends made round", made)
def fit_widths(R, B):
    """no kerb closer than 1.3 m to a wall: narrow streets of the old quarters get their real room"""
    T = shapely.STRtree(B)
    for r in R:
        if r["k"] < 0 or r["br"] or r["g"].length < 4: continue
        n = max(3, int(r["g"].length / 8)); q = shapely.line_interpolate_point(r["g"], (np.arange(n) + .5) / n, normalized=True); a, d = T.query_nearest(q, return_distance=True, all_matches=False)
        room = np.percentile(d, 12) if len(d) else 99
        if room < .8: room = np.percentile(d, 40)     # the line grazes a mapped building: take the typical room instead
        h = min(r["w"] / 2, max(room - 1.3, 1.5)); lanes = int(num(r["t"].get("lanes")))
        if lanes > 1 and h < lanes * 1.4: h = max(h, min(r["w"] / 2, lanes * 1.4, np.median(d) - .6))   # lanes the map counts are there: one house that stands forward does not take them away
        if h < r["w"] / 2 - .4 and r["p"]: r["p"] = 1 if h * 2 > 5.2 else 0
        r["w"] = round(2 * h, 2)
def fit_kerbs(R):
    """Lamps and street trees stand just behind the kerb: where they are surveyed on both sides they give the carriageway its true width. Only ever narrower."""
    from muni_read import MUNI, features; P = layer("point"); Q = [shapely.get_coordinates(P.g[P.sel(lambda t: t.get("natural") == "tree" or t.get("highway") == "street_lamp")])]
    if MUNI: Q += [np.array([(f["geometry"]["x"] - OX, f["geometry"]["y"] - OY) for f in features(n) if isinstance((f.get("geometry") or {}).get("x"), float)]) for n in ("trees", "lamps")]
    Q = np.concatenate(Q); K = [i for i, r in enumerate(R) if r["k"] >= 0 and not r["br"] and r["g"].length > 8]; G = np.array([R[i]["g"] for i in K], object); (a, i), d = shapely.STRtree(G).query_nearest(shapely.points(Q), max_distance=12, return_distance=True, all_matches=False)
    g = G[i]; s = shapely.line_locate_point(g, shapely.points(Q[a])); u, v = (shapely.get_coordinates(shapely.line_interpolate_point(g, np.maximum(s + o, 0))) for o in (-.5, .5)); e, w = v - u, Q[a] - u; side = np.where(e[:, 0] * w[:, 1] > e[:, 1] * w[:, 0], 0, 1); ok = (s > 3) & (s < shapely.length(g) - 3); H, pool = {}, {}
    for k, dd, sd in zip(i[ok], d[ok], side[ok]):
        r = R[K[k]]; H.setdefault(K[k], ([], []))[sd].append(dd); nm = r["t"].get("name")
        if nm: pool.setdefault((nm, r["k"], r["t"].get("oneway"), r["t"].get("lanes")), ([], []))[sd].append(dd)
    n = own = 0; was = []
    def parking():   # what is left between the parked cars must let a car through
        c = 0
        for r in R:
            one = r["t"].get("oneway") in ("yes", "1", "-1") or r["t"].get("junction") == "roundabout"; p = r["p"]
            while r["p"] and r["w"] - 2.05 * r["p"] < (2.45 if one else 3.6): r["p"] -= 1
            c += r["p"] < p
        print("streets with parking taken off one side or both, so that a car gets through", c)
    for x, r in enumerate(R):
        if r["k"] < 1 or r["br"] or num(r["t"].get("width")) > 2.4: continue
        h = H.get(x); mine = h and min(map(len, h)) >= 3
        if not mine: h = pool.get((r["t"].get("name"), r["k"], r["t"].get("oneway"), r["t"].get("lanes")))
        if not h or min(map(len, h)) < 4 - bool(mine): continue
        l, q = (np.percentile(z, 20) - .5 for z in h); one = r["t"].get("oneway") in ("yes", "1", "-1") or r["t"].get("junction") == "roundabout"; lanes = int(num(r["t"].get("lanes"))) or (1 if one else 2) * (2 if r["k"] >= 3 else 1)
        w = max(2 * min(l, q) + .7 * abs(l - q), lanes * 2.85, 3.4 if one else 5.0)
        if w < r["w"] - .15: was.append(r["w"] - w); r["w"] = round(w, 2); free = w - lanes * 2.9; r["p"] = min(r["p"], 2 if free > 3.7 else 1 if free > 1.8 else 0); n += 1; own += bool(mine)
    print("streets narrowed to their surveyed kerbs", n, "by their own lamps and trees", own, "by m", np.percentile(was, [10, 50, 90]).round(1) if was else "", flush=True); parking()
def heights(R, dem):
    """Least squares over the street graph: stay on the ground, bend gently, and keep clear where one way passes over another."""
    N, P, S, ways = {}, [], [], []; wide = {}
    if JLM:   # on steep hills a side street must not begin to climb before it has left the street it comes from: a point at that street's edge
        for ri, r in enumerate(R):
            if r["foot"] or r["rail"]: continue
            for q in {(round(x, 2), round(y, 2)) for x, y in shapely.get_coordinates(r["g"])}: wide.setdefault(q, []).append((r["w"], ri))
    for ri, r in enumerate(R):
        c = shapely.get_coordinates(shapely.segmentize(r["g"], 14)); ids = []
        if wide and not r["foot"] and not r["rail"]:
            l = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; more = [l[i] + s * (max(o) / 2 + .8) for i, (x, y) in enumerate(c) if (o := [w for w, k in wide.get((round(x, 2), round(y, 2)), ()) if k != ri]) for s in (1, -1)]
            more = [m for m in more if .5 < m < l[-1] - .5 and np.abs(l - m).min() > 1.2]
            if more: at = np.unique(np.r_[l, more]); at = at[np.r_[True, np.diff(at) > 1e-6]]; old = c; c = np.column_stack([np.interp(at, l, old[:, k]) for k in (0, 1)]); j = np.searchsorted(at, l - 1e-7); c[j] = old
        for x, y in c:
            k = (round(x, 2), round(y, 2)); j = N.get(k)
            if j is None: j = N[k] = len(P); P.append((x, y))
            ids.append(j)
        ids = [a for a, b in zip(ids, ids[1:] + [-1]) if a != b]; ways.append(ids); S += [(a, b, ri) for a, b in zip(ids, ids[1:])]
    P = np.array(P); S = np.array(S); n = len(P); z = dem(P[:, 0], P[:, 1]); br = np.array([r["br"] for r in R]); lay = np.array([r["lay"] for r in R], float); on = np.zeros(n, bool); ground = np.zeros(n, bool)
    np.logical_or.at(on, S[br[S[:, 2]], :2].ravel(), True); np.logical_or.at(ground, S[~br[S[:, 2]], :2].ravel(), True); w = np.where(on & ~ground, 1e-4, np.where(on, .15, 1.0))
    adj = [[] for _ in range(n)]
    for a, b, _ in S: adj[a].append(b); adj[b].append(a)
    I, J, V, rhs, q = [], [], [], [], 0
    I += list(range(n)); J += list(range(n)); V += list(np.sqrt(w)); rhs += list(np.sqrt(w) * z); q = n
    for j in range(n):
        A = adj[j]
        if len(A) < 2: continue
        d = P[A] - P[j]; l = np.hypot(*d.T) + 1e-6; u = d / l[:, None]; c = u @ u.T
        for a in range(len(A)):
            b = int(np.argmin(c[a]))
            if b > a and c[a, b] < -.8 or (b < a and c[a, b] < -.8 and int(np.argmin(c[b])) != a):   # goes straight on
                k = 6.0 * 14 / max((l[a] + l[b]) / 2, 5); I += [q] * 3; J += [A[a], j, A[b]]; V += [k * 1 / l[a] * 7, -k * 7 * (1 / l[a] + 1 / l[b]), k * 7 / l[b]]; rhs.append(0); q += 1
    for a, b, _ in S:                                     # a little stiffness along every piece, so that loose ends follow
        k = .5 / max(np.hypot(*(P[a] - P[b])), 3) * 14 * .15; I += [q, q]; J += [a, b]; V += [k, -k]; rhs.append(k * (z[a] - z[b])); q += 1
    seg = shapely.linestrings(P[S[:, :2]]); T = shapely.STRtree(seg); up = np.nonzero(br[S[:, 2]])[0]; a, b = T.query(seg[up], predicate="crosses"); a = up[a]; X = {}
    for s, o in zip(a, b):
        rs, ro = S[s, 2], S[o, 2]
        if rs == ro or set(S[s, :2]) & set(S[o, :2]) or lay[ro] >= lay[rs]: continue
        x = shapely.intersection(seg[s], seg[o])
        if x.geom_type != "Point": continue
        f = [shapely.line_locate_point(seg[k], x, normalized=True) for k in (s, o)]; X[(s, o)] = (*S[s, :2], f[0], *S[o, :2], f[1], (6.9 if R[ro]["rail"] else 5.2 if R[rs]["foot"] else 6.0))
    X = list(X.values()); act = set(); ln = np.maximum(np.hypot(*(P[S[:, 0]] - P[S[:, 1]]).T), .5); rk = np.array([-9 if r["rail"] or r["foot"] else r["k"] for r in R])[S[:, 2]]; sb = br[S[:, 2]]; dz = np.abs(z[S[:, 0]] - z[S[:, 1]]) / ln
    lim = np.where(rk < 0, 9., np.where(rk == 0, .13, .075)); lim = np.where(sb, lim, np.maximum(lim, dz + .02)); lim = np.where(~sb & (rk >= 0), np.minimum(lim, np.where(rk == 0, .17, np.where(rk <= 1, .15, .11))), lim) if JLM else lim; steep = np.zeros(len(S)); air = on & ~ground; low = np.zeros(n, bool)   # no steeper than a real ramp (natural hills aside); a bridge never dips below the ground
    sbr = on; near = beside(R, P, S, seg, br); h = z; both = np.zeros(0)
    for it in range(18):
        if it == 0 or it == 2:   # first freely; then streets whose asphalt touches and that lie at about the same height are held together, so that no edge is left between them
            if it: j, a, b, f = near; d = h[j] - h[a] * (1 - f) - h[b] * f; m = np.abs(d) < np.where(sbr[j] | sbr[a], 1.4, 9. if JLM else 2.2); j, a, b, f = j[m], a[m], b[m], f[m]; k = 2.5; o = q + np.arange(len(j)); I += [*o] * 3; J += [*j, *a, *b]; V += [*np.full(len(j), k), *(-k * (1 - f)), *(-k * f)]; rhs = [*rhs, *np.zeros(len(j))]; q += len(j); both = m; act = act
            rhs = np.array(rhs, float); M = sp.csr_matrix((V, (I, J)), (q, n))
        ex = [(i, *X[i]) for i in act]; e = np.flatnonzero(steep); f = np.flatnonzero(low); W1, W2 = 14. * np.clip(14 / ln[e], 1, 8), 3.; more = sp.csr_matrix((np.r_[W1, -W1, np.full(len(f), W2)], (np.r_[np.arange(len(e)), np.arange(len(e)), len(e) + np.arange(len(f))], np.r_[S[e, 1], S[e, 0], f])), (len(e) + len(f), n)); mr = np.r_[W1 * steep[e] * lim[e] * ln[e], W2 * (z[f] - .4)]
        if ex:
            r_, c_, v_, b_ = [], [], [], []
            for m, (i, a1, a2, f, b1, b2, g, need) in enumerate(ex): r_ += [m] * 4; c_ += [a1, a2, b1, b2]; v_ += [30 * (1 - f), 30 * f, -30 * (1 - g), -30 * g]; b_.append(30 * need)
            A = sp.vstack([M, sp.csr_matrix((v_, (r_, c_)), (len(ex), n))]).tocsr(); y = np.r_[rhs, b_]
        else: A, y = M, rhs
        A = sp.vstack([A, more]).tocsr(); y = np.r_[y, mr]
        h = splu((A.T @ A + sp.eye(n) * 1e-7).tocsc()).solve(A.T @ y); new = {i for i, (a1, a2, f, b1, b2, g, need) in enumerate(X) if h[a1] * (1 - f) + h[a2] * f - h[b1] * (1 - g) - h[b2] * g < need - .05} - act
        g = (h[S[:, 1]] - h[S[:, 0]]) / ln; s1 = np.where(np.abs(g) > lim + (steep == 0) * .008, np.sign(g), 0.); l1 = air & (h < z - .4 - .2 * ~low)
        if it > 8: s1, l1 = np.where(steep != 0, steep, s1), low | l1   # let go of none any more, so that it settles
        fresh = int((s1 != steep).sum() + (l1 != low).sum()); steep, low = s1, l1
        print("  heights", it, "crossings", len(X), "active", len(act), "new", len(new), "steep", int((steep != 0).sum()), "low", int(low.sum()), "changed", fresh, "steepest over", np.sort((np.abs(g) - lim)[sb])[-3:].round(2), flush=True)
        if not new and it >= 2 and (fresh < 4 or it > 11): break
        act |= new
    print("  points beside another street", len(both), "held at its height", int(both.sum()))
    for r, ids in zip(R, ways): r["xyz"] = np.column_stack([P[ids], h[ids]]) if len(ids) > 1 else np.zeros((0, 3))
    return R
def beside(R, P, S, seg, br):
    """points of streets, bridges too, whose asphalt reaches that of another street: point, the two ends of the other piece, how far along it"""
    k = np.array([r["k"] for r in R]); w = np.array([r["w"] for r in R]); use = np.array([not r["foot"] and not (r["br"] and r["rail"]) for r in R]); on = np.flatnonzero(use[S[:, 2]]); T = shapely.STRtree(seg[on]); at = np.concatenate([S[on][:, [0, 2, 1]], S[on][:, [1, 2, 0]]]); a, b = T.query(shapely.points(P[at[:, 0]]), predicate="dwithin", distance=20); b = on[b]
    j, r, o = at[a].T; m = (S[b, 2] != r) & (S[b, 0] != j) & (S[b, 1] != j); a, b, j, r, o = a[m], b[m], j[m], r[m], o[m]; A, B = P[S[b, 0]], P[S[b, 1]]; e = B - A; f = np.clip(((P[j] - A) * e).sum(1) / ((e * e).sum(1) + 1e-9), 0, 1); v = A + e * f[:, None] - P[j]; d = np.hypot(*v.T) + 1e-9; u = P[o] - P[j]; u /= np.hypot(*u.T)[:, None] + 1e-9
    m = d < w[S[b, 2]] / 2 + w[r] / 2 * np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]) / d + 1; q = np.unique(np.column_stack([j, b])[m], axis=0, return_index=True)[1]; j, b, f = j[m][q], b[m][q], f[m][q]; return j, S[b, 0], S[b, 1], f
def ramps(R, dem):
    """service ways that hang in the air from end to end, between two bridges or decks of a car park, are bridges too"""
    n = 0
    for r in R:
        if r["br"] or r["k"] != 0 or len(r["xyz"]) < 2: continue
        if (r["xyz"][:, 2] - dem(r["xyz"][:, 0], r["xyz"][:, 1])).min() > 2.5: r["br"] = True; r["lay"] = 1.; n += 1
    print("service ways in the air made bridges", n)
def on_top(R):
    """A street that reaches out over a lower one before its mapped bridge begins stands on that bridge from there on: otherwise its earth would lie on the lanes below."""
    E = [i for i, r in enumerate(R) if not r["br"] and not r["foot"] and len(r["xyz"]) > 1]; G = np.array([shapely.linestrings(R[i]["xyz"][:, :2]) for i in E]); T = shapely.STRtree(G); out, n = [], 0; at = lambda c, g, p: np.interp(shapely.line_locate_point(g, p), np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))], c[:, 2])
    big = max(r["w"] for r in R) / 2 + 3; own = dict(zip(E, range(len(E))))
    for i, r in enumerate(R):
        if i not in own or r["rail"] or r["k"] < 0: out.append(r); continue
        g = G[own[i]]; c = r["xyz"]; l = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]; near = [j for j in T.query(g, predicate="dwithin", distance=big + r["w"] / 2) if j != own[i]]; s = np.arange(0, l[-1] + .5, 1.); s[-1] = min(s[-1], l[-1]); z = np.interp(s, l, c[:, 2]); near = [j for j in near if R[E[j]]["xyz"][:, 2].min() < z.max() - 2.5]
        if not near or l[-1] < 1: out.append(r); continue
        p = shapely.line_interpolate_point(g, s); up = np.zeros(len(s), bool)
        P = shapely.get_coordinates(p); u = np.gradient(P, axis=0); u /= np.hypot(*u.T)[:, None] + 1e-9
        for j in near:
            o = R[E[j]]; f = shapely.line_locate_point(G[j], p); v = shapely.get_coordinates(shapely.line_interpolate_point(G[j], f)) - P; d = np.hypot(*v.T); side = np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]) / np.maximum(d, 1e-9)   # its end reaches as far as its line, its side half its width further
            up |= (d < o["w"] / 2 + np.maximum(2.2, r["w"] / 2 * side - .8)) & (z - at(o["xyz"], G[j], p) > 2.5)
        if not up.any(): out.append(r); continue
        up = nd.binary_dilation(nd.binary_closing(np.pad(up, 6, "edge"), iterations=5), iterations=2)[6:-6]; e = np.flatnonzero(np.diff(up.astype(int))) + 1; cut = [0., *[float(s[k]) for k in e], float(l[-1])]; cut = [v for k, v in enumerate(cut) if k in (0, len(cut) - 1) or 2 < v < l[-1] - 2]; n += 1
        for a, b in zip(cut, cut[1:]):
            t = np.unique(np.r_[a, l[(l > a + .05) & (l < b - .05)], b]); q = np.column_stack([np.interp(t, l, c[:, k]) for k in range(3)]); u = bool(up[min(len(up) - 1, int((a + b) / 2))]); out.append({**r, "xyz": q, "g": shapely.linestrings(q[:, :2]), "br": u, "lay": 1. if u else r["lay"]})
    print("streets that reach out over a lower one, put on a bridge there", n); R[:] = out
LOW = {31991787: 4.6, 31991861: 4.6, 33622374: 4.6}   # the timber footbridge of Rosh Tzipor: mapped a layer above the Ayalon, it runs beside and below it
def level(R):
    """The railway over the Yarkon lies at the height of the motorway beside it: the height solver knows its layer, not that, and gave it a hump of its own."""
    road = [r for r in R if r["id"] == 295569086]; n = []
    if road:
        c = road[0]["xyz"]; g = shapely.LineString(c[:, :2]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]
        for r in R:
            q = r["xyz"]
            if not (r["rail"] and r["br"] and len(q) > 1 and shapely.LineString(q[:, :2]).length > 300 and max(g.distance(shapely.Point(p)) for p in q[:, :2]) < 60): continue
            l0 = np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))]; l = np.unique(np.r_[np.arange(0, l0[-1], 6), l0]); q = np.column_stack([np.interp(l, l0, q[:, k]) for k in range(3)]); z = np.interp([g.project(shapely.Point(p)) for p in q[:, :2]], s, c[:, 2]); f = np.clip(np.minimum(l, l[-1] - l) / 60, 0, 1); f = f * f * (3 - 2 * f); n.append(float(np.abs(z - q[:, 2]).max())); q[:, 2] += (z - q[:, 2]) * f; r["xyz"] = q
    for r in R:
        if r["id"] in LOW and len(r["xyz"]): r["xyz"][:, 2] = LOW[r["id"]]
    print("railway decks brought level with the motorway, by up to m", np.round(n, 1))
def footways(R, up=.12, ramp=11.):
    """The footways of the HaTa'arucha bridge are part of its two decks: as high as the road beside them, and down to the paths at both ends."""
    by = {r["id"]: r for r in R if len(r["xyz"]) > 1}; n = []
    for f, r in ((1182690699, 31786515), (1182690700, 27340010)):
        if f not in by or r not in by: continue
        q, c = by[f]["xyz"], by[r]["xyz"]; l0 = np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))]; l = np.unique(np.r_[np.arange(0, l0[-1], 3), l0]); q = np.column_stack([np.interp(l, l0, q[:, k]) for k in range(3)]); g = shapely.LineString(c[:, :2]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]
        z = np.interp([g.project(shapely.Point(p)) for p in q[:, :2]], s, c[:, 2]) + up; t = np.clip(np.minimum(l, l[-1] - l) / ramp, 0, 1); n.append(float((z - q[:, 2]).max())); q[:, 2] += (z - q[:, 2]) * t; by[f]["xyz"] = q
    print("footways level with the road of their bridge, raised by up to m", np.round(n, 1))
def tee(R, dem, slope=.1):
    """A footbridge that lands in the middle of a ramp: the ramp is highest there and runs down both ways, instead of in one slope from end to end"""
    F = [r for r in R if r["br"] and r["foot"] and len(r["xyz"]) > 1]; n = []; E = np.array([r["xyz"][e] for r in F for e in (0, -1)]); T = shapely.STRtree(shapely.points(E[:, :2]))
    for a, r in enumerate(F):
        c = r["xyz"]; g = shapely.linestrings(c[:, :2]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]; at = {}
        for k in T.query(g, predicate="dwithin", distance=.5):
            m = float(shapely.line_locate_point(g, shapely.Point(E[k, :2])))
            if k // 2 != a and 4 < m < s[-1] - 4: at[round(m)] = (m, float(E[k, 2]))
        if len(at) != 1: continue
        (m, z), = at.values()
        h, up = [], abs(z - np.interp(m, s, c[:, 2])) > .6
        for e, l in ((0, m), (-1, s[-1] - m)): free = len(T.query(shapely.Point(c[e, :2]), predicate="dwithin", distance=.15)) < 2; gr = float(dem(c[[e], 0], c[[e], 1])[0]); up |= free and c[e, 2] - gr > 1.2; h.append(max(gr + .05, z - slope * l) if free else float(c[e, 2]))
        if not up or z < max(h): continue
        t = np.unique(np.r_[s, m]); c = np.column_stack([np.interp(t, s, c[:, 0]), np.interp(t, s, c[:, 1]), np.interp(t, [0, m, s[-1]], [h[0], z, h[1]])]); r["xyz"] = c; n.append((r["id"], np.round([h[0], z, h[1]], 1).tolist()))
    print("ramps with a bridge in their middle", n)
def dock(R, O, most=8.5):
    """Footbridges that lead into a building: where its walls stand back from the mapped outline, the deck goes on straight to them"""
    import collections; T = shapely.STRtree(O); key = lambda q: (round(float(q[0]), 1), round(float(q[1]), 1)); have = collections.Counter(key(q) for r in R if len(r["xyz"]) for q in r["xyz"]); A = layer("area"); A = A.g[A.sel(lambda t: t.get("building", "no") not in ("no", "roof", "demolished"))]; AT = shapely.STRtree(A); n = []
    for r in R:
        if not (r["br"] and r["foot"] and len(r["xyz"]) > 1 and r["g"].length > 3): continue
        for e, f in ((0, 1), (-1, -2)):
            c = r["xyz"]; q = c[e]; P = shapely.Point(q[:2])
            if have[key(q)] > 1 or len(T.query(P, predicate="dwithin", distance=.4)) or not len(AT.query(P, predicate="dwithin", distance=1.5)): continue
            d = (q - c[f])[:2]; d /= np.hypot(*d) + 1e-9; ray = shapely.linestrings([q[:2], q[:2] + d * most]); hit = [shapely.distance(P, O[k].intersection(ray)) for k in T.query(ray, predicate="intersects")]
            if not hit: continue
            x = np.r_[q[:2] + d * (min(hit) + .3), q[2]]; r["xyz"] = np.vstack([x, c]) if e == 0 else np.vstack([c, x]); r["g"] = shapely.linestrings(r["xyz"][:, :2]); n.append((r["id"], round(float(min(hit)), 1)))
    print("footbridges carried on to the walls of their building", n)
def reach(R, dem, stair=.75, ramp=.11, far=170., loose=False):
    """Footbridges whose deck ends in the air: the mapped stairs and paths they go on into carry its height down to the ground, along the shortest way that can. Nothing is made up: an end without such a way stays as it is."""
    import collections, heapq; from shapely import STRtree; L = layer("line"); key = lambda q: (round(float(q[0]), 1), round(float(q[1]), 1)); on = collections.Counter(); W = []
    for i in L.sel(lambda t: t.get("highway") in ("footway", "path", "cycleway", "pedestrian", "steps") and t.get("bridge", "no") == "no" and t.get("tunnel", "no") == "no" and t.get("indoor") != "yes" and t.get("footway") not in (("crossing",) if loose else ("sidewalk", "crossing")) and t.get("area") != "yes"):
        c = shapely.get_coordinates(L.g[i])[:, :2]; W.append((i, c, [key(q) for q in c])); on.update(set(W[-1][2])); on.update((W[-1][2][0], W[-1][2][-1]))
    G = collections.defaultdict(list); E = []
    for i, c, k in W:
        cut = [0, *[j for j in range(1, len(c) - 1) if on[k[j]] > 1], len(c) - 1]
        for a, b in zip(cut, cut[1:]):
            e = len(E); q = c[a:b + 1]; E.append((i, q, float(np.hypot(*np.diff(q, axis=0).T).sum()), L.t[i]["highway"] == "steps")); G[k[a]].append((e, k[b], 1)); G[k[b]].append((e, k[a], -1))
    have = collections.Counter(key(p) for r in R if len(r["xyz"]) for p in r["xyz"][:, :2]); road = [r for r in R if r["k"] >= 0 and not r["br"] and len(r["xyz"]) > 1]; RG = np.array([shapely.linestrings(r["xyz"][:, :2]) for r in road], object); T = STRtree(RG); used, new, left = set(), [], []; gz = lambda q: float(dem(np.array([q[0]]), np.array([q[1]]))[0])
    if loose: o = {(r["id"], key(r["xyz"][0])) for r in R if r.get("ext")}; used |= {e for e, (i, q, _, _) in enumerate(E) if (int(L.id[i]), key(q[0])) in o or (int(L.id[i]), key(q[-1])) in o}   # taken by an earlier round
    n = 0
    for r in R:   # stairs that are mapped as a bridge themselves: their free end stands on the ground
        if not (r["br"] and r["foot"] and r["t"].get("highway") == "steps" and len(r["xyz"]) > 1): continue
        c = r["xyz"]; free = [e for e in (0, -1) if have[key(c[e])] < 2 and c[e][2] - gz(c[e]) > .5]
        if len(free) != 1: continue
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]; e = free[0]; a, b = float(c[-1 if e == 0 else 0][2]), gz(c[e])
        if abs(a - b) / s[-1] > .85: continue
        c = c.copy(); c[:, 2] = np.interp(s, [0, s[-1]], [b, a] if e == 0 else [a, b]); r["xyz"] = c; n += 1
    print("stairs mapped as bridges brought down", n)
    def lay(P, h, need):
        """heights along the pieces of a way down: stairs take what they can, ramps the rest, landings stay level"""
        cs, cr = sum(E[e][2] for e, _ in P if E[e][3]) * stair, sum(E[e][2] for e, _ in P if not E[e][3]) * ramp; a = min(1, need / cs) if cs else 0; b = max(0, need - cs) / cr if cr else 0; out = []
        if loose and need > 0 and not cs: b = max(b, .07 / ramp)   # down at once, not floating a little for a long way
        for e, d in P:
            q = E[e][1][::d]; l = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; z = h - l * (stair * a if E[e][3] else ramp * b); h = float(z[-1]); out.append((e, np.column_stack([q, z])))
        return out
    def clear(O):
        for e, c in O:
            g = shapely.linestrings(c[:, :2]); l = shapely.line_locate_point(g, shapely.points(c[:, :2]))
            for j in T.query(g, predicate="dwithin", distance=1.5):
                x = shapely.shortest_line(g, RG[j]); p = shapely.get_coordinates(x)[0]; h = float(np.interp(g.project(shapely.Point(p)), l, c[:, 2])); r = road[j]["xyz"]; z = float(np.interp(RG[j].project(shapely.Point(p)), np.r_[0, np.cumsum(np.hypot(*np.diff(r[:, :2], axis=0).T))], r[:, 2]))
                if shapely.distance(g, RG[j]) < road[j]["w"] / 2 + 1 and .5 < h - z < 4.3: return False
        return True
    for r in [r for r in R if r["br"] and r["foot"] and len(r["xyz"]) > 1]:
        for p in (r["xyz"][0], r["xyz"][-1]):
            k0, h = key(p), float(p[2])
            if h - gz(p) < (.5 if loose else 1.2) or have[k0] > 1: continue
            done = False
            for first in G.get(k0, []):
                if first[0] in used: done = True; continue
                Q, n, best = [(E[first[0]][2], 0, first[1], [(first[0], first[2])])], 1, None
                while Q and n < 4000:
                    l, _, k, P = heapq.heappop(Q); need = h - gz(k); cap = sum(E[e][2] * (stair if E[e][3] else ramp) for e, _ in P)
                    if l > far + E[P[-1][0]][2]: continue
                    if need < cap:
                        if need > .1 or loose and need > -min(1.5, ramp * l):   # also level, or up to ground that lies higher
                            O = lay(P, h, need)
                            if clear(O): best = O; break
                        continue
                    seen = {e for e, _ in P}
                    for e, k2, d in G[k]:
                        if e not in seen and e not in used and k2 != k0: n += 1; heapq.heappush(Q, (l + E[e][2], n, k2, P + [(e, d)]))
                if best is None: continue
                done = True
                for e, c in best:
                    if e in used: continue
                    used.add(e); s = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]
                    if not E[e][3]:   # a ramp ends where it meets the ground
                        t = np.unique(np.r_[np.arange(0, s[-1], 2.), s]); c = np.column_stack([np.interp(t, s, c[:, j]) for j in range(3)]); z = dem(c[:, 0], c[:, 1]); up = np.flatnonzero(c[:, 2] > z + .05)
                        if not len(up): continue
                        c = c[:min(up[-1] + 2, len(c))]
                    if len(c) < 2 or np.hypot(*(c[-1, :2] - c[0, :2])) < .3: continue
                    t = {**L.t[E[e][0]], "bridge": "yes", "layer": "1"}; new.append(dict(id=int(L.id[E[e][0]]), g=shapely.linestrings(c[:, :2]), t=t, k=-1, rail=False, foot=True, br=True, lay=1., w=max(2.2, min(num(t.get("width"), 2.4), 5)), p=0, xyz=c, ext=True))
            if not done: left.append((round(h - gz(p), 1), r["id"], round(float(p[0])), round(-float(p[1]))))
    R += new; print("ways down from footbridges: pieces", len(new), "stairs", sum(r["t"]["highway"] == "steps" for r in new), "km", round(sum(r["g"].length for r in new) / 1000, 2), "; ends still in the air", len(left)); return left
def meet(R, dem):
    """the ends of bridges take the height of the finished ground, over their last 14 m"""
    n = lambda p: (round(float(p[0]), 2), round(float(p[1]), 2)); G = {}; was = []
    for r in R:   # how far the finished ground lies off each street a few metres behind the bridge: at the very end it sags towards the lower level
        if r["br"] or r["foot"] or len(r["xyz"]) < 2: continue
        for c in (r["xyz"], r["xyz"][::-1]): l = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]; q = [np.interp(min(4.5, l[-1]), l, c[:, k]) for k in range(3)]; G[n(c[0])] = float(dem(q[0], q[1])) - q[2]
    for r in R:
        if not r["br"] or r["foot"] or len(r["xyz"]) < 2: continue
        for e in (0, -1):
            c = r["xyz"]
            if n(c[e]) not in G: continue
            d = G[n(c[e])]; was.append(abs(d))
            if abs(d) > .6: continue
            l = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]; s = np.unique(np.r_[l, np.arange(0, l[-1], 4)]) if l[-1] > 8 else l; c = np.column_stack([np.interp(s, l, c[:, k]) for k in range(3)]); f = np.clip(1 - (s if e == 0 else s[-1] - s) / min(14, l[-1] * .8), 0, 1); c[:, 2] += d * f * f * (3 - 2 * f); r["xyz"] = c
    print("bridge ends", len(was), "off the ground before, percentiles", np.percentile(was, [50, 90, 99, 100]).round(2))
def over_water(R):
    """The height model is flat along the Yarkon and leaves its bridges lying on the water. Lift them clear of it, with a ramp at both ends."""
    L = layer("line"); Y = shapely.union_all(L.geo(lambda t: t.get("waterway") == "river" and "ירקון" in t.get("name", ""))); n = 0
    for r in R:
        c = r["xyz"]
        if not r["br"] or r["rail"] or len(c) < 2: continue
        g = shapely.LineString(c[:, :2])
        if g.length < 40 or g.length > 260 or not g.intersects(Y): continue
        s0 = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]; s = np.unique(np.r_[np.arange(0, g.length, 4), s0]); q = np.column_stack([np.interp(s, s0, c[:, k]) for k in range(3)]); big = not r["foot"] and g.length > 80; ramp = min(40 if big else 16, g.length * .35); f = np.clip(np.minimum(s, g.length - s) / ramp, 0, 1); top = q[:, 2] + (np.maximum(q[:, 2], 3.9 if big else 2.7) - q[:, 2]) * f * f * (3 - 2 * f); n += top.max() > q[:, 2].max() + .2; q[:, 2] = top; r["xyz"] = q
    print("bridges lifted off the Yarkon", n)
def even(g, on, n=14):
    """smooths the ground under the streets where the pieces of different ones meet; a real step between two levels stays"""
    r = np.flatnonzero(on); at = np.full(on.size, -1, "i4"); at[r] = np.arange(len(r)); W = on.shape[1]; N = [at[np.clip(r + o, 0, on.size - 1)] for o in (1, -1, W, -W)]; v = g.ravel()[r].astype("f8"); a = v.copy()
    for _ in range(n):
        s, t = v * 1.5, np.full(len(v), 1.5)
        for q in N: d = v[q] - v; m = (q >= 0) & (np.abs(d) < .7); s += np.where(m, v[q], 0); t += m
        v = s / t
    print("  streets evened out, moved by m (50/99/max)", np.percentile(np.abs(v - a), [50, 99, 100]).round(2)); g = g.copy(); g.ravel()[r] = v; return g
def fit_dem(R, dem):
    """raise or cut the ground so that it meets every street that does not run on a bridge; slopes run out over 16 m"""
    H, W = dem.a.shape; q, v, hw, inn = [], [], [], []
    for r in R:
        if r["br"] or r["foot"] or not len(r["xyz"]): continue
        c = r["xyz"]; l = np.hypot(*np.diff(c[:, :2], axis=0).T); s = np.r_[0, np.cumsum(l)]; m = max(2, int(s[-1] / 1.2) + 1); at = np.linspace(0, s[-1], m); x, y, z = (np.interp(at, s, c[:, k]) for k in range(3)); d = np.gradient(np.column_stack([x, y]), axis=0); d /= np.hypot(*d.T)[:, None] + 1e-9
        for o in np.arange(-r["w"] / 2 - 1.5, r["w"] / 2 + 1.6, 1.2): q.append(np.column_stack([x - d[:, 1] * o, y + d[:, 0] * o])); v.append(z); hw.append(np.full(m, abs(o) + (6 if abs(o) > r["w"] / 2 + .3 else 0))); inn.append(np.full(m, abs(o) - r["w"] / 2))
    q, v, hw, inn = np.concatenate(q), np.concatenate(v), np.concatenate(hw), np.concatenate(inn); c, r = np.round((q[:, 0] - dem.x0) / 2).astype(int), np.round((dem.y1 - q[:, 1]) / 2).astype(int); ok = (c >= 0) & (c < W) & (r >= 0) & (r < H); k = (r * W + c)[ok]; w = 1 / (.4 + hw[ok]) ** 2; o = np.lexsort((inn[ok], k)); first = np.r_[True, np.diff(k[o]) > 0]; best = np.zeros(H * W, "f4"); best[k[o][first]] = v[ok][o][first]; w = np.where(np.abs(v[ok] - best[k]) < 1, w, 0)   # where two streets lie at different levels the one the point lies deeper in counts, not the mean of both
    s, t = np.bincount(k, w * v[ok], H * W), np.bincount(k, w, H * W); on = (t > 0).reshape(H, W); g = np.where(on, (s / np.maximum(t, 1e-9)).reshape(H, W), 0).astype("f4"); g = even(g, on); D = np.where(on, g - dem.a, 0).astype("f4")
    dist, i = nd.distance_transform_edt(~on, return_indices=True); f = np.clip(1 - dist * 2 / 16, 0, 1); D = D[i[0], i[1]] * f * f * (3 - 2 * f); D = np.where(on, D, nd.gaussian_filter(D, 1.2)); print("  ground moved: 1/99 percentile", np.percentile(D[on], [1, 50, 99]).round(2)); a = (dem.a + D).astype("f4"); n = 0
    for r in R:   # no earth on a bridge: the ground stays under its deck
        if not r["br"] or r["foot"] or len(r["xyz"]) < 2: continue
        c = r["xyz"]; l = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]; at = np.linspace(0, l[-1], max(2, int(l[-1] / 1.2) + 1)); x, y, z = (np.interp(at, l, c[:, k]) for k in range(3)); d = np.gradient(np.column_stack([x, y]), axis=0); d /= np.hypot(*d.T)[:, None] + 1e-9
        for o in np.arange(-r["w"] / 2 - 2, r["w"] / 2 + 2.1, 1.2): i = np.clip(np.round((dem.y1 - y - d[:, 0] * o) / 2).astype(int), 0, H - 1); j = np.clip(np.round((x - d[:, 1] * o - dem.x0) / 2).astype(int), 0, W - 1); m = ~on[i, j] & (a[i, j] > z - .3); n += int(m.sum()); np.minimum.at(a, (i[m], j[m]), (z[m] - .3).astype("f4"))
    print("  earth taken off bridges at", n, "points"); return Dem(a, dem.x0, dem.y1)
if __name__ == "__main__":
    t0 = time.time(); R = network(); print("ways", len(R), "bridges", sum(r["br"] for r in R), round(time.time() - t0, 1), flush=True); a = layer("area"); fit_widths(R, a.geo(lambda t: t.get("building", "no") not in ("no", "roof", "demolished"))); fit_kerbs(R); curves(R)
    dem = Dem(*base_dem()); print("dem", dem.a.shape, dem.a.min(), dem.a.max(), round(time.time() - t0, 1), flush=True); heights(R, dem); over_water(R); ramps(R, dem); on_top(R); level(R); print("heights", round(time.time() - t0, 1), flush=True); d2 = fit_dem(R, dem); meet(R, d2); footways(R); tee(R, d2); reach(R, d2); reach(R, d2, loose=True); reach(R, d2, .85, .19, loose=True)
    if (WORK / "outlines.npy").exists(): dock(R, shapely.from_wkb(np.load(WORK / "outlines.npy", allow_pickle=True)))
    np.save(WORK / "dem.npy", d2.a); (WORK / "dem.json").write_text(json.dumps(dict(x0=int(d2.x0), y1=int(d2.y1), res=2))); pickle.dump(R, open(WORK / "roads.pkl", "wb"), 5); print("done", round(time.time() - t0, 1))

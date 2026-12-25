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
    low = no_towers(out, x0, y1); out = dug(low - np.maximum(low - no_roofs(low, x0, y1) - np.maximum(out - low, 0), 0), x0, y1);   # what was taken off for a tower is not taken off again for its roof
    import tayelet; return tayelet.lift(survey(nd.gaussian_filter(out, 9), x0, y1), x0, y1), x0, y1   # 18 m: the 30 m model carries bumps the size of buildings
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
def network():
    L = layer("line"); x0, y0, x1, y1 = box(CONTEXT); R = []
    for i, t in enumerate(L.t):
        h = t.get("highway", ""); rail = t.get("railway") in ("rail", "light_rail"); foot = h in ("footway", "pedestrian", "cycleway", "path", "steps") and t.get("bridge", "no") != "no"
        if not (kind(t) >= 0 or rail or foot) or t.get("area") == "yes" or t.get("tunnel", "no") != "no" or t.get("covered") == "yes" or h in ("construction", "proposed"): continue
        if num(t.get("layer")) < 0 and rail: continue
        g = L.g[i]; b = t.get("bridge", "no") != "no"; lay = num(t.get("layer")); w, p = (width(t) if kind(t) >= 0 else (3.4 if rail else max(2.6, num(t.get("width"), 3)), 0))
        R.append(dict(id=int(L.id[i]), g=g, t=t, k=kind(t), rail=rail, foot=foot, br=b, lay=max(lay, 1) if b else lay, w=w, p=p))
    return R
def fit_widths(R, B):
    """no kerb closer than 1.3 m to a wall: narrow streets of the old quarters get their real room"""
    T = shapely.STRtree(B)
    for r in R:
        if r["k"] < 0 or r["br"] or r["g"].length < 4: continue
        n = max(3, int(r["g"].length / 8)); q = shapely.line_interpolate_point(r["g"], (np.arange(n) + .5) / n, normalized=True); a, d = T.query_nearest(q, return_distance=True, all_matches=False)
        room = np.percentile(d, 12) if len(d) else 99
        if room < .8: room = np.percentile(d, 40)     # the line grazes a mapped building: take the typical room instead
        h = min(r["w"] / 2, max(room - 1.3, 1.5))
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
    for x, r in enumerate(R):
        if r["k"] < 1 or r["br"] or num(r["t"].get("width")) > 2.4: continue
        h = H.get(x); mine = h and min(map(len, h)) >= 3
        if not mine: h = pool.get((r["t"].get("name"), r["k"], r["t"].get("oneway"), r["t"].get("lanes")))
        if not h or min(map(len, h)) < 4 - bool(mine): continue
        l, q = (np.percentile(z, 20) - .5 for z in h); one = r["t"].get("oneway") in ("yes", "1", "-1") or r["t"].get("junction") == "roundabout"; lanes = int(num(r["t"].get("lanes"))) or (1 if one else 2) * (2 if r["k"] >= 3 else 1)
        w = max(2 * min(l, q) + .7 * abs(l - q), lanes * 2.85, 3.4 if one else 5.0)
        if w < r["w"] - .15: was.append(r["w"] - w); r["w"] = round(w, 2); free = w - lanes * 2.9; r["p"] = min(r["p"], 2 if free > 3.7 else 1 if free > 1.8 else 0); n += 1; own += bool(mine)
    print("streets narrowed to their surveyed kerbs", n, "by their own lamps and trees", own, "by m", np.percentile(was, [10, 50, 90]).round(1) if was else "", flush=True)
def heights(R, dem):
    """Least squares over the street graph: stay on the ground, bend gently, and keep clear where one way passes over another."""
    N, P, S, ways = {}, [], [], []
    for ri, r in enumerate(R):
        c = shapely.get_coordinates(shapely.segmentize(r["g"], 14)); ids = []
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
    X = list(X.values()); act = set(); rhs = np.array(rhs, float); M = sp.csr_matrix((V, (I, J)), (q, n)); h = z
    for it in range(12):
        ex = [(i, *X[i]) for i in act]
        if ex:
            r_, c_, v_, b_ = [], [], [], []
            for m, (i, a1, a2, f, b1, b2, g, need) in enumerate(ex): r_ += [m] * 4; c_ += [a1, a2, b1, b2]; v_ += [30 * (1 - f), 30 * f, -30 * (1 - g), -30 * g]; b_.append(30 * need)
            A = sp.vstack([M, sp.csr_matrix((v_, (r_, c_)), (len(ex), n))]).tocsr(); y = np.r_[rhs, b_]
        else: A, y = M, rhs
        h = splu((A.T @ A + sp.eye(n) * 1e-7).tocsc()).solve(A.T @ y); new = {i for i, (a1, a2, f, b1, b2, g, need) in enumerate(X) if h[a1] * (1 - f) + h[a2] * f - h[b1] * (1 - g) - h[b2] * g < need - .05} - act
        print("  heights", it, "crossings", len(X), "active", len(act), "new", len(new), flush=True)
        if not new: break
        act |= new
    for r, ids in zip(R, ways): r["xyz"] = np.column_stack([P[ids], h[ids]]) if len(ids) > 1 else np.zeros((0, 3))
    return R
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
def fit_dem(R, dem):
    """raise or cut the ground so that it meets every street that does not run on a bridge; slopes run out over 16 m"""
    H, W = dem.a.shape; q, v, hw = [], [], []
    for r in R:
        if r["br"] or r["foot"] or not len(r["xyz"]): continue
        c = r["xyz"]; l = np.hypot(*np.diff(c[:, :2], axis=0).T); s = np.r_[0, np.cumsum(l)]; m = max(2, int(s[-1] / 1.5)); at = np.linspace(0, s[-1], m); x, y, z = (np.interp(at, s, c[:, k]) for k in range(3)); d = np.gradient(np.column_stack([x, y]), axis=0); d /= np.hypot(*d.T)[:, None] + 1e-9
        for o in np.arange(-r["w"] / 2 - 1.5, r["w"] / 2 + 1.6, 1.4): q.append(np.column_stack([x - d[:, 1] * o, y + d[:, 0] * o])); v.append(z); hw.append(np.full(m, abs(o)))
    q, v, hw = np.concatenate(q), np.concatenate(v), np.concatenate(hw); c, r = np.round((q[:, 0] - dem.x0) / 2).astype(int), np.round((dem.y1 - q[:, 1]) / 2).astype(int); ok = (c >= 0) & (c < W) & (r >= 0) & (r < H); k = (r * W + c)[ok]; w = 1 / (.4 + hw[ok]) ** 2; s, t = np.bincount(k, w * v[ok], H * W), np.bincount(k, w, H * W); on = (t > 0).reshape(H, W); D = np.where(on, (s / np.maximum(t, 1e-9)).reshape(H, W) - dem.a, 0).astype("f4")
    dist, i = nd.distance_transform_edt(~on, return_indices=True); f = np.clip(1 - dist * 2 / 16, 0, 1); D = D[i[0], i[1]] * f * f * (3 - 2 * f); D = np.where(on, D, nd.gaussian_filter(D, 1.2)); print("  ground moved: 1/99 percentile", np.percentile(D[on], [1, 50, 99]).round(2)); return Dem((dem.a + D).astype("f4"), dem.x0, dem.y1)
if __name__ == "__main__":
    t0 = time.time(); R = network(); print("ways", len(R), "bridges", sum(r["br"] for r in R), round(time.time() - t0, 1), flush=True); a = layer("area"); fit_widths(R, a.geo(lambda t: t.get("building", "no") not in ("no", "roof", "demolished"))); fit_kerbs(R)
    dem = Dem(*base_dem()); print("dem", dem.a.shape, dem.a.min(), dem.a.max(), round(time.time() - t0, 1), flush=True); heights(R, dem); over_water(R); print("heights", round(time.time() - t0, 1), flush=True); d2 = fit_dem(R, dem)
    np.save(WORK / "dem.npy", d2.a); (WORK / "dem.json").write_text(json.dumps(dict(x0=int(d2.x0), y1=int(d2.y1), res=2))); pickle.dump(R, open(WORK / "roads.pkl", "wb"), 5); print("done", round(time.time() - t0, 1))

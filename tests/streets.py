"""Can a car drive on every street? The surface that is really drawn (triangles of the tiles) and everything solid, along the middle of every lane
of the city: uv run python tests/streets.py [show]. TLV_OPEN=1 for the public build."""
import math, sys, json, concurrent.futures as cf, numpy as np, shapely
from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent.parent / "pipeline"))
from osm import *; from shapely import STRtree; import tiles; from tiles import TS; from traffic import offs, box_of
def streets(): return [g for f in sorted((WORK / "traffic").glob("*.json")) for g in json.loads(f.read_text(encoding="utf8"))["graph"]]
def points(G, side=0.):
    """x, y, metres along, street, lane: every half metre of every lane; side: metres to the left of its middle"""
    P = []
    for i, g in enumerate(G):
        L = shapely.linestrings(g["p"]); n = int(L.length / .5)
        if n < 4: continue
        s = np.linspace(0, L.length, n + 1); q = shapely.get_coordinates(shapely.line_interpolate_point(L, s)); d = np.gradient(q, axis=0); d /= np.hypot(*d.T)[:, None] + 1e-9; v = np.column_stack([-d[:, 1], d[:, 0]]); w, k, m, one = g["w"], g["k"], max(1, g["l"]), g["d"]; use = w - k * 2.05; lo = -w / 2 + (2.05 if k == 2 or k and one else 0)
        for j, o in enumerate(offs(use, lo + use / 2, m, one)): P.append(np.column_stack([q + v * (o + side), s, np.full(n + 1, i), np.full(n + 1, j)]))
    return np.concatenate(P)
def surface(a):
    """the height a car finds at each point: the highest surface not more than 1 m above the street's own height"""
    k, p, ref, every = a; f = WORK / "tiles" / f"{k[0]}_{k[1]}.npz"
    if not f.exists(): return np.full(len(p), np.inf)   # past the edge of the model
    d = np.load(f); t = d["gV"][d["gI"]]; t = t[np.abs((t[:, 1, 0] - t[:, 0, 0]) * (t[:, 2, 1] - t[:, 0, 1]) - (t[:, 2, 0] - t[:, 0, 0]) * (t[:, 1, 1] - t[:, 0, 1])) > 1e-3]
    a, b = STRtree(shapely.polygons(t[:, :, :2])).query(shapely.points(p), predicate="dwithin", distance=.01); A, e, g = t[b, 0], t[b, 1] - t[b, 0], t[b, 2] - t[b, 0]; q = p[a] - A[:, :2]; D = e[:, 0] * g[:, 1] - g[:, 0] * e[:, 1]; z = A[:, 2] + e[:, 2] * (q[:, 0] * g[:, 1] - g[:, 0] * q[:, 1]) / D + g[:, 2] * (e[:, 0] * q[:, 1] - q[:, 0] * e[:, 1]) / D
    if every: o = [[] for _ in p]; [o[i].append(h) for i, h in zip(a, z)]; return o
    m = np.full(len(p), -1e3); np.maximum.at(m, a, np.where(z < ref[a] + 1, z, -1e3)); return np.where(m > -900, m, np.nan)
def audit():
    G = streets(); P = points(G); i = P[:, 3].astype(int); br = np.array([bool(g["z"]) and not g.get("u") for g in G]); ref = tiles.Z(P[:, 0], P[:, 1]) + .05; at = np.r_[0, np.cumsum(np.bincount(i, minlength=len(G)))]
    for k in np.flatnonzero(br): m = slice(at[k], at[k + 1]); c = np.array(G[k]["p"]); ref[m] = np.interp(P[m, 2], np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))], G[k]["z"])
    u, v = np.unique(np.floor(P[:, :2] / TS).astype(int), axis=0, return_inverse=True); v = v.ravel(); cut = np.split(np.argsort(v, kind="stable"), np.cumsum(np.bincount(v))[:-1]); z = np.zeros(len(P))
    with cf.ProcessPoolExecutor(12) as ex:
        for q, r in zip(cut, ex.map(surface, [(tuple(a), P[q, :2], ref[q], False) for a, q in zip(u, cut)], chunksize=4)): z[q] = r
        # where that jumps, two surfaces lie close above each other: follow the one a car is on, from the middle of the lane to both ends, as src/roads.js does
        new = np.r_[True, (np.diff(P[:, 3]) != 0) | (np.diff(P[:, 4]) != 0)]; lane = np.cumsum(new) - 1; s0 = np.flatnonzero(new); s1 = np.r_[s0[1:], len(P)]; j = np.abs(np.diff(z)) > .12; bad = np.unique(lane[1:][j & (lane[1:] == lane[:-1])]); w = np.concatenate([np.arange(s0[b], s1[b]) for b in bad]) if len(bad) else np.zeros(0, int); H = {}
        o = np.argsort(v[w], kind="stable"); g = np.split(w[o], np.flatnonzero(np.diff(v[w][o])) + 1)
        for q, r in zip(g, ex.map(surface, [(tuple(u[v[q[0]]]), P[q, :2], ref[q], True) for q in g], chunksize=2)):
            if isinstance(r, list): H.update(zip(q.tolist(), r))
    for b in bad:
        m = (s0[b] + s1[b]) // 2
        for R in (range(m, s1[b]), range(m, s0[b] - 1, -1)):
            y = z[m]
            for k in R:
                c = [h for h in H.get(k, ()) if h < y + .75]
                if c: y = z[k] = max(c)
    ok = np.isfinite(z) | np.isnan(z); P, z, i, ref = P[ok], z[ok], i[ok], ref[ok]; N = 6; same = lambda n: (P[n:, 3] == P[:-n, 3]) & (P[n:, 4] == P[:-n, 4]) & (P[n:, 2] > P[:-n, 2]) & (P[n:, 2] - P[:-n, 2] < .75 * n); step, kick, slope = np.zeros((3, len(z))); step[1:] = np.where(same(1), np.nan_to_num(np.abs(np.diff(z))), 0)
    s = same(2 * N); kick[N:-N] = np.where(s, np.nan_to_num(np.abs(z[2 * N:] - 2 * z[N:-N] + z[:-2 * N]) / 3), 0); slope[N:-N] = np.where(s, np.nan_to_num(np.abs(z[2 * N:] - z[:-2 * N]) / 6), 0); return G, P, z, i, ref, step, kick, slope, br
def wheels(G):
    """where a wheel runs on a kerb while the car is in the middle of its lane: height of the wheel tracks against the middle, across the street"""
    g = [q for q in G if not q["z"] or q.get("u")]; M, *W = (points(g, o)[::2] for o in (0, .8, -.8)); ref = tiles.Z(M[:, 0], M[:, 1]) + .05; L = np.array([shapely.linestrings(q["p"]).length for q in g])[M[:, 3].astype(int)]; r = np.array([q["r"] for q in g])[M[:, 3].astype(int)]; ok = (M[:, 2] > r[:, 0] + 1) & (M[:, 2] < L - r[:, 1] - 1); Z = []
    with cf.ProcessPoolExecutor(12) as ex:
        for n, P in enumerate((M, *W)):
            if n == 1: ref = np.nan_to_num(np.where(np.isfinite(Z[0]), Z[0], 0)) - .65   # what lies up to 35 cm over the middle of the lane, not the deck next to it
            u, v = np.unique(np.floor(P[:, :2] / TS).astype(int), axis=0, return_inverse=True); v = v.ravel(); z = np.zeros(len(P)); cut = np.split(np.argsort(v, kind="stable"), np.cumsum(np.bincount(v))[:-1])
            for q, s in zip(cut, ex.map(surface, [(tuple(a), P[q, :2], ref[q], False) for a, q in zip(u, cut)], chunksize=4)): z[q] = s
            Z.append(z)
    d = np.max([np.abs(z - Z[0]) for z in Z[1:]], 0); return M, np.where(ok & np.isfinite(d) & (d > .10), d, 0), g
def solid(G):
    """what stands less than half a car's width from the middle of a lane"""
    L, own = [], []
    for k, g in enumerate(G):
        if g["z"] and not g.get("u"): continue
        for l in __import__("traffic").lanes(g): L.append(l); own.append(k)
    import turns; L += list(turns.graph(G)); T = STRtree(L); out = {};   # along the lanes, and on every turn at a junction
    near = lambda g, d: np.unique(T.query(g, predicate="dwithin", distance=d)[0]); F = sorted((WORK / "tiles").glob("*.npz"))
    for n, r in (("lamps", .13), ("trees", .2), ("bench", .5)): p = np.concatenate([q[:, :3] for f in F if len(q := np.load(f)[n])]); p = p[p[:, 2] - tiles.Z(*p[:, :2].T) < 3.5, :2] if n == "lamps" else p[:, :2]; out[n] = p[near(shapely.points(p), .92 + r)]   # a lamp on a bridge is not in the way of the street below
    p = np.load(WORK / "poles.npy")[:, :2]; out["signal poles"] = p[near(shapely.points(p), 1.03)]; C = np.concatenate([np.load(f)["cars"] for f in sorted((WORK / "traffic").glob("*.npz"))]); C = C[:, [0, 1, 2, 3, 4]]; out["parked cars"] = C[near(box_of(C), 1.1), :2]
    p = np.array([q for a in json.loads((__import__("config").OUT / "wires.json").read_text(encoding="utf8"))["posts"] for q in ([(a[1], -a[2], a[3])] + ([(a[1] - math.sin(a[5]) * a[6], -a[2] + math.cos(a[5]) * a[6], a[7])] if a[0] == 3 else []))]); k = near(shapely.points(p[:, :2]), 1.05); up = p[k, 2] - tiles.Z(*p[k, :2].T); print("masts on a railway bridge above a lane, metres above the street", np.sort(up).round(1)); out["masts of the overhead line"] = p[k[up < 4], :2]
    B = shapely.from_wkb(np.load(WORK / "outlines.npy", allow_pickle=True)); k = near(B, 1.0); out["buildings"] = shapely.get_coordinates(shapely.centroid(B[k])) if len(k) else np.zeros((0, 2))
    D = json.loads((__import__("config").OUT / "landmarks.json").read_text(encoding="utf8")); W = np.array([shapely.linearrings([(x, -z) for x, z in q]) for d in D.values() for q in (d.get("wall") or d.get("r") or ([d["ring"]] if d.get("ring") else []))], object); k = near(W, .95); out["landmarks"] = shapely.get_coordinates(shapely.centroid(W[k])) if len(k) else np.zeros((0, 2)); return out
if __name__ == "__main__":
    bad = 0
    def check(n, ok, got=""):
        global bad; bad += not ok; print("ok  " if ok else "FAIL", n, "|", got)
    G, P, z, i, ref, step, kick, slope, br = audit(); D = detail_area(); shapely.prepare(D); de = shapely.contains_xy(D, *P[:, :2].T); km = len(z) / 2000
    def worst(v, n=6):
        out = []
        for k in np.argsort(-v)[:6000]:
            if v[k] > 0 and all(np.hypot(*(P[k, :2] - q[0])) > 50 for q in out): out.append((P[k, :2], round(float(v[k]), 2), G[i[k]]["n"][1], "bridge" if br[i[k]] else ""))
            if len(out) == n: break
        return " ".join(f"({p[0]:.0f},{p[1]:.0f} {v} {n} {b})" for p, v, n, b in out)
    print("km of lanes", round(km), "in the detailed cities", round(de.sum() / 2000))
    for n, v, lim in (("holes in the road", np.isnan(z).astype(float), 1e-5), ("steps over 12 cm within half a metre", np.where(step > .12, step, 0), 1e-4), ("sudden changes of slope, over .10 within a car's length", np.where(kick > .10, kick, 0), 1e-4), ("slopes over 18 %", np.where(slope > .18, slope, 0), 1e-4)): s = float((v > 0).mean()); check(f"{n}: under {lim * 1e5:.0f} m in 100 km", s < lim, f"{(v > 0).sum() / 2:.0f} m, in the detailed cities {((v > 0) & de).sum() / 2:.0f} m {worst(v * np.where(de, 1, .5))}")
    M, v, g = wheels(G); dm = shapely.contains_xy(D, *M[:, :2].T); seen = []
    for k in np.argsort(-v)[:3000]:
        if v[k] > 0 and all(np.hypot(*(M[k, :2] - q[0])) > 60 for q in seen): seen.append((M[k, :2], v[k], g[int(M[k, 3])]["n"][1], g[int(M[k, 3])]["w"]))
        if len(seen) > 5: break
    check("a kerb under the wheels: under 20 m in 100 km", (v > 0).mean() < 2e-4, f"{(v > 0).sum()} m, in the detailed cities {((v > 0) & dm).sum()} m " + " ".join(f"({p[0]:.0f},{p[1]:.0f} {h:.2f} {n} {w})" for p, h, n, w in seen))
    for n, p in solid(G).items(): d = shapely.contains_xy(D, *p.T) if len(p) else []; check(f"{n} in the way of a car", len(p) <= 5, f"{len(p)}, in the detailed cities {int(np.sum(d))} {p[np.argsort(~d)][:6].round().astype(int).tolist() if len(p) else ''}")
    print("failed", bad); sys.exit(bad > 0)

"""The curves cars drive over junctions, from every lane into every street they may turn into: the same ones as plan() in src/traffic.js. Nothing solid may stand there."""
import collections, numpy as np, shapely
key = lambda p: (round(float(p[0]), 1), round(float(p[1]), 1))
def lanes_of(r):
    """metres to the right of the way of driving, the leftmost lane first; for driving along the line (1) and against it (-1)"""
    w, p, one = r["w"], r["p"], r["one"]; use = w - p * 2.05; mid = -w / 2 + (2.05 if p == 2 or p and one else 0) + use / 2; n = max(1, r["lanes"] if one else r["lanes"] >> 1)
    if one: return {1: [-mid - use / 2 + use * (i + .5) / n for i in range(n)]}
    if use < 4.3: return {f: [-f * mid] * n for f in (1, -1)}
    if use < 5.2: return {f: [-f * mid + max(use / 2 - 1.15, .2)] * n for f in (1, -1)}
    return {f: [-f * mid + use / 2 * (i + .5) / n for i in range(n)] for f in (1, -1)}
def turns(R, nodes=False):
    """R: pieces of street as traffic.cut() and traffic.network() leave them"""
    I, O = collections.defaultdict(list), collections.defaultdict(list)
    for k, r in enumerate(R):
        c0 = r["xyz"][:, :2]; l0 = np.r_[0, np.cumsum(np.hypot(*np.diff(c0, axis=0).T))]
        for f, off in lanes_of(r).items():
            c, l = (c0, l0) if f > 0 else (c0[::-1], l0[-1] - l0[::-1]); r0, r1 = r["r"] if f > 0 else r["r"][::-1]
            def at(d, o): i = int(np.clip(np.searchsorted(l, d), 1, len(l) - 1)); u = (c[i] - c[i - 1]) / max(l[i] - l[i - 1], 1e-6); return (*(c[i - 1] + u * (d - l[i - 1]) + np.array([u[1], -u[0]]) * o), *u)
            i, j = max(1, min(int(np.searchsorted(l, 6)), len(c) - 1)), min(len(c) - 2, max(int(np.searchsorted(l, l[-1] - 6, "right")) - 1, 0)); d0, d1 = c[i] - c[0], c[-1] - c[j]; d0, d1 = d0 / np.hypot(*d0), d1 / np.hypot(*d1)
            O[key(c[0])].append((k, d0, [at(r0, o) for o in off])); I[key(c[-1])].append((k, d1, [at(l[-1] - r1, o) for o in off]))
    out, at_, t = [], [], np.linspace(0, 1, 9)[:, None]; B0, B1, B2, B3 = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3
    for q, A in I.items():
        for k, d1, a in A:
            for m, d0, b in O.get(q, ()):
                tu, cr = d0 @ d1, d1[1] * d0[0] - d1[0] * d0[1]
                if m == k or tu < -.75 or R[k]["br"] and R[m]["br"]: continue
                n = len(a); g = (range(n) if tu > .8 and abs(cr) <= .12 else [n - 1] if cr > 0 else [0])
                for i in g:
                    j = (len(b) - 1 if cr > 0 else 0) if tu <= .8 else (0 if cr < -.12 else len(b) - n + i) if len(b) >= n else min(i, len(b) - 1); p, e = a[i], b[j]; h = np.hypot(e[0] - p[0], e[1] - p[1]) * .39
                    if h < .1: continue
                    P, E = np.array(p[:2]), np.array(e[:2]); out.append(shapely.linestrings(B0 * P + B1 * (P + np.array(p[2:]) * h) + B2 * (E - np.array(e[2:]) * h) + B3 * E)); at_.append(q)
    return (np.array(out, object), at_) if nodes else np.array(out, object)
_houses = None
def widen(R, N, tries=(5., 4.2, 3.5), room=2.4):
    """A car cannot turn on the spot: every turn begins far enough before the junction for a radius of 5 m, or of 4.2 or 3.5 m where a house stands on the corner.
    R, N: pieces and nodes as network() makes them; N: node -> [(piece, end, direction away from the node)]"""
    global _houses; from osm import layer
    if _houses is None: A = layer("area"); G = np.array([g for g, t in zip(A.g, A.t) if t.get("building", "no") not in ("no", "roof", "demolished")], object); _houses = shapely.STRtree(G)
    off = [lanes_of(r) for r in R]; base = [list(r["r"]) for r in R]; near = lambda L: (lambda q: np.bincount(q[0][0], weights=q[1], minlength=len(L)) + np.where(np.isin(np.arange(len(L)), q[0][0]), 0, 99.))(_houses.query_nearest(L, max_distance=6, return_distance=True, all_matches=False))
    def clear():
        L, q = turns(R, True); d = near(L); out = {}
        for k, v in zip(q, d): out[k] = min(out.get(k, 99.), v)
        return out
    def want(radius):
        W = {}
        for A in N.values():
            for k, e, d in A:
                x = 0
                for j, i, f in A:
                    co = float(d @ f)
                    if j == k or co < -.8 or co > .75: continue
                    s = d[1] * f[0] - d[0] * f[1]; t = ((1 + co) / (1 - co)) ** .5   # s: into the other street it goes left (-) or right (+)
                    a, b = off[k].get(1 if e else -1), off[j].get(-1 if i else 1)
                    if a and b: x = max(x, (radius + (a[-1] if s > 0 else -a[0])) * t)
                    a, b = off[k].get(-1 if e else 1), off[j].get(1 if i else -1)
                    if a and b: x = max(x, (radius + (a[-1] if s < 0 else -a[0])) * t)
                W[k, e] = x
        return W
    was = clear(); todo = {q: A for q, A in N.items() if len(A) > 1}; n = []
    for radius in tries:
        W = want(radius)
        for A in todo.values():
            for k, e, _ in A: R[k]["r"][e] = round(max(base[k][e], min(W[k, e], 12., .45 * R[k]["L"])), 1)
        now = clear(); bad = {q: A for q, A in todo.items() if now.get(q, 99.) < min(room, was.get(q, 99.) - .05)}; n.append(len(todo) - len(bad)); todo = bad
        for A in todo.values():
            for k, e, _ in A: R[k]["r"][e] = base[k][e]
    print("junctions with turns of a radius of", dict(zip(tries, n)), "as they were, for the houses beside them", len(todo), flush=True)
def tapers(R, long=15.):
    """where a street goes on wider than it came, the narrower part opens up over its last metres instead of at a corner of the kerb"""
    N = collections.defaultdict(list); out = []
    for k, r in enumerate(R):
        if r["br"]: continue
        c = r["xyz"][:, :2]
        for q in (c, c[::-1]): l = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; i = max(1, min(int(np.searchsorted(l, 6)), len(q) - 1)); d = q[i] - q[0]; N[key(q[0])].append((k, q, l, d / np.hypot(*d)))
    def strip(q, l, s, h): p = np.column_stack([np.interp(s, l, q[:, a]) for a in (0, 1)]); d = np.gradient(p, axis=0); d /= np.hypot(*d.T)[:, None] + 1e-9; n = np.column_stack([-d[:, 1], d[:, 0]]) * h[:, None]; return shapely.make_valid(shapely.Polygon(np.concatenate([p + n, (p - n)[::-1]])))
    for A in N.values():
        for k, q, l, d in A:
            for m, p, g, e in A:
                w, v = R[k]["w"], R[m]["w"]
                if m == k or d @ e > -.9 or v - w < .4 or min(l[-1], g[-1]) < 1: continue
                t = min(long, l[-1] * .9); s = np.linspace(0, t, 6); f = 1 - s / t; out.append(strip(q, l, s, w / 2 + (v - w) / 2 * f * f * (3 - 2 * f))); s = np.linspace(0, min(9., g[-1]), 4); out.append(strip(p, g, s, np.full(4, v / 2)))
    return np.array([g for g in out if g.area > .5], object)
def corridors(R, half=1.45):
    """the ground a car covers on every turn, from streets with their lanes (tiles.setup); bridges left out"""
    import traffic; Q = traffic.cut([{**r, "sp": 0, "name": ""} for r in R if r["k"] >= 1 and len(r["xyz"]) > 1], np.zeros((0, 4))); traffic.network(Q, np.zeros((0, 5)), np.zeros((0, 4))); L = turns(Q); print("turns at junctions", len(L), flush=True)
    c = np.array([shapely.get_coordinates(l) for l in L]); a, b = c[:, 1] - c[:, 0], c[:, -1] - c[:, -2]; bend = np.abs(np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1))); n_ = shapely.length(L); X = [shapely.linestrings([q[-1], q[-1] + v / (np.hypot(*v) + 1e-9) * 8]) for q, v, w, l in zip(c, b, bend, n_) if w > 1.1 and l < 9]; W = np.concatenate([tapers(Q), shapely.buffer(X, half + .9, quad_segs=3)]) if X else tapers(Q);   # out of a tight corner a car swings wide
    print("pieces of kerb where streets widen", len(W)); return L, np.concatenate([shapely.buffer(L, half + np.clip(4 * bend / np.maximum(shapely.length(L), 2), 0, 1.7), quad_segs=3), W])   # the back wheels cut the corner: by half the wheelbase squared over the radius
def graph(G):
    """the same, from the streets as they are written for the page"""
    return turns([dict(xyz=np.array(g["p"]), w=g["w"], p=g["k"], one=bool(g["d"]), lanes=max(1, g["l"]), r=g["r"], br=bool(g["z"]) and not g.get("u")) for g in G])

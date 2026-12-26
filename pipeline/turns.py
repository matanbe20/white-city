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
def turns(R):
    """R: pieces of street as traffic.cut() and traffic.network() leave them"""
    I, O = collections.defaultdict(list), collections.defaultdict(list)
    for k, r in enumerate(R):
        c0 = r["xyz"][:, :2]; l0 = np.r_[0, np.cumsum(np.hypot(*np.diff(c0, axis=0).T))]
        for f, off in lanes_of(r).items():
            c, l = (c0, l0) if f > 0 else (c0[::-1], l0[-1] - l0[::-1]); r0, r1 = r["r"] if f > 0 else r["r"][::-1]
            def at(d, o): i = int(np.clip(np.searchsorted(l, d), 1, len(l) - 1)); u = (c[i] - c[i - 1]) / max(l[i] - l[i - 1], 1e-6); return (*(c[i - 1] + u * (d - l[i - 1]) + np.array([u[1], -u[0]]) * o), *u)
            i, j = max(1, min(int(np.searchsorted(l, 6)), len(c) - 1)), min(len(c) - 2, max(int(np.searchsorted(l, l[-1] - 6, "right")) - 1, 0)); d0, d1 = c[i] - c[0], c[-1] - c[j]; d0, d1 = d0 / np.hypot(*d0), d1 / np.hypot(*d1)
            O[key(c[0])].append((k, d0, [at(r0, o) for o in off])); I[key(c[-1])].append((k, d1, [at(l[-1] - r1, o) for o in off]))
    out, t = [], np.linspace(0, 1, 9)[:, None]; B0, B1, B2, B3 = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3
    for q, A in I.items():
        for k, d1, a in A:
            for m, d0, b in O.get(q, ()):
                tu, cr = d0 @ d1, d1[1] * d0[0] - d1[0] * d0[1]
                if m == k or tu < -.75 or R[k]["br"] and R[m]["br"]: continue
                n = len(a); g = (range(n) if tu > .8 and abs(cr) <= .12 else [n - 1] if cr > 0 else [0])
                for i in g:
                    j = (len(b) - 1 if cr > 0 else 0) if tu <= .8 else (0 if cr < -.12 else len(b) - n + i) if len(b) >= n else min(i, len(b) - 1); p, e = a[i], b[j]; h = np.hypot(e[0] - p[0], e[1] - p[1]) * .39
                    if h < .1: continue
                    P, E = np.array(p[:2]), np.array(e[:2]); out.append(shapely.linestrings(B0 * P + B1 * (P + np.array(p[2:]) * h) + B2 * (E - np.array(e[2:]) * h) + B3 * E))
    return np.array(out, object)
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

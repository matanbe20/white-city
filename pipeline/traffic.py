"""What moves and stands in the streets: the network cars drive on, traffic lights and stop lines, parked cars, and the strips of pavement people walk on.
Run after tiles.py, before export.py -> work/traffic/{i}_{j}.json + .npz. Streets, crossings, signals, car parks and footpaths are mapped; single parked cars are laid out by rule."""
import collections, concurrent.futures as cf, heapq, json, math, pickle, re, sys, time, zlib, numpy as np, shapely
from shapely import STRtree
from scipy.spatial import cKDTree
from osm import *; import tayelet; import tiles; from tiles import TS, Z
key = lambda p: (round(float(p[0]), 1), round(float(p[1]), 1)); T = {}
def unit(v): return v / (np.hypot(*v) + 1e-9)
def cut(R, sig):
    """streets cut at every point they share, and at lone signals"""
    n = collections.Counter(); ends = set()
    for r in R:
        q = [key(p) for p in r["xyz"]]; n.update(q); ends |= {q[0], q[-1]}
    node = {k for k, v in n.items() if v > 1} | ends; many = cKDTree(np.array([k for k in node if n[k] > 1])); out = []; lone = many.query(sig[:, :2])[0] > 26 if len(sig) else np.zeros(0, bool); st = STRtree([shapely.linestrings(r["xyz"][:, :2]) for r in R]); mark = collections.defaultdict(list)
    for x, y in zip(*st.query_nearest(shapely.points(sig[lone][:, :2]), max_distance=22, all_matches=False)):
        g = st.geometries[y]; s = g.project(shapely.Point(sig[lone][x, :2]))
        if 12 < s < g.length - 12 and all(abs(s - v) > 20 for v in mark[y]): mark[y].append(s)
    for k, r in enumerate(R):
        c = r["xyz"]
        if mark.get(k): l = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]; s = np.array(mark[k]); a = np.concatenate([l, s]); o = np.argsort(a, kind="stable"); c = np.concatenate([c, np.column_stack([np.interp(s, l, c[:, j]) for j in range(3)])])[o]; new = {key(p) for p in c} - {key(p) for p in r["xyz"]}
        else: new = set()
        i0 = 0
        for i in range(1, len(c)):
            if i == len(c) - 1 or key(c[i]) in node or key(c[i]) in new:
                p = c[i0:i + 1]; i0 = i; d = np.hypot(*np.diff(p[:, :2], axis=0).T)
                if d.sum() > .3 and key(p[0]) != key(p[-1]): out.append({**{q: r[q] for q in ("k", "w", "p", "one", "lanes", "sp", "name", "br")}, "xyz": p[np.r_[True, d > .05]], "L": float(d.sum())})
    return out
def network(R, cross, sig):
    """stop lines and signal phases at both ends of every piece"""
    N = collections.defaultdict(list)
    for k, r in enumerate(R):
        c = r["xyz"][:, :2]; r["e"], r["r"] = [0, 0], [0, 0]
        for e, q in enumerate((c, c[::-1])): l = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; j = min(np.searchsorted(l, 8), len(q) - 1); N[key(q[0])].append((k, e, unit(q[j] - q[0])))
    kc = cKDTree(cross[:, :2]) if len(cross) else None
    for A in N.values():
        for k, e, d in A:
            r = R[k]; x = 0
            for j, _, f in A:
                if j == k: continue
                co, si = float(d @ f), max(abs(d[0] * f[1] - d[1] * f[0]), .5)
                if co < -.9: x = max(x, 0 if len(A) > 2 else min(5, .4 * r["L"])); continue
                x = max(x, (R[j]["w"] / 2 + r["w"] / 2 * max(co, 0)) / si + .8) if len(A) > 2 else max(x, 5)
            r["r"][e] = round(min(x, .45 * r["L"]), 1)
    __import__("turns").widen(R, N)
    group = {}   # signals that stand together work together
    if len(sig):
        t = cKDTree(sig[:, :2]); up = np.arange(len(sig)); find = lambda a: a if up[a] == a else find(up[a])
        for a, b in t.query_pairs(32): up[find(a)] = find(b)
        cl = np.array([find(a) for a in range(len(sig))]); code = np.zeros(len(sig)); P = list(N); PT = np.array(P); d, i = t.query(PT); full = {P[a]: cl[i[a]] for a in range(len(P)) if len(N[P[a]]) > 2 and d[a] < 24 or len(N[P[a]]) == 2 and d[a] < 13}; big = {}
        for p, c in full.items():
            for k, e, f in N[p]: w = (R[k]["k"], R[k]["w"], k); big[c] = max(big.get(c, ((-1,), None)), (w, tuple(f)))
        phase = {c: (zlib.crc32(str(key(sig[c])).encode()) % 90) / 100 for c in set(cl)}; axis = lambda c, f: 1 + (abs(f[0] * big[c][1][0] + f[1] * big[c][1][1]) < .7) + phase[c] if c in big else 1 + phase[c]
        for p, c in full.items():
            for k, e, f in N[p]: q = R[k]["xyz"]; o = key(q[0] if e else q[-1]); R[k]["e"][e] = -1 if full.get(o) == c and R[k]["L"] < 60 else round(axis(c, f), 2)
        code = np.array([axis(c, (math.cos(a), math.sin(a))) for c, a in zip(cl, sig[:, 2])]); print("signal poles", len(sig), "junctions with lights", len(set(full.values())))
    else: code = np.zeros(0)
    for r in R:   # where cars wait: before the zebra, not on it
        c = r["xyz"][:, :2]; r["q"] = list(r["r"])
        if not kc or max(r["e"]) == 0 and r["L"] < 14: continue
        g = shapely.linestrings(c); D = [float(g.project(shapely.Point(cross[i, :2]))) for i in kc.query_ball_point(c.mean(0), r["L"] / 2 + 30) if shapely.distance(g, shapely.Point(cross[i, :2])) < 1.5]
        for e in (0, 1):
            V = sorted(r["L"] - v if e else v for v in D); reach = r["r"][e] + (20 if r["e"][e] >= 1 else 8)
            for v in V:
                if v < reach: r["q"][e] = max(r["q"][e], v + 3.2); reach = max(reach, v + 7)   # a zebra in two parts
            r["q"][e] = round(min(r["q"][e], max(r["r"][e], .8 * r["L"])), 1)
    print("pieces", len(R), "nodes", len(N), "real junctions", sum(len(a) > 2 for a in N.values())); return code
def poles(R):
    """A pole at every stop line with lights: on the right-hand pavement, at the line where cars wait. No place there: up to 24 m back, then on the left. -> x, y, direction, reach of the arm, phase"""
    S = tiles.S; G = S["street"][1]; T = S["street"][0]; O = shapely.from_wkb(np.load(WORK / "outlines.npy", allow_pickle=True)); H = STRtree(O); out, n, lost = [], [0, 0, 0], 0; own = np.array([r["k"] >= 0 and not r["br"] for r in S["R"]]); tram = np.array([r["rail"] for r in S["R"]])
    for r in R:
        c = r["xyz"][:, :2]; g = shapely.linestrings(c)
        for e in ((1,) if r["one"] else (0, 1)):   # driving towards this end
            if r["e"][e] < 1: continue
            if r["br"]: n[2] += 1; continue
            mid = g.interpolate(r["L"] - r["q"][e] if e else r["q"][e]); I = T.query(mid, predicate="dwithin", distance=40); far = shapely.union_all([*S["cap"][I[own[I]]], *S["turns"][1][S["turns"][0].query(mid, predicate="dwithin", distance=40)]]).buffer(4.5, quad_segs=3).buffer(-4.1, quad_segs=3); shapely.prepare(far); best = None
            near = O[H.query(mid, predicate="dwithin", distance=40)]; tr = G[I[tram[I]]]
            for side, wide in ((1, 3.6), (1, 9), (-1, 3.6)):   # on the right; on the right behind a cycle path or a lay-by; on the left
                for back in np.arange(0, 25, 1.5):
                    s = r["q"][e] + back
                    if s > r["L"] - 1: break
                    s = r["L"] - s if e else s; a, b = (np.array(g.interpolate(float(np.clip(s + o, 0, r["L"]))).coords[0]) for o in (-.8, .8)); d = unit(b - a) * (1 if e else -1); v = np.array([d[1], -d[0]]) * side
                    for o in np.arange(r["w"] / 2 + .5, r["w"] / 2 + wide, .3):
                        p = (a + b) / 2 + v * o; q = shapely.Point(p)
                        if shapely.contains_xy(far, *p) or len(near) and shapely.distance(near, q).min() < .3 or len(tr) and shapely.distance(tr, q).min() < 2.2: continue
                        best = (*p, math.atan2(d[1], d[0]), min(r["w"] / 2 + wide / 9, 6) if side > 0 else -min(r["w"] / 2, 5), r["e"][e]); break
                    if best: break
                if best: n[side < 0] += 1; break
            if best: out.append(best)
            else: lost += 1
    out = np.array(out).reshape(-1, 5); keep = np.ones(len(out), bool)
    for a, b in sorted(cKDTree(out[:, :2]).query_pairs(6)):
        if keep[a] and keep[b] and math.cos(out[a, 2] - out[b, 2]) > .8: keep[b] = False
    print("signal poles on the right", n[0], "on the left", n[1], "stop lines on bridges", n[2], "without a place", lost, "doubles", int((~keep).sum())); return out[keep]
def buses(R, stops):
    """which bus lines use which street, in which direction. The map names the lines at every stop; between two stops a line takes the shortest way, side streets counting double.
    R[k]["b"]: lines along and against the drawing direction; R[k]["bs"]: stops as [metres, direction, lines]"""
    G = np.array([shapely.linestrings(r["xyz"][:, :2]) for r in R], object); st = STRtree(G); at = collections.defaultdict(list); lost = 0; S = []
    for x, y, tx, ty, ref in stops:
        p, best = shapely.Point(x, y), None; L = {l for l in re.split(r"[;,\s]+", ref) if re.fullmatch(r"\d{1,3}א?", l)}
        for k in st.query(p, predicate="dwithin", distance=26):
            r = R[k]
            if r["k"] < 1 or r["k"] > 5 or r["br"]: continue
            s = G[k].project(p); a, b = (np.array(G[k].interpolate(np.clip(s + o, 0, G[k].length)).coords[0]) for o in (-1, 1)); d = unit(b - a); c = d @ (tx, ty)
            if abs(c) > .7: e = G[k].distance(p) - r["w"] / 2; best = min(best or (1e9,), (e, int(k), 1 if r["one"] or c > 0 else -1, s))
        if not best: lost += 1; continue
        S.append((*best[1:], L)); at[best[1], best[2]].append(len(S) - 1); R[best[1]].setdefault("bs", []).append([round(best[3], 1), best[2], ",".join(sorted(L, key=lambda l: (len(l), l)))])
    end = collections.defaultdict(list); D = {}
    for k, r in enumerate(R):
        c = r["xyz"][:, :2]; l = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; i, j = min(np.searchsorted(l, 6), len(c) - 1), max(np.searchsorted(l, l[-1] - 6) - 1, 0); u, v = unit(c[i] - c[0]), unit(c[-1] - c[j])
        for f in ((1,) if r["one"] else (1, -1)): D[k, f] = (u, v, key(c[-1])) if f > 0 else (-v, -u, key(c[0])); end[key(c[0] if f > 0 else c[-1])].append((k, f))
    use = collections.defaultdict(set); found = miss = 0; W = lambda k: R[k]["L"] * (2 if R[k]["k"] < 2 else 1)
    for k0, f0, s0, L in S:
        want = set(L); along = lambda s, f, k: s if f > 0 else R[k]["L"] - s; a0 = along(s0, f0, k0); Q = [(R[k0]["L"] - a0, k0, f0)]; came = {(k0, f0): None}; done = set()
        for j in at[k0, f0]:   # the next stop in the same street
            if along(S[j][2], f0, k0) > a0 + 5: use[k0, f0] |= want & S[j][3]; found += len(want & S[j][3]); want -= S[j][3]
        while Q and want:
            w, k, f = heapq.heappop(Q)
            if (k, f) in done or w > 2600: continue
            done.add((k, f))
            if (k, f) != (k0, f0):
                hit = set().union(*(S[j][3] for j in at.get((k, f), ()))) & want
                if hit:
                    e = (k, f)
                    while e: use[e] |= hit; e = came[e]
                    want -= hit; found += len(hit)
            for e in end[D[k, f][2]]:
                if e[0] == k or e in done or D[k, f][1] @ D[e][0] < -.75: continue
                q = w + W(e[0]) + 15
                if e not in came or q < came.get(("w", e), 1e9): came[e] = (k, f); came["w", e] = q; heapq.heappush(Q, (q, *e))
        miss += len(want)
    for (k, f), L in use.items(): R[k].setdefault("b", ["", ""])[0 if f > 0 else 1] = ",".join(sorted(L, key=lambda l: (len(l), l)))
    print("bus stops on a street", len(S), "without", lost, "| lines", len({l for s in S for l in s[3]}), "| ways to the next stop found", found, "ends of lines or outside the map", miss, "| km with lines", round(sum(R[k]["L"] for k, _ in use) / 1000))
SIZE = [4.8, 4.6, 5.6, 3.9]; rng = lambda i, j: np.random.default_rng(i * 7919 + j * 104729 + 10 ** 9)
def blockers(box, *names):
    L = [shapely.intersection(shapely.make_valid(g[q]), box) for t, g in (tiles.S[n] for n in names) for q in [t.query(box, predicate="intersects")] if len(q)]; return shapely.union_all(np.concatenate(L)) if L else shapely.Polygon()
def lots(b, G, near, solid):
    """rows across the aisles of mapped open car parks"""
    S = tiles.S; out = []; box = shapely.box(*b)
    for k in T["aisle"][0].query(box, predicate="intersects"):
        g = T["aisle"][1][k]; m = g.interpolate(.5, normalized=True)
        if not (b[0] <= m.x < b[2] and b[1] <= m.y < b[3]) or g.length < 8: continue
        area = shapely.union_all(S["parking"][1][S["parking"][0].query(g, predicate="intersects")]) if len(S["parking"][0].query(g, predicate="intersects")) else None
        if area is None or area.area < 250: continue
        n = int((g.length - 3) // 2.6); s = 1.5 + (np.arange(n) + .5) * 2.6; p = shapely.get_coordinates(shapely.line_interpolate_point(g, s)); q = shapely.get_coordinates(shapely.line_interpolate_point(g, s + .3)); d = q - p; d /= np.hypot(*d.T)[:, None] + 1e-9; v = np.column_stack([-d[:, 1], d[:, 0]])
        for f in (1, -1):
            c = p + v * f * 5.2; e = c + v * f * 2.2; ok = shapely.contains_xy(area, c) & shapely.contains_xy(area, e); out += [(x, y, math.atan2(w[1] * f, w[0] * f) + (math.pi if near.random() < .3 else 0), 1) for (x, y), w in zip(c[ok], v[ok])]
    for g in T["lots"][1][T["lots"][0].query(box, predicate="intersects")]:   # car parks without mapped aisles: double rows along the longer side
        m = g.representative_point()
        if not (b[0] <= m.x < b[2] and b[1] <= m.y < b[3]) or not 300 < g.area < 60000 or len(T["aisle"][0].query(g, predicate="intersects")): continue
        r = shapely.get_coordinates(shapely.minimum_rotated_rectangle(g)); e = [r[1] - r[0], r[2] - r[1]]; w = [float(np.hypot(*x)) for x in e]; k = int(w[1] > w[0]); u, v = e[k] / w[k], e[1 - k] / max(w[1 - k], .1); L, W = w[k], w[1 - k]
        if W < 9: continue
        at = [q for i in range(int(W // 16.4) + 1) for q in (i * 16.4 + 3, i * 16.4 + 14) if q < W - 2.6]; x = np.arange(4, L - 3, 2.6); x = x[np.arange(len(x)) % 16 != 15]
        if not at or not len(x): continue
        c = (r[0] + x[None, :, None] * u + np.array(at)[:, None, None] * v).reshape(-1, 2); f = np.repeat([1 if round((q - 3) % 16.4) else -1 for q in at], len(x)); ok = np.all([shapely.contains_xy(g, c + v * i + u * j) for i in (-2.4, 2.4) for j in (-1, 1)], 0)
        out += [(*p, math.atan2(v[1] * s, v[0] * s) + (math.pi if near.random() < .3 else 0), 1) for p, s in zip(c[ok], f[ok])]
    return out
def tile(kij):
    i, j = kij; S = tiles.S; b = (i * TS, j * TS, (i + 1) * TS, (j + 1) * TS); r0 = rng(i, j); own = T["own"].get(kij, []); R = T["R"]; foot = T["fown"].get(kij, []); cars, graph, walks = [], [], []
    if not own and not foot: return None
    C = [R[k]["xyz"][:, :2] for k in own] + [shapely.get_coordinates(T["foot"][k][0]) for k in foot]; a = np.concatenate(C); box = shapely.box(*(np.maximum(a.min(0), [b[0] - 300, b[1] - 300]) - 14), *(np.minimum(a.max(0), [b[2] + 300, b[3] + 300]) + 14)); q = S["street"][0].query(box, predicate="intersects"); SR = S["R"]
    road = [S["cap"][k] for k in q if SR[k]["k"] >= 1 and not SR[k]["br"]]; road += list(S["turns"][1][S["turns"][0].query(box, predicate="intersects")]) if road else []; road = shapely.intersection(shapely.union_all(road), box).buffer(4.5, quad_segs=3).buffer(-4.5, quad_segs=3) if road else shapely.Polygon(); shapely.prepare(road)
    O = T["solid"][1][T["solid"][0].query(box, predicate="intersects")]; house = shapely.union_all([g if g.is_valid else shapely.make_valid(g) for g in O]) if len(O) else shapely.Polygon(); wet = blockers(box, "lake", "pool", "bed", "sea", "flight"); wall = house.buffer(.4, quad_segs=1); [shapely.prepare(g) for g in (house, wall, wet)]   # a walker is wider than a point
    rl = [S["street"][1][k] for k in q if SR[k]["rail"] and not SR[k]["br"]]; wet = shapely.union_all([wet, shapely.intersection(shapely.buffer(shapely.union_all(rl), 2.0), box)]) if rl else wet; shapely.prepare(wet)   # nobody strolls on the tracks
    tr = T["posts"]; ti = tr.query_ball_point([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2], 420); posts = cKDTree(tr.data[ti]) if ti else None
    # parked cars
    side = [k for k in own if R[k]["p"] and R[k]["k"] in (1, 2, 3) and not R[k]["br"] and R[k]["L"] > 18]; oth = [k for k in q if SR[k]["k"] >= 0 and not SR[k]["br"]]; OG = STRtree(S["street"][1][oth]) if oth else None; zebra = T["zebra"]
    for k in side:
        r = R[k]; g = shapely.linestrings(r["xyz"][:, :2]); full = .93 if T["core"](r["xyz"][0]) else .82
        for f in ((1, -1) if r["p"] == 2 else (-1,) if r["one"] else (1,)):   # f 1: left of the drawing direction; one-way streets park on the right
            s = max(r["r"][0], 4) + (8 if r["r"][0] > 1 else 1) + r0.random() * 2; end = r["L"] - max(r["r"][1], 4) - (8 if r["r"][1] > 1 else 1)   # nobody parks within 12 m of a junction: that is the law, and the room a turning car needs
            while s < end:
                n = int(r0.choice(4, p=[.33, .30, .06, .31])); L = SIZE[n]; m = s + L / 2; s += L + .45 + r0.random() * .8
                if m + L / 2 > end or r0.random() > full: continue
                p, u = (np.array(shapely.get_coordinates(g.interpolate(m + e))[0]) for e in (0, .5)); d = unit(u - p); v = np.array([-d[1], d[0]]); c = p + v * f * (r["w"] / 2 - 1.0)
                if zebra is not None and zebra.query(p)[0] < 7: continue
                if any(-19 < (c - q[:2]) @ q[2:] < 12 and abs((c - q[:2]) @ (-q[3], q[2])) < 5 for q in T["stops"][T["stopt"].query_ball_point(c, 20)]): continue   # the bay of a bus stop
                pts = np.array([c + d * L / 2 * e - v * f * .8 * h for e in (-1, 0, 1) for h in (0, 1)])
                if not shapely.contains_xy(road, pts).all(): continue
                near = [oth[x] for x in OG.query(shapely.Point(c), predicate="dwithin", distance=9)]; me = S["street"][1]
                if any(me[x].distance(shapely.Point(c)) < SR[x]["w"] / 2 + 1.6 and me[x].distance(shapely.Point(p)) > .4 for x in near): continue   # the mouth of a side street or a driveway
                way = d if f < 0 or r["one"] else -d; cars.append((c[0], c[1], math.atan2(way[1], way[0]), n, 0))
    L2 = lots(b, None, r0, house)
    if L2: A = np.array(L2); ok = ~shapely.contains_xy(house, A[:, :2]) & ~shapely.contains_xy(road, A[:, :2]) & (r0.random(len(A)) < .72); A = A[ok]; A[:, 3] = r0.choice(4, len(A), p=[.35, .31, .03, .31]); cars += [(*v, .13) for v in A]
    if cars:   # nothing stands in a trunk, a lamp or another car
        A = np.array(cars); sp = np.array(SIZE)[A[:, 3].astype(int)] / 2; D = np.column_stack([np.cos(A[:, 2]), np.sin(A[:, 2])]); keep = np.ones(len(A), bool); t = cKDTree(A[:, :2])
        if posts:
            for n, I in enumerate(posts.query_ball_point(A[:, :2], 3.2)):
                if I: v = posts.data[I] - A[n, :2]; keep[n] = not ((abs(v @ D[n]) < sp[n] + .2) & (abs(v @ np.array([-D[n, 1], D[n, 0]])) < 1.12)).any()
        def hit(m, n): v = A[n, :2] - A[m, :2]; return all(abs(v @ u) < sum(sp[z] * abs(D[z] @ u) + .92 * abs(D[z, 0] * u[1] - D[z, 1] * u[0]) for z in (m, n)) for w in (m, n) for u in (D[w], np.array([-D[w, 1], D[w, 0]])))
        for m, n in sorted(t.query_pairs(5.8)):
            if keep[m] and keep[n] and hit(m, n): keep[n] = False
        cars = A[keep]
    # where people walk
    def strip(P, lo, hi, step=3., D=.4, m=1.):
        l = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; n = int(l[-1] // step)
        if n < 3: return []
        s = np.arange(n + 1) * step; p = np.column_stack([np.interp(s, l, P[:, z]) for z in (0, 1)]); x = np.clip(np.searchsorted(l, s, "right") - 1, 0, len(P) - 2); d = P[x + 1] - P[x]; d /= np.hypot(*d.T)[:, None] + 1e-9; off = np.arange(lo, hi + .01, D); v = np.column_stack([d[:, 1], -d[:, 0]]); q = (p[:, None] + off[None, :, None] * v[:, None]).reshape(-1, 2); bad = shapely.contains_xy(road, q) | shapely.contains_xy(wall, q) | shapely.contains_xy(wet, q)
        if JLM: bad |= shapely.dwithin(shapely.points(q), T["walls"], 1.7)   # nobody walks through a retaining wall
        if posts: bad |= posts.query(q, distance_upper_bound=.55)[0] < .55
        ok = ~bad.reshape(n + 1, -1); out, cur = [], None
        for z in range(n + 1):
            e = np.flatnonzero(np.diff(np.r_[0, ok[z].astype(int), 0])).reshape(-1, 2); w = max(e, key=lambda a: a[1] - a[0]) if len(e) else None; w = None if w is None or w[1] - w[0] < 2 else (off[w[0]] * 10, off[w[1] - 1] * 10)
            if cur and w and abs(w[0] - cur[1][-2]) < 14: cur[1].extend(w)
            else: cur = [float(s[z]), list(w)] if w else None; out += [cur] if cur else []
        return [[round(a), m, [int(round(x)) for x in w]] for a, w in out if len(w) >= 8]
    shops = T["shops"]; busy = lambda p: round(float(min(5, .35 + len(shops.query_ball_point(p, 55)) / 5)), 1)
    for k in own:
        r = R[k]; P = r["xyz"][:, :2]; o = dict(p=np.round(P, 2).tolist(), z=np.round(r["xyz"][:, 2], 2).tolist() if r["br"] else rough(P), d=int(r["one"]), l=r["lanes"], k=r["p"], w=round(r["w"], 1), t=r["k"], s=r["sp"], n=r["name"][:2], e=r["e"], r=r["r"], q=r["q"], **{q: r[q] for q in ("b", "bs") if q in r})
        if 1 <= r["k"] <= 4 and not r["br"] and r["L"] > 10 and T["detail"](P[0]): m = busy(P[len(P) // 2]); o["wk"] = strip(P, r["w"] / 2 + .5, r["w"] / 2 + 2.9, m=m) + strip(P, -r["w"] / 2 - 2.9, -r["w"] / 2 - .5, m=m)
        if not r["br"] and o["z"]: o["u"] = 1   # it lies on the ground all the same
        graph.append(o)
    for k in foot:
        g, hw, m = T["foot"][k]; P = shapely.get_coordinates(g); mid = P[len(P) // 2]
        if g.length < 12 or not T["detail"](mid): continue
        w = strip(P, -hw, hw, m=max(m, busy(mid) * (1.5 if m > 1 else .6)))
        if w: walks.append(dict(p=np.round(P, 1).tolist(), wk=w))
    A = np.array(cars, "f8").reshape(-1, 5); (WORK / "traffic" / f"{i}_{j}.json").write_text(json.dumps(dict(graph=graph, walks=walks), ensure_ascii=False, separators=(",", ":")), encoding="utf8"); np.savez(WORK / "traffic" / f"{i}_{j}.npz", cars=np.column_stack([A[:, :2], Z(A[:, 0], A[:, 1]) + A[:, 4] if len(A) else np.zeros(0), A[:, 2:4]])); return kij, len(graph), len(A), sum(len(w[2]) // 2 for o in [*graph, *walks] for w in o.get("wk", ())) * 3 / 1000
def lanes(g):
    """the middle of every lane of a piece of street in the graph, as lines"""
    L = shapely.linestrings(g["p"]); w, k, m = g["w"], g["k"], max(1, g["l"]); use = w - k * 2.05; lo = -w / 2 + (2.05 if k == 2 or k and g["d"] else 0); n = max(2, int(L.length / 3)); s = np.linspace(0, L.length, n + 1); q = shapely.get_coordinates(shapely.line_interpolate_point(L, s)); d = np.gradient(q, axis=0); d /= np.hypot(*d.T)[:, None] + 1e-9; v = np.column_stack([-d[:, 1], d[:, 0]])
    return [shapely.linestrings(q + v * o) for o in offs(use, lo + use / 2, m, g["d"])]
def offs(use, mid, m, one):
    """as in seg() of src/traffic.js: metres to the left of the line"""
    if one: return [mid - use / 2 + use * (j + .5) / m for j in range(m)]
    if use < 4.3: return [mid]
    if use < 5.2: v = max(use / 2 - 1.15, .2); return [mid - v, mid + v]
    n = max(1, m >> 1); return [mid + s * use / 2 * (j + .5) / n for s in (1, -1) for j in range(n)]
def box_of(P): sz = np.array(SIZE)[P[:, 4].astype(int)] / 2; x, y = np.cos(P[:, 3]), np.sin(P[:, 3]); return shapely.polygons(np.stack([np.column_stack([P[:, 0] + x * sz * e - y * .92 * f, P[:, 1] + y * sz * e + x * .92 * f]) for e, f in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1))
def in_lane(P, half=1.2):
    """parked cars in the way of a car in the middle of its lane"""
    from kerbs import bends
    G = [g for f in (WORK / "traffic").glob("*.json") for g in json.loads(f.read_text(encoding="utf8"))["graph"] if not g["z"] or g.get("u")]; import turns; Q = [l for g in G for l in lanes(g)]; B = box_of(P); hit = [STRtree([*Q, *turns.graph(G)]).query(B, predicate="dwithin", distance=half)[0], STRtree([b for l in Q for b in bends(l, lead=8)]).query(B, predicate="dwithin", distance=half + .3)[0]]; return np.unique(np.concatenate(hit))
def rough(P):
    """heights along a street on the ground, for the places where the page's own 8 m grid of heights is off by more than 8 cm; else 0"""
    l = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; s = np.linspace(0, l[-1], max(2, int(l[-1] / 2.5))); x, y = (np.interp(s, l, P[:, k]) for k in (0, 1)); z = Z(x, y); u, v = np.floor(x / 8) * 8, np.floor(y / 8) * 8; a, b = (x - u) / 8, (y - v) / 8
    if np.abs((Z(u, v) * (1 - a) + Z(u + 8, v) * a) * (1 - b) + (Z(u, v + 8) * (1 - a) + Z(u + 8, v + 8) * a) * b - z).max() < .08: return 0
    h = np.interp(l, s, z); return np.round(h, 2).tolist() if np.abs(np.interp(s, l, h) - z).max() < .15 else 0
def init(p): tiles.init(WORK / "tiles_state.pkl"); prepare(p)
def prepare(p):
    T.update(pickle.load(open(p, "rb"))); T["posts"] = cKDTree(T["posts"]); T["stopt"] = cKDTree(T["stops"][:, :2]); T["shops"] = cKDTree(T["shops"]); T["zebra"] = cKDTree(T["zebra"]) if len(T["zebra"]) else None; T["lots"] = (STRtree(T["lots"]), T["lots"]); T["aisle"] = (STRtree(T["aisle"]), T["aisle"]); O = shapely.from_wkb(np.load(WORK / "outlines.npy", allow_pickle=True)); T["solid"] = (STRtree(O), O); D = T["zone"]; shapely.prepare(D); T["detail"] = lambda q: shapely.contains_xy(D, q[0], q[1]); T["core"] = lambda q: -4500 < q[1] < 4500 and q[0] < 3200
if __name__ == "__main__":
    t0 = time.time(); (WORK / "traffic").mkdir(exist_ok=True); [f.unlink() for f in (WORK / "traffic").glob("*.*")]; tiles.init(WORK / "tiles_state.pkl"); S = tiles.S; A, L, P = layer("area"), layer("line"), layer("point")
    sig = np.concatenate(list(S["sig"].values())) if S["sig"] else np.zeros((0, 4)); cross = np.array([c for v in S["cross"].values() for c in v]).reshape(-1, 5); R = cut([r for r in S["R"] if r["k"] >= 1], sig); network(R, cross, sig); sig = poles(R); BS = json.loads((WORK / "stops.json").read_text(encoding="utf8")); buses(R, BS); BS = np.array([s[:4] for s in BS]); own = collections.defaultdict(list)
    for k, r in enumerate(R): m = shapely.linestrings(r["xyz"][:, :2]).interpolate(.5, normalized=True); own[int(m.x // TS), int(m.y // TS)].append(k)
    beach = shapely.union_all(S["beach"][1]).buffer(45); shapely.prepare(beach); foot, fown = [], collections.defaultdict(list); raised = shapely.union_all([shapely.buffer(shapely.linestrings(r["xyz"][:, :2]), r["w"] / 2 + .3) for r in S["R"] if r.get("ext")]); shapely.prepare(raised); wide = {"pedestrian": 2.4, "footway": 1.0, "path": .6}
    for k in L.sel(lambda t: t.get("highway") in wide and t.get("bridge", "no") == "no" and t.get("tunnel", "no") == "no" and t.get("footway") not in ("sidewalk", "crossing") and t.get("indoor") != "yes" and t.get("access") not in ("private", "no")):
        t, g = L.t[k], L.g[k]
        if shapely.intersects(raised, g):   # stairs and ramps of a footbridge hang over it there
            g = max(getattr(shapely.difference(g, raised), "geoms", [shapely.difference(g, raised)]), key=lambda x: x.length, default=None)
            if g is None or g.is_empty or g.length < 6: continue
        m = g.interpolate(.5, normalized=True); q = 3. if t["highway"] == "pedestrian" else 2.5 if shapely.intersects(beach, g) else .3; fown[int(m.x // TS), int(m.y // TS)].append(len(foot)); foot.append((g, wide[t["highway"]], q))
    sh = layer("point"); sh = sh.g[sh.sel(lambda t: t.get("shop") not in (None, "vacant") or t.get("amenity") in ("cafe", "restaurant", "bar", "fast_food", "pub", "ice_cream", "marketplace"))]; C = cities(); zone = shapely.union_all([shapely.make_valid(C[k]).buffer(200) for k in CITY.values()]); print("detailed area km2", round(zone.area / 1e6, 1), "footpaths", len(foot), "places to go", len(sh))
    ga = L.sel(lambda t: t.get("highway") == "service" and t.get("service") == "parking_aisle"); posts = np.concatenate([S["trees"][:, :2], S["lamps"][:, :2], sig[:, :2], *(BS[:, :2] + BS[:, 2:] * a + BS[:, [3, 2]] * (b, -b) for a in (-1.8, -.9, 0, .9, 1.8) for b in (-.5, .3)), tayelet.wall(), __import__("fuel").posts(), __import__("squares").posts()]); p = WORK / "traffic_state.pkl"
    import jerusalem; c = jerusalem.cuts() if JLM else None; walls = shapely.union_all([c["pw"].difference(shapely.union_all([a for _, a, _ in c["st"]])), c["m"].boundary, *[shapely.difference(a.boundary, shapely.union_all([c["p"].buffer(.5), shapely.Point(l.coords[0]).buffer(w), shapely.Point(l.coords[-1]).buffer(w)])) for (l, a, _), (_, w) in zip(c["st"], jerusalem.STAIRS)]]) if JLM else None
    pickle.dump(dict(walls=walls, R=R, own=dict(own), foot=foot, fown=dict(fown), zone=zone, posts=posts, shops=shapely.get_coordinates(sh), stops=BS, zebra=cross[:, :2], aisle=np.array([L.g[k] for k in ga], object), lots=np.array([p for g in layer("area").geo(lambda t: t.get("amenity") == "parking" and t.get("parking") not in ("underground", "multi-storey", "rooftop", "street_side")) for p in shapely.get_parts(g) if p.geom_type == "Polygon"], object)), open(p, "wb"), 5); np.save(WORK / "poles.npy", np.column_stack([sig[:, :2], Z(sig[:, 0], sig[:, 1]) + .13, sig[:, 2:]])); print("network", round(time.time() - t0, 1), "s", flush=True)
    ids = {L.id[k]: L.t[k] for k in L.sel(lambda t: t.get("railway") in ("rail", "light_rail"))}; way = []   # what trains and trams run on: through tracks only
    for tram in (0, 1):
        Q = [r for r in S["R"] if r["rail"] and r["tram"] == bool(tram) and not ids.get(r["id"], {}).get("service") and ids.get(r["id"], {}).get("usage") not in ("branch", "industrial")]; zz = {key(q): float(q[2]) for r in Q for q in r["xyz"]}; zz.update({key(q): float(q[2]) for r in Q if r["br"] for q in r["xyz"]}); up = {key(q): bool(r["br"]) for r in Q for q in r["xyz"]}
        for g in lines(shapely.line_merge(shapely.multilinestrings([shapely.linestrings(r["xyz"][:, :2]) for r in Q]))):   # joined at their ends only: a union would also cut them where one crosses over another
            if g.length < (900 if tram else 1500): continue
            c = shapely.get_coordinates(g); z = np.array([zz.get(key(q), np.nan) for q in c]); z = np.where(np.isfinite(z), z, Z(c[:, 0], c[:, 1])); way.append(dict(t=tram, p=[[round(float(x), 1), round(-float(y), 1), round(float(h) + (.2 if up.get(key((x, y))) else .3), 2)] for (x, y), h in zip(c, z)]))
    (OUT / "rails.json").write_text(json.dumps(way, separators=(",", ":"))); print("tracks for trains", sum(not w["t"] for w in way), "trams", sum(w["t"] for w in way))
    if sys.argv[1:2] == ["only"]: prepare(p); [print(tile(tuple(map(int, a.split(","))))) for a in sys.argv[2:]]; sys.exit()
    K = sorted({*own, *fown}); n, bad = [], []
    with cf.ProcessPoolExecutor(8, initializer=init, initargs=(p,)) as ex:
        fs = {ex.submit(tile, k): k for k in K}
        for f in cf.as_completed(fs):
            if f.exception(): bad.append((fs[f], repr(f.exception())))
            elif f.result(): n.append(f.result()[1:])
    print("failed", len(bad), bad[:3]); a = np.array(n); print("tiles", len(n), "streets, parked cars, km of walks", a.sum(0).round(), round(time.time() - t0, 1), "s")
    if bad: sys.exit("streets are missing: stopping")
    # the whole city at once: tiles do not know what their neighbours parked, and streets run close to walls
    FS = sorted((WORK / "traffic").glob("*.npz")); CA = [np.load(f)["cars"] for f in FS]; at = np.repeat(np.arange(len(FS)), [len(c) for c in CA]); P = np.concatenate(CA); O = shapely.from_wkb(np.load(WORK / "outlines.npy", allow_pickle=True)); keep = np.ones(len(P), bool); import fuel; O = np.delete(O, sorted(fuel.own(O)))   # one may park under the canopy of a filling station
    for q in fuel.outlines(): keep &= ~shapely.contains_xy(q.buffer(4.5), P[:, 0], P[:, 1])   # but not in the way of the pumps
    fc = fuel.cars(shapely.from_wkb(np.load(WORK / "outlines.npy", allow_pickle=True))); ft = np.array([next((k for k, f in enumerate(FS) if f.stem == f"{math.floor(x / TS)}_{math.floor(y / TS)}"), -1) for x, y in fc[:, :2]]); fc, ft = fc[ft >= 0], ft[ft >= 0]; P = np.concatenate([P, np.column_stack([fc[:, :2], Z(fc[:, 0], fc[:, 1]) + .02, fc[:, 2:]])]); at = np.concatenate([at, ft]); keep = np.concatenate([keep, np.ones(len(fc), bool)]); print("cars at pumps", len(fc))
    gone = in_lane(P); keep[gone] = False; print("cars parked in a lane taken out", len(gone))
    keep[np.unique(STRtree(O).query(shapely.points(P[:, :2]), predicate="dwithin", distance=.8)[0])] = False; inwall = int((~keep).sum())
    sp = np.array(SIZE)[P[:, 4].astype(int)] / 2; D = np.column_stack([np.cos(P[:, 3]), np.sin(P[:, 3])]); pr = cKDTree(P[:, :2]).query_pairs(2 * float(sp.max()) + .2, output_type="ndarray"); pr = pr[at[pr[:, 0]] != at[pr[:, 1]]]; cut = 0
    for m, n in pr:
        if not (keep[m] and keep[n]): continue
        v = P[n, :2] - P[m, :2]
        if all(abs(v @ u) < sum(sp[z] * abs(D[z] @ u) + .92 * abs(D[z, 0] * u[1] - D[z, 1] * u[0]) for z in (m, n)) for w in (m, n) for u in (D[w], np.array([-D[w, 1], D[w, 0]]))): keep[n] = False; cut += 1
    for t in np.unique(np.concatenate([at[~keep], ft])).astype(int): np.savez(FS[t], cars=P[(at == t) & keep])
    print("parked cars taken out: at walls", inwall, "in each other over tile borders", cut)

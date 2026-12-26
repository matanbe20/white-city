"""The overhead line of the railway and the tram -> site/tiles/wires.json
Which tracks have one is mapped (electrified=contact_line). The masts are not: they are set the way they stand along the Ayalon and on Jabotinsky, read from
street and aerial photographs: a portal across three tracks or more, a mast on either side of two, a round pole between the two tracks of the tram; every 48 m, closer in bends."""
import json, math, pickle, traffic, turns, numpy as np, shapely
from shapely import STRtree
import tiles; from tiles import Z; from osm import *; from config import WORK, OUT
SPAN, WIRE, OVER = 48, (5.3, 5.5), (1.35, .9)   # metres between supports; the wire above the rail and the carrying rope above the wire: railway, tram
def key(q): return round(float(q[0]), 1), round(float(q[1]), 1)
def tracks():
    """the wired tracks as long lines: [tram, line, height of the rail along it]"""
    S = tiles.S; L = layer("line"); on = {L.id[k] for k in L.sel(lambda t: t.get("railway") in ("rail", "light_rail") and t.get("electrified") == "contact_line")}; out = []
    for tram in (0, 1):
        Q = [r for r in S["R"] if r["rail"] and r["tram"] == bool(tram) and r["id"] in on and len(r["xyz"]) > 1]; zz = {}
        for r in sorted(Q, key=lambda r: bool(r["br"])):
            for q in r["xyz"]: zz[key(q)] = float(q[2]) + (.2 if r["br"] else .13)
        for g in lines(shapely.line_merge(shapely.multilinestrings([shapely.linestrings(r["xyz"][:, :2]) for r in Q]))):   # joined at their ends only: a union would also cut them where one crosses over another
            if g.length < 30: continue
            c = shapely.get_coordinates(g); z = np.array([zz.get(key(q)) or np.nan for q in c]); z = np.where(np.isfinite(z), z, Z(c[:, 0], c[:, 1]) + .13); out.append((tram, shapely.LineString(c), np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))], z))
    return sorted(out, key=lambda t: -t[1].length)
def build():
    S = tiles.S; T = tracks(); G = np.array([t[1] for t in T], object); tree = STRtree(G); R = S["R"]; street, deck = S["street"], S["deck"]; O = shapely.from_wkb(np.load(WORK / "outlines.npy", allow_pickle=True)); solid = STRtree(O)
    W = [g for f in sorted((WORK / "traffic").glob("*.json")) for g in json.loads(f.read_text(encoding="utf8"))["graph"]]; lane = STRtree([l for g in W if not g["z"] or g.get("u") for l in traffic.lanes(g)] + list(turns.graph(W)))   # where cars drive, turns at junctions included
    rails = np.array([shapely.linestrings(r["xyz"][:, :2]) for r in R if r["rail"] and len(r["xyz"]) > 1], object); every = STRtree(rails); over = [k for k, r in enumerate(R) if r["br"] and not r["rail"] and len(r["xyz"]) > 1]; oz = STRtree([street[1][k] for k in over])
    at = lambda k, s: (G[k].interpolate(s), float(np.interp(s, T[k][2], T[k][3])))
    def way(k, s): a, b = (shapely.get_coordinates(G[k].interpolate(min(max(s + o, 0), G[k].length)))[0] for o in (-3, 3)); d = b - a; return d / (np.hypot(*d) + 1e-9)
    def under(p, z):
        """height of the lowest bridge above the track there, else a lot"""
        h = 99
        for i in oz.query(p, predicate="dwithin", distance=14):
            r = R[over[i]]; l = street[1][over[i]]
            if l.distance(p) < r["w"] / 2 + 1.5: b = float(tiles.deckz(r)([p.x], [p.y])[0]); h = min(h, b - (.5 if r["foot"] else 1.3) - z) if b - z > 4 else h
        return h
    def free(q, z, tram):
        """may a mast stand here: beside every track, off the lanes, in no house; its foot"""
        p = shapely.Point(q)
        if len(lane.query(p, predicate="dwithin", distance=1.4)) and abs(float(Z(p.x, p.y)) - z) < 4.5: return None
        if len(every.query(p, predicate="dwithin", distance=1.5 if tram else 2.1)): return None
        if len(solid.query(p, predicate="dwithin", distance=.3)): return None
        for i in street[0].query(p, predicate="dwithin", distance=14):
            r = R[i]
            if r["rail"] or r["foot"] or r["k"] < 1: continue
            if street[1][i].distance(p) > r["w"] / 2 + .35: continue
            b = float(tiles.deckz(r)([p.x], [p.y])[0]) if r["br"] else float(Z(p.x, p.y))
            if -4.5 < b - z < 9: return None
        foot = float(Z(p.x, p.y))
        return z - .35 if any(R[i]["rail"] and street[1][i].distance(p) < 4.2 and abs(float(tiles.deckz(R[i])([p.x], [p.y])[0]) - z) < 1.5 for i in deck[0].query(p, predicate="dwithin", distance=6) if R[i]["br"]) or abs(foot - z) < .6 else foot
    A = [[] for _ in T]; pts, posts, n = [], [], [0, 0, 0, 0]   # A: per track [how far along, number of the point]; posts: kind, x, y, foot, top, angle, reach
    def hang(k, s, z, h): c = pts.__len__(); p = G[k].interpolate(s); v = WIRE[T[k][0]]; w = min(v, h - .45); pts.append([round(p.x, 2), round(-p.y, 2), round(z + w, 2), round(min(OVER[T[k][0]], max(h - w - .25, .12)), 2)]); A[k].append((s, c)); return c
    for k, (tram, g, D, _) in enumerate(T):
        for s in (0., g.length): p, z = at(k, s); hang(k, s, z, under(p, z))
    for k, (tram, g, D, _) in enumerate(T):
        s = 14.
        while s < g.length - 8:
            u = way(k, s); v = way(k, min(s + 24, g.length)); bend = math.acos(min(1, max(-1, float(u @ v)))) / 24; step = min(SPAN, max(18, math.sqrt(8 * .3 / max(bend, 1e-5))))
            if any(abs(a - s) < step * .55 and 0 < a < g.length for a, _ in A[k]): s += step * .5; continue
            p, z = at(k, s); nn = np.array([-u[1], u[0]]); row = [(0., k, s, z)]; cut = shapely.LineString([(p.x + nn[0] * o, p.y + nn[1] * o) for o in (-16, 16)])
            for j in tree.query(cut, predicate="intersects"):
                if j == k or T[j][0] != tram: continue
                for q in shapely.get_coordinates(shapely.intersection(G[j], cut)): q = shapely.Point(q[:2]); t = G[j].project(q); zj = at(j, t)[1]; o = float((q.x - p.x) * nn[0] + (q.y - p.y) * nn[1]); ok = abs(way(j, t) @ u) > .96 and abs(zj - z) < 1.2 and 2.5 < t < G[j].length - 2.5; row += [(o, j, t, zj)] if ok and all(abs(a - t) > 9 for a, _ in A[j]) else []
            row.sort(); i = [a[1] for a in row].index(k); lo = hi = i   # tracks that lie side by side share a support
            while lo and row[lo][0] - row[lo - 1][0] < (13 if tram else 8.5) and hi - lo < (1 if tram else 5): lo -= 1
            while hi + 1 < len(row) and row[hi + 1][0] - row[hi][0] < (13 if tram else 8.5) and hi - lo < (1 if tram else 5): hi += 1
            row = row[lo:hi + 1]; h = [under(shapely.Point(p.x + nn[0] * o, p.y + nn[1] * o), zj) for o, _, _, zj in row]; [hang(j, t, zj, m) for (o, j, t, zj), m in zip(row, h)]; top = max(a[3] for a in row); X = lambda o: (p.x + nn[0] * o, p.y + nn[1] * o); ang = math.atan2(u[1], u[0]); s += step
            if min(h) < 9 or len(solid.query(cut, predicate="dwithin", distance=0)) and len(solid.query(shapely.LineString([X(row[0][0]), X(row[-1][0])] if len(row) > 1 else [X(-1), X(1)]), predicate="intersects")): n[3] += 1; continue   # it hangs from the bridge or the roof
            rnd = lambda *a: posts.append([a[0], *(round(float(x), 2) for x in a[1:])])
            if tram and len(row) == 2 and 3.2 < row[1][0] - row[0][0] < 6.6 and (f := free(X(m := (row[0][0] + row[1][0]) / 2), top, tram)) is not None:
                q = X(m); rnd(0, q[0], -q[1], f, top + WIRE[1] + OVER[1] + .35, ang, row[1][0] - m); n[0] += 1; continue
            def side(o, d, far=5.5):
                for e in np.arange(2.0 if tram else 3.1, far, .3):
                    q = X(o + d * e); f = free(q, top, tram)
                    if f is not None: return q, f, e
                return None
            a, b = side(row[0][0], -1), side(row[-1][0], 1)
            if tram and len(row) == 2 and row[1][0] - row[0][0] > 4.4:   # where they lie further apart, each has its own on the inner side
                for (o, *_), d in ((row[0], 1), (row[1], -1)):
                    if w := side(o, d, 3.3) or side(o, -d): e = d if abs((w[0][0] - p.x) * nn[0] + (w[0][1] - p.y) * nn[1] - o - d * w[2]) < .01 else -d; rnd(1, w[0][0], -w[0][1], w[1], top + WIRE[1] + OVER[1] + .35, ang, -e * w[2]); n[1] += 1
                continue
            if tram or len(row) < 3:
                for (o, *_), w, d in ([(row[0], a, -1), (row[-1], b, 1)] if len(row) > 1 else [(row[0], a, -1) if a and (not b or a[2] <= b[2]) else (row[0], b, 1)]):
                    if w: rnd(1 if tram else 2, *(w[0][0], -w[0][1]), w[1], top + WIRE[tram] + OVER[tram] + (.35 if tram else 1.0), ang, -d * w[2]); n[1] += 1
            elif a and b: rnd(3, a[0][0], -a[0][1], a[1], top + 7.9, ang, math.hypot(b[0][0] - a[0][0], b[0][1] - a[0][1]), b[1]); n[2] += 1
            else: n[3] += 1
    spans = []
    for k, a in enumerate(A):
        a.sort()
        for (s0, i), (s1, j) in zip(a, a[1:]):
            if s1 - s0 > 1: spans += [i, j]
    out = dict(pts=pts, spans=spans, posts=posts); (OUT / "wires.json").write_text(json.dumps(out, separators=(",", ":"))); km = [sum(t[1].length for t in T if t[0] == b) / 1000 for b in (0, 1)]
    print("wires over", round(km[0], 1), "km of railway and", round(km[1], 1), "km of tram track; poles between tracks", n[0], "masts", n[1], "portals", n[2], "hung without one", n[3], "spans", len(spans) // 2, "longest", max(shapely.LineString([pts[a][:2], pts[b][:2]]).length for a, b in zip(spans[::2], spans[1::2])).__round__(1))
if __name__ == "__main__": tiles.init(WORK / "tiles_state.pkl"); build()

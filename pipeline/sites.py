"""Building sites in Herzliya Pituach (src/herzliya.js): level ground, forecourts and garden trees. The free height data there is a 30 m grid with the old buildings half left in it.
Each site has its own axes: u along the building, w to its right (roughly south)."""
import math, numpy as np, shapely
MS, FEDCO, O2 = (2964.1, 8714.2, -.3683), (3490.0, 9595.0, -.4517), (3490.0, 9680.0, -.2566)
def world(s, u, w): c, n = math.cos(s[2]), math.sin(s[2]); return s[0] + u * c + w * n, s[1] + u * n - w * c
def local(s, x, y): c, n = math.cos(s[2]), math.sin(s[2]); return (x - s[0]) * c + (y - s[1]) * n, (x - s[0]) * n - (y - s[1]) * c
def area(s, *p): return shapely.Polygon([world(s, *q) for q in p])
def rect(s, u0, u1, w0, w1): return area(s, (u0, w0), (u1, w0), (u1, w1), (u0, w1))
def paved(): return [rect(MS, -87, 87, -36, 26), rect(FEDCO, -28, 31, -39, 40.5), rect(O2, -56, 56, -33, 20)]
def solid(): return [area(FEDCO, (15.3, -7.2), (16.8, 7.2), (23.9, 9.9), (24.4, -9)), rect(FEDCO, 11.6, 14.2, -6.4, 5.6), rect(FEDCO, 6.2, 10, -5.4, 3.4), rect(FEDCO, 2.5, 4.9, -4.6, 2)]
PLANT = [(*world(FEDCO, u, w), 0, 5.5 + (u * 7 + w * 3) % 1.3) for w in (-15, -11.3, 12, 16) for u in (3.5, 8.5, 13.5, 18.5, 23.5)] + [(*world(MS, u, -31.5), 0, 5.2 + (u * 3.7) % 1.6) for u in (-80, -70, -60, -50, -40, -29, 28, 38, 48, 58, 68, 78)]
def level(a, x0, y1, r=2):
    """sites: rectangle (u0, u1, w0, w1), (place, height) along the axis that slopes"""
    for s, (u0, u1, w0, w1), axis, H in ((MS, (-88, 88, -34, 30), 0, ((-88, 12.4), (-20, 11.1))), (FEDCO, (-29, 29, -45, 42), 1, ((-45, 14.6), (-10, 14.2), (24, 13.3), (42, 12.8))), (O2, (-57, 55, -34, 22), 0, ((-57, 11.8), (55, 14.2)))):
        C = np.array([world(s, u, w) for u in (u0, u1) for w in (w0, w1)]); i0, i1 = int((C[:, 0].min() - x0) / r) - 8, int((C[:, 0].max() - x0) / r) + 9; j0, j1 = int((y1 - C[:, 1].max()) / r) - 8, int((y1 - C[:, 1].min()) / r) + 9
        X, Y = np.meshgrid(x0 + np.arange(i0, i1) * r, y1 - np.arange(j0, j1) * r); U, W = local(s, X, Y); d = np.hypot(np.maximum(np.maximum(u0 - U, U - u1), 0), np.maximum(np.maximum(w0 - W, W - w1), 0)); k = np.clip(1 - d / 7, 0, 1); k = k * k * (3 - 2 * k); t = np.interp((U, W)[axis], *zip(*H)); a[j0:j1, i0:i1] = a[j0:j1, i0:i1] * (1 - k) + t * k
    return a
MALL, QUAY = (12529439, 476062100, 976438367), 1.9   # Herzliya marina (src/marina.js)
def quay():
    """the paved quay between the marina's mall and its basin, clear of the streets"""
    from osm import layer
    A, W = layer("area"), layer("line"); at = {int(k): i for i, k in enumerate(A.id)}; mall = shapely.union_all([A.g[at[k]] for k in MALL]); street = shapely.union_all([g.buffer(5.5) for g, t in zip(W.g, W.t) if t.get("highway") in ("residential", "tertiary", "service") and g.distance(mall) < 60])
    q = A.g[at[100023218]].buffer(7).intersection(mall.buffer(48)).intersection(shapely.box(1950, 9290, 2160, 9600)).difference(shapely.union_all([A.g[at[277505336]], mall, street])).buffer(-1.2).buffer(1.2)
    return max(getattr(q, "geoms", [q]), key=lambda p: p.area)
HOUSES = (98045877, 98045874, 98045876, 437567036, 98045878, 98045879, 437567037)
def edges():
    """the rest of the marina's quays, round the houses south of the mall: strips of 4.5 m, and the lines of their railings, open where a pier begins"""
    from osm import layer
    A, W = layer("area"), layer("line"); at = {int(k): i for i, k in enumerate(A.id)}; w = A.g[at[277505336]]; near = shapely.union_all([A.g[at[k]] for k in HOUSES]).buffer(42); q = w.buffer(4.5).difference(w).intersection(near).difference(quay().buffer(.1)); q = [p for p in getattr(q, "geoms", [q]) if p.area > 100]
    gate = shapely.union_all([g.buffer(2.2) for g, t in zip(W.g, W.t) if t.get("man_made") == "pier" and g.distance(w) < 5]); l = shapely.line_merge(w.boundary.intersection(shapely.union_all(q).buffer(.3)).difference(gate)); return q, [g for g in getattr(l, "geoms", [l]) if g.length > 3]
DECK = 8.9   # terrace round the pool of the Dan Accadia (src/accadia.js)
def deck():
    """pool and terrace of the hotel"""
    from osm import layer
    A = layer("area"); p = max(getattr(A.g[list(A.id).index(120211786)], "geoms", [A.g[list(A.id).index(120211786)]]), key=lambda q: q.area); return p, p.buffer(8, join_style="mitre")
CLIFF = 19.1   # level ground of the Daniel, the tower over the shops and the Oceanos, at the top of the cliff (src/shorehotels.js)
def cliff():
    """what those hotels stand on, as far as the edge of the cliff"""
    return shapely.Polygon([(2491, 10351), (2531, 10326), (2552, 10320), (2572, 10407), (2520, 10424), (2508, 10384), (2496, 10372)]), shapely.Polygon([(2543, 10479), (2606, 10490), (2612, 10524), (2562, 10535), (2549, 10531)])
def flatten(a, x0, y1, r=2):
    """level ground under the hotel's pool terrace and the quay; lower toward the water, where the quay's wall stands"""
    from osm import layer
    A = layer("area"); w = A.g[list(A.id).index(277505336)]
    for q, h in ((quay(), QUAY), *((p, QUAY) for p in edges()[0]), (deck()[1], DECK)): a = plane(a, x0, y1, r, q, h, w)
    for q, more, fall in zip(cliff(), (0, 1.5), (9, 2)): a = plane(a, x0, y1, r, q.buffer(more), CLIFF, w, fall)   # the second one ends at a wall
    return a
def plane(a, x0, y1, r, q, h, w, fall=5):
    b = q.bounds; i0, i1, j0, j1 = int((b[0] - x0) / r) - 6, int((b[2] - x0) / r) + 7, int((y1 - b[3]) / r) - 6, int((y1 - b[1]) / r) + 7
    X, Y = np.meshgrid(x0 + np.arange(i0, i1) * r, y1 - np.arange(j0, j1) * r); P = shapely.points(X, Y); k = np.clip(1 - shapely.distance(P, q) / fall, 0, 1) * (shapely.distance(P, w) > 2.2); a[j0:j1, i0:i1] = a[j0:j1, i0:i1] * (1 - k) + h * k
    return a

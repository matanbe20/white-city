"""The promenade of Tel Aviv (Shlomo Lahat): its edge above the beaches, stretches with stepped seating, pergolas.
The edge is the mapped border of the beaches. Its height is the ground level surveyed at the hotels behind it (the global height model is flat there, as low as the sand)."""
import functools; from osm import *
LEVEL = ([-1090, -600, -250, -100, 150, 400, 520, 650, 760], [3.3, 3.4, 3.6, 3.9, 4.4, 4.6, 3.8, 3.3, 3.2])   # north, metres above the sea
SEATS = [(-245, -125), (15, 205), (318, 440)]   # stepped seating and pergolas: read from the aerial photo of 2023
PERGOLA = [(-784, -156), (-791, -198), (-792, -215), (-833, -337), (-839, -349), (-848, -380), (-686.4, 158.8), (-692, 135), (-702.6, 68), (-702, 52), (-637, 357)]
STEP = 3
@functools.lru_cache(None)
def edge():
    """north, x of the edge, height of the promenade, width of what leads down to the sand (seats 5.4 m, wall 1 m), x of the street"""
    A, L = layer("area"), layer("line"); B = shapely.union_all(A.geo(lambda t: t.get("natural") in ("beach", "sand"))); H = shapely.union_all([L.g[i] for i in L.sel(lambda t: t.get("name") == "הרברט סמואל" and t.get("highway") in ("secondary", "primary"))]); n = np.arange(-1075, 760, STEP, float); x = np.full(len(n), np.nan); r = np.full(len(n), np.nan)
    for i, v in enumerate(n):
        q = shapely.intersection(B, shapely.LineString([(-1250, v), (-420, v)])); q = [p for p in shapely.get_parts(q) if p.length > 12]
        if q: x[i] = max(p.bounds[2] for p in q)
        q = shapely.intersection(H, shapely.LineString([(-1250, v), (-420, v)]))
        if not q.is_empty: r[i] = q.bounds[0]
    ok = np.isfinite(x); x = np.interp(n, n[ok], x[ok]); x = np.array([np.median(x[max(0, i - 2):i + 3]) for i in range(len(x))]); x = np.convolve(np.pad(x, 1, "edge"), [.25, .5, .25], "valid"); x += np.interp(n, [95, 120, 205, 228], [0, 8, 9, 0]); seat = np.zeros(len(n), bool)   # there the map's beach takes in the path below the seats
    for a, b in SEATS: seat |= (n >= a) & (n <= b)
    return n, x, np.interp(n, *LEVEL), np.where(seat, 5.4, 1.0), r
def lift(a, x0, y1):
    """raise the promenade and its street to their real level, with a straight drop to the sand"""
    n, x, h, w, _ = edge(); r0, r1 = int((y1 - n[-1]) / 2), int((y1 - n[0]) / 2); c0, c1 = int((-1250 - x0) / 2), int((-420 - x0) / 2); N = y1 - 2 * np.arange(r0, r1)[:, None]; X = x0 + 2 * np.arange(c0, c1)[None]; f = lambda v: np.interp(N[:, 0], n, v)[:, None]
    z = a[r0:r1, c0:c1]; t = X - f(x); T = f(h); out = np.where(t < 25, T, np.maximum(z, T)); fade = np.clip((75 - t) / 30, 0, 1); out = z + (out - z) * fade; ramp = np.clip((t + 1) / 1, 0, 1);   # the seats and the wall stand in front of the drop
    out = np.where(t < 0, z + (np.maximum(T, z) - z) * ramp, out); ends = np.clip(np.minimum(N - n[0], n[-1] - N) / 30, 0, 1); a[r0:r1, c0:c1] = z + (out - z) * ends; return a
def areas():
    """paving of the promenade; path on the sand along the foot"""
    n, x, _, w, r = edge(); e = np.where(np.isfinite(r), np.minimum(r, x + 55), x + 32); P = lambda a, b: shapely.make_valid(shapely.Polygon([*zip(a, n), *zip(b[::-1], n[::-1])])); return P(x - w, e), P(x - w - 5, x - w)
def model(Z):
    n, x, h, w, _ = edge(); p = [[round(float(x[i]), 2), round(float(-n[i]), 2), round(float(Z([x[i] + 2.5], [n[i]])[0]), 2), round(float(Z([x[i] - w[i] - 1.5], [n[i]])[0]), 2), 1 if w[i] > 2 else 0] for i in range(len(n))]
    return dict(p=p, pergola=[[a, -b, round(float(Z([a + 6], [b])[0]), 2), round(float(np.interp(b + 6, n, x) - np.interp(b - 6, n, x)) / 12, 3)] for a, b in PERGOLA])

"""The promenade of Tel Aviv (Shlomo Lahat): its edge above the beaches, stretches with stepped seating, pergolas.
The edge is the mapped border of the beaches. Its height is the ground level surveyed at the hotels behind it (the global height model is flat there, as low as the sand)."""
import functools; from osm import *
LEVEL = ([-1090, -600, -250, -100, 150, 400, 520, 650, 760], [3.3, 3.4, 3.6, 3.9, 4.4, 4.6, 3.8, 3.3, 3.2])   # north, metres above the sea
SEATS = [(-245, -125), (-66, -39), (15, 205), (318, 440)]   # stepped seating and pergolas: read from the aerial photo of 2023
PERGOLA = [(-784, -156), (-791, -198), (-792, -215), (-833, -337), (-839, -349), (-848, -380), (-686.4, 158.8), (-692, 135), (-702.6, 68), (-702, 52), (-637, 357)]
# oval timber decks with parasols, and the cream shade sails of the beach cafes below them (corners of rows: x, north, along, across): measured on the same photo
DECKS = [[(-741, -31), (-748, -33), (-755, -38), (-760, -45), (-761, -52), (-760, -59), (-757, -63), (-752, -63), (-745, -59), (-738, -52), (-735, -44), (-735, -36), (-738, -31.5)],
         [(-659, 294.5), (-652, 294), (-648, 288), (-646.5, 280), (-648, 270), (-651, 261), (-656, 255), (-662, 253.7), (-667, 255), (-670, 259), (-669, 265), (-666.5, 272), (-666, 279), (-668, 286), (-667.5, 290), (-664, 293.5)],
         [(-595, 519), (-601, 518), (-606, 514), (-609, 507), (-608.5, 501), (-605, 496), (-600, 492), (-594, 491.5), (-588, 493.5), (-584, 499), (-582.5, 506), (-583, 512), (-586, 517), (-590, 518.5)]]
SUN = [(-743, -38.5), (-742.5, -41), (-745, -42.5), (-756.5, -52.5), (-753, -52), (-753.5, -54.5), (-756, -56.5), (-758.5, -54.5), (-661, 289.5), (-658.8, 288), (-660.8, 285.5), (-660, 283.3), (-662.5, 282), (-658, 265.5), (-659.5, 262.5), (-663, 263.5), (-666, 262.5), (-664, 260.5), (-603, 506), (-601.5, 502.5), (-599.7, 504.7), (-602, 499), (-594.5, 507.5), (-593.5, 504.5), (-591.5, 506.5)]
# the wooden deck of Tel Aviv port: clusters of parasols (centre, how many) and the sails of the cafes on the quay
PORT = [(-171, 1975, 3), (-173, 1963, 5), (-180.5, 1932, 5), (-184, 1917, 3), (68, 2546, 4), (75, 2543, 2), (43.5, 2505, 1), (28, 2482, 4), (-3.4, 2439, 4), (-13, 2422, 5), (-26, 2414, 1), (-23, 2370, 5)]
SUN += [(x + (1.9 + .5 * (k % 2)) * np.cos(k * 6.28318 / max(m - 1, 1) + x) * (k > 0), y + (1.9 + .5 * (k % 2)) * np.sin(k * 6.28318 / max(m - 1, 1) + x) * (k > 0)) for x, y, m in PORT for k in range(m)]
SAILS = [((-131, 2077), (.97, -.24), (-.24, -.97), 8, 2), ((-61, 2125), (-.17, -.985), (-.985, .17), 7, 1), ((-171, 1953), (.97, -.24), (-.24, -.97), 4, 3), ((-785, -34), (0, -1), (1, 0), 7, 4), ((-687, 300), (0, -1), (1, 0), 8, 2), ((-628, 508), (0, -1), (1, 0), 3, 3), ((-621, 526), (.62, -.78), (-.78, -.62), 3, 3), ((-608, 536), (.80, -.60), (-.60, -.80), 3, 3)]   # first corner, direction of the rows, direction across, how many (5 m each)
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
    m = (n > -92) & (n < -22); x[m] = np.interp(n[m], [-92, -84, -77, -71, -66, -61, -55, -49, -43, -37, -32, -28, -22], [-766, -759.5, -757, -757, -759, -762, -763.3, -763, -761, -755.5, -747.5, -738, -731.5])   # and here the southern deck, which stands out over the sand
    for a, b in SEATS: seat |= (n >= a) & (n <= b)
    return n, x, np.interp(n, *LEVEL), np.where(seat, 5.4, 1.0), r
def lift(a, x0, y1):
    """raise the promenade and its street to their real level, with a straight drop to the sand"""
    n, x, h, w, _ = edge(); r0, r1 = int((y1 - n[-1]) / 2), int((y1 - n[0]) / 2); c0, c1 = int((-1250 - x0) / 2), int((-420 - x0) / 2); N = y1 - 2 * np.arange(r0, r1)[:, None]; X = x0 + 2 * np.arange(c0, c1)[None]; f = lambda v: np.interp(N[:, 0], n, v)[:, None]
    z = a[r0:r1, c0:c1]; t = X - f(x); T = f(h); out = np.where(t < 25, T, np.maximum(z, T)); fade = np.clip((75 - t) / 30, 0, 1); out = z + (out - z) * fade; ramp = np.clip((t + 1) / 1, 0, 1);   # the seats and the wall stand in front of the drop
    out = np.where(t < 0, z + (np.maximum(T, z) - z) * ramp, out); ends = np.clip(np.minimum(N - n[0], n[-1] - N) / 30, 0, 1); a[r0:r1, c0:c1] = z + (out - z) * ends; return a
def foot(z, x, y):
    """ground height, with the path below the promenade's wall level: the 2 m grid smears the drop over it"""
    x, y = np.asarray(x, float), np.asarray(y, float); v = np.array(z(x, y), float); n, e, _, w, _ = edge(); m = (y > n[0] + 32) & (y < n[-1] - 32) & (x > -1250) & (x < -420)
    if m.any():
        t = x - np.interp(y, n, e) + np.interp(y, n, w); m &= (t > -7) & (t < .05)
        if m.any(): k = np.clip((t[m] + 7) / 2, 0, 1); v[m] += (np.asarray(z(x[m] - t[m] - 7, y[m]), float) - v[m]) * k
    return v
def wall():
    """points on the wall and the stepped seats: nobody walks through them"""
    n, x, _, w, _ = edge(); q = np.arange(n[0], n[-1], .5); e, v = np.interp(q, n, x), np.interp(q, n, w); return np.concatenate([np.column_stack([e - o, q])[o <= v] for o in np.arange(0, 5.5, .5)])
def areas():
    """paving of the promenade; path on the sand along the foot"""
    n, x, _, w, r = edge(); e = np.where(np.isfinite(r), np.minimum(r, x + 55), x + 32); P = lambda a, b: shapely.make_valid(shapely.Polygon([*zip(a, n), *zip(b[::-1], n[::-1])])); return P(x - w, e), P(x - w - 5, x - w)
def smooth(p, k=5):
    """a closed curve through the points (Catmull-Rom)"""
    p = np.array(p, float); n = len(p); t = np.arange(k)[:, None] / k; out = []
    for i in range(n): a, b, c, d = p[i - 1], p[i], p[(i + 1) % n], p[(i + 2) % n]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return shapely.make_valid(shapely.Polygon(np.concatenate(out)))
def decks(): return [smooth(p) for p in DECKS]
def model(Z):
    n, x, h, w, _ = edge(); p = [[round(float(x[i]), 2), round(float(-n[i]), 2), round(float(Z([x[i] + 2.5], [n[i]])[0]), 2), round(float(Z([x[i] - w[i] - 1.5], [n[i]])[0]), 2), 1 if w[i] > 2 else 0] for i in range(len(n))]
    g = lambda x, y: round(float(Z([x], [y])[0]), 2); sail = []
    for (x0, y0), u, v, a, b in SAILS:
        for i in range(a):
            for j in range(b): cx, cy = x0 + u[0] * (i + .5) * 5 + v[0] * (j + .5) * 5, y0 + u[1] * (i + .5) * 5 + v[1] * (j + .5) * 5; sail.append([round(cx, 2), round(-cy, 2), g(cx, cy), round(float(np.arctan2(u[1], u[0])), 3)])
    return dict(p=p, sun=[[round(float(x), 2), round(-float(y), 2), g(x, y)] for x, y in SUN], sail=sail, pergola=[[a, -b, round(float(Z([a + 6], [b])[0]), 2), round(float(np.interp(b + 6, n, x) - np.interp(b - 6, n, x)) / 12, 3)] for a, b in PERGOLA])
if JLM: lift = lambda a, x0, y1: a; foot = lambda z, x, y: z(x, y); wall = lambda: np.zeros((0, 2)); areas = lambda: (shapely.Polygon(), shapely.Polygon()); decks = lambda: []; SEATS = PERGOLA = []

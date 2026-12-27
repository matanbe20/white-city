"""Filling stations. The map gives a point for most of them; the outlines of their canopies were read from the aerial photos of 2023 (Tel Aviv) and 2019 (Ramat Gan).
Pumps, columns, price sign and brands are laid out by rule. Stations inside car parks or under towers are left out."""
import math, pickle; from osm import *
# colours of the brand (0 yellow, 1 blue, 2 orange, 3 green), outline: x, north in metres
CANOPY = [
    (2, [(2073.1, 5951.5), (2087.9, 5948.9), (2080.9, 5909.0), (2058.7, 5912.7), (2062.8, 5936.2), (2070.7, 5935.6)]),
    (0, [(1440.9, 5700.3), (1454.6, 5692.5), (1447.8, 5680.7), (1433.9, 5687.7)]),
    (0, [(6408.0, 3966.1), (6424.7, 3953.2), (6417.3, 3942.4), (6400.3, 3956.9)]),
    (0, [(3553.5, 3013.3), (3558.7, 3006.4), (3540.2, 2993.1), (3534.6, 2999.8)]),
    (1, [(1768.3, 2992.8), (1771.6, 2979.8), (1755.7, 2975.0), (1751.6, 2988.5)]),
    (0, [(3584.3, 2972.1), (3589.8, 2965.0), (3575.6, 2954.3), (3569.1, 2960.6)]),
    (0, [(1903.9, 2068.9), (1911.7, 2069.3), (1911.7, 2061.1), (1906.1, 2060.8), (1906.1, 2050.0), (1898.0, 2049.7), (1896.9, 2064.1), (1904.3, 2064.5)]),
    (0, [(80.7, 1902.4), (101.4, 1887.6), (97.3, 1883.0), (94.9, 1884.5), (89.0, 1883.0), (74.6, 1892.8)]),
    (1, [(3542.6, 958.6), (3546.7, 946.2), (3540.4, 940.7), (3530.6, 953.2)]),
    (0, [(3576.0, 927.1), (3584.9, 931.1), (3590.0, 922.8), (3581.5, 917.8)]),
    (3, [(2768.0, 749.4), (2776.7, 747.9), (2775.4, 739.6), (2767.1, 741.1)]),
    (0, [(3133.2, 661.5), (3138.7, 662.0), (3143.0, 647.2), (3136.9, 645.9)]),
    (1, [(2643.5, 502.3), (2652.1, 501.7), (2652.1, 492.5), (2643.5, 493.0)]),
    (0, [(2754.2, 481.5), (2764.4, 475.9), (2761.2, 468.2), (2749.6, 473.7)]),
    (1, [(2041.6, -371.0), (2052.7, -372.5), (2054.2, -378.0), (2052.7, -392.8), (2046.8, -396.9), (2037.9, -393.8), (2037.6, -388.2), (2041.6, -382.7), (2040.7, -376.2)]),
    (0, [(2186.4, -672.8), (2211.3, -681.4), (2207.3, -694.4), (2193.8, -690.1), (2186.4, -707.0), (2173.6, -702.7)]),
    (1, [(1909.3, -732.4), (1924.6, -736.5), (1922.2, -749.8), (1905.2, -746.1)]),
    (2, [(844.8, -1005.1), (849.1, -1003.2), (851.5, -1005.1), (855.2, -1022.3), (854.0, -1025.4), (850.0, -1025.8), (847.4, -1024.1), (844.1, -1008.4)]),
    (3, [(1222.3, -1316.0), (1240.8, -1320.9), (1235.6, -1340.4), (1216.7, -1336.3)]),
    (0, [(1362.9, -1481.8), (1369.0, -1490.5), (1351.1, -1509.9), (1343.7, -1498.8)]),
    (0, [(-1158.6, -1511.2), (-1149.3, -1514.1), (-1153.4, -1526.0), (-1162.6, -1523.0)]),
    (2, [(4786.1, -2087.3), (4816.1, -2096.5), (4814.2, -2105.0), (4783.7, -2095.2)]),
    (0, [(3865.9, -2125.2), (3877.3, -2125.2), (3877.3, -2142.2), (3865.9, -2142.6)]),
    (2, [(-881.5, -2169.4), (-877.4, -2173.1), (-881.5, -2176.8), (-885.2, -2172.8)]),
    (0, [(-980.7, -2208.9), (-973.3, -2219.4), (-977.9, -2224.6), (-986.1, -2215.3)]),
    (3, [(215.4, -2222.2), (221.5, -2222.2), (230.2, -2228.1), (229.5, -2237.3), (222.8, -2241.8), (213.2, -2237.3), (212.1, -2227.2)]),
    (1, [(-1422.6, -2289.8), (-1410.8, -2296.8), (-1417.1, -2306.1), (-1428.2, -2298.7)]),
    (3, [(-853.6, -2544.7), (-844.6, -2544.7), (-844.4, -2558.9), (-853.6, -2558.9)]),
    (0, [(-976.3, -2590.9), (-974.1, -2587.6), (-966.1, -2587.6), (-963.7, -2591.3), (-966.1, -2595.0), (-974.5, -2595.0)]),
    (0, [(1215.7, -2663.7), (1228.5, -2663.7), (1228.5, -2672.7), (1215.7, -2672.7)]),
    (1, [(3612.4, -2719.8), (3630.9, -2745.1), (3621.6, -2751.7), (3602.8, -2726.6)]),
    (2, [(-663.2, -2882.1), (-639.9, -2890.8), (-644.3, -2906.1), (-669.1, -2897.4)]),
    (2, [(-1475.5, -2998.9), (-1466.6, -2999.3), (-1467.0, -3007.8), (-1477.7, -3006.7)]),
    (0, [(198.5, -3317.2), (206.7, -3327.5), (198.5, -3334.6), (189.3, -3324.6)]),
    (3, [(6260.7, -3327.3), (6272.0, -3327.3), (6272.4, -3340.2), (6264.4, -3339.9), (6257.6, -3331.6)]),
    (0, [(-769.1, -3479.8), (-756.2, -3495.9), (-771.0, -3509.0), (-786.1, -3493.5)]),
    (0, [(-609.6, -3557.8), (-595.6, -3560.2), (-599.6, -3583.7), (-612.2, -3581.3)]),
    (0, [(3676.3, -3624.9), (3685.2, -3632.3), (3675.1, -3647.8), (3665.6, -3640.8)]),
    (2, [(-87.0, -4096.3), (-78.5, -4102.6), (-87.0, -4115.5), (-97.0, -4108.5)]),
    (3, [(5294.8, -4426.4), (5311.0, -4431.1), (5306.8, -4448.6), (5290.7, -4442.7)]),
    (0, [(-1201.8, -4497.8), (-1191.1, -4497.8), (-1185.9, -4500.6), (-1196.3, -4523.7), (-1201.3, -4520.9), (-1205.0, -4516.3), (-1206.8, -4510.8), (-1206.5, -4503.4)]),
    (2, [(-2696.1, -4841.9), (-2684.6, -4853.7), (-2698.3, -4867.0), (-2710.1, -4855.5)]),
    (1, [(-2198.8, -5003.2), (-2179.9, -5005.6), (-2181.8, -5015.8), (-2199.7, -5013.5)])]
def outlines(): return [shapely.make_valid(shapely.Polygon(r)) for _, r in CANOPY]
def forecourt(): return [p.buffer(7, join_style="mitre") for p in outlines()]
def islands(p):
    """pump islands along the canopy's long side, as many rows and places as fit: x, north, direction"""
    r = np.asarray(p.minimum_rotated_rectangle.exterior.coords); a, b = r[1] - r[0], r[2] - r[1]
    if np.hypot(*a) < np.hypot(*b): a, b = b, a
    l, w = np.hypot(*a), np.hypot(*b); u, v = a / l, b / w; c = r[:4].mean(0); m = max(1, round(w / 8.5)); n = max(1, int((l - 1) / 7.5)); q = p.buffer(-1.2); out = []; t = round(math.atan2(u[1], u[0]), 3)
    for i in range(m):
        for j in range(n):
            s = c + v * ((i + .5) / m - .5) * w + u * ((j + .5) / n - .5) * l
            if q.contains(shapely.Point(s)): out.append((round(float(s[0]), 2), round(float(s[1]), 2), t))
    s = p.representative_point(); return out or [(round(s.x, 2), round(s.y, 2), t)]
def posts():
    """what people walk around: the pump islands"""
    return np.array([(x + math.cos(a) * u - math.sin(a) * w, y + math.sin(a) * u + math.cos(a) * w) for p in outlines() for x, y, a in islands(p) for u in np.arange(-2.4, 2.5, .6) for w in (-.35, .35)])
def own(O):
    """recorded buildings that are the canopy itself"""
    T = shapely.STRtree(O); out = set()
    for p in outlines():
        for i in T.query(p, predicate="intersects"):
            c = shapely.intersection(O[i], p).area
            if c > .55 * O[i].area or c > .4 * p.area and O[i].area < 2.3 * p.area: out.add(int(i))
    return out
def cars(O):
    """somebody is filling up at every second place: x, north, heading, kind"""
    r = np.random.default_rng(11); rest = shapely.STRtree(np.delete(O, sorted(own(O)))); out = []
    for p in outlines():
        for x, y, a in islands(p):
            for s in (-1, 1):
                if r.random() < .5:
                    c = np.array([x - math.sin(a) * 1.75 * s, y + math.cos(a) * 1.75 * s]) + np.array([math.cos(a), math.sin(a)]) * r.uniform(-.9, .9)
                    if not len(rest.query(shapely.Point(c), predicate="dwithin", distance=2.6)): out.append((*c, a + (math.pi if r.random() < .5 else 0), int(r.choice(4, p=[.4, .35, .05, .2]))))
    return np.array(out)
def model(Z, O):
    """for src/fuel.js, and which recorded buildings are only the canopy itself"""
    T = shapely.STRtree(O); R = [r for r in pickle.load(open(WORK / "roads.pkl", "rb")) if not r["foot"] and not r["br"] and r["t"].get("highway", "").replace("_link", "") in ("primary", "secondary", "tertiary", "residential", "unclassified", "trunk")]; G = np.array([shapely.LineString(np.asarray(r["xyz"])[:, :2]) for r in R], object); K = shapely.STRtree(G); at, hide, mine = [], [], own(O)
    for (b, _), p in zip(CANOPY, outlines()):
        near = [O[i] for i in T.query(p.buffer(40)) if i not in mine]; hide += [int(i) for i in T.query(p, predicate="intersects") if i in mine]
        if shapely.intersection(shapely.union_all(near), p).area > .4 * p.area: continue   # a house stands over it
        s = islands(p); g = [float(Z([x], [y])[0]) for x, y, _ in s]
        # the price sign: beside the nearest street, where neither a house nor another street stands
        best = None; rk = K.query(p.buffer(60)); road = shapely.union_all([G[i].buffer(R[i]["w"] / 2) for i in rk]); solid = shapely.union_all([*near, p.buffer(1)])
        for i in rk:
            d0 = G[i].project(p.centroid)
            for o in range(-24, 25, 4):
                c, e = G[i].interpolate(d0 + o), G[i].interpolate(d0 + o + 1); t = np.array([e.x - c.x, e.y - c.y]); l = np.hypot(*t)
                if l < .5: continue
                t /= l; k = np.array([-t[1], t[0]]); k *= np.sign(k @ [p.centroid.x - c.x, p.centroid.y - c.y]) or 1; w = shapely.Point(np.array([c.x, c.y]) + k * (R[i]["w"] / 2 + 1.9))
                if road.distance(w) < 1.2 or solid.distance(w) < 1.3: continue
                d = w.distance(p) + abs(o) * .2
                if best is None or d < best[0]: best = (d, w.x, w.y, math.atan2(t[1], t[0]))
        ring = np.asarray(p.exterior.coords)[:-1]; ring = ring if p.exterior.is_ccw else ring[::-1]
        at.append(dict(b=b, r=[[round(float(x), 2), round(float(-y), 2)] for x, y in ring], g=round(max(g), 2), p=[[x, round(h, 2), -y, a] for (x, y, a), h in zip(s, g)], s=[round(best[1], 2), round(float(Z([best[1]], [best[2]])[0]) + .1, 2), round(-best[2], 2), round(best[3], 3)] if best else None))
    print("filling stations", len(at), "pump islands", sum(len(v["p"]) for v in at), "price signs", sum(v["s"] is not None for v in at), "buildings that are only the canopy", len(set(hide))); return dict(ring=[], x=0, z=0, g=0, h=0, hide=sorted(set(hide)), at=at)
if JLM: CANOPY = []; outlines = lambda: [shapely.box(9e5, 9e5, 9e5 + 1, 9e5 + 1)]; posts = lambda: np.zeros((0, 2)); cars = lambda O: np.zeros((0, 4))

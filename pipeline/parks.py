"""The two amusement parks, for src/parks.js: Luna Park Tel Aviv and Superland in Rishon LeZion -> "lunapark" and "superland" in tiles/landmarks.json.
Outlines, tracks, tents and most rides are mapped (OpenStreetMap); the turn of a ride and the few that are not mapped were read off satellite views."""
import math, functools
from osm import *
LUNA, SUPER = 35208625, 80798202
# kind, x, z (page metres, z to the south), turn, size and what else src/parks.js wants to know
RIDES = dict(lunapark=[
    ("wheel", 3629, -3082, .762, dict(h=60, n=42, look="luna")), ("starflyer", 3603, -3101.3, 0, dict(h=72)), ("spaceshot", 3628, -3146, .4, dict(h=65, up=45, seats=16, look="mamba")),
    ("boomerang", 3686, -3176, 0, {}), ("junior", 3664, -3122, 0, {}), ("twister", 3570.6, -3126.6, -.717, {}), ("fighter", 3571, -3156.6, 0, dict(p=11.5, r=9.5, look="king")), ("topspin", 3569.7, -3093, .785, {}),
    ("ship", 3535, -3077.2, -.998, {}), ("breakdance", 3485.5, -3169, -.3, dict(r=8.6)), ("tagada", 3505.5, -3127.2, 0, dict(r=4.7)), ("minitower", 3608, -3124, .7, dict(h=8)), ("minitower", 3612, -3120, .7, dict(h=8)), ("carpet", 3657.2, -3161.6, 0, {}),
    ("horses", 3592, -3142, 0, dict(r=5.4)), ("arms", 3595, -3123, 0, dict(r=4.6, n=8, v="plane")), ("arms", 3601, -3133, 0, dict(r=4, n=8, v="boat")), ("arms", 3535, -3121, 0, dict(r=7.4, n=10, v="elephant")), ("arms", 3584, -3111, 0, dict(r=2.4, n=5, v="swan")), ("arms", 3499, -3062.4, 0, dict(r=6.6, n=10, v="bike")),
    ("rally", 3616.9, -3188.6, .909, dict(l=19, w=9.5)), ("slides", 3515.2, -3245, 0, {})],
  superland=[
    ("wheel", -2927, 11217, 0, dict(h=35, n=36, look="super")), ("kumba", -2771, 10800, 0, {}), ("kids", -2876, 10852, 0, {}), ("spaceshot", -2751, 10871, .3, dict(h=90, up=80, seats=24, look="sky")), ("bungee", -2844, 10946, .35, dict(h=50)),
    ("fighter", -2826, 10824, .9, dict(p=16, r=13.5, look="typhoon")), ("arms", -2828, 10838, 0, dict(r=8.4, n=14, v="rocket")), ("minitower", -2838, 10812, 0, dict(h=9)), ("cups", -2853, 10858, 0, dict(r=5.6)), ("topspin", -2870, 11090, .2, dict(look="canyon")),
    ("horses", -2942, 11062, 0, dict(r=5)), ("horses", -2947, 11117, 0, dict(r=6.6, look="grey", v="barrel")), ("arms", -2950, 11131, 0, dict(r=5, n=9, v="elephant", tent=6.8)), ("arms", -2952, 11147, 0, dict(r=5, n=8, v="plane", tent=6.8)), ("miniwheel", -2939, 11103, .5, {}), ("horses", -2857, 11112, 0, dict(r=4.6)),
    ("flume", -2985, 11170, 0, {}), ("boats", -2915, 11140, 0, {}), ("antique", -2976, 11104, 0, {})])
LINES = dict(lunapark=dict(mono=[1168420531], train=[684085759, 698563294]), superland=dict(train=[382452880], cable=[382328255], cars=[174090731], pond=[174090734]))
PYLONS = [(-2858.4, 10836.2), (-2870.1, 10921.4), (-2886.8, 11044.2), (-2897, 11118.9), (-2905.5, 11181.2)]
PETAL = {174085358: "green", 174085356: "yellow", 174085350: "pink", 174085360: "silver"}   # the four big canopies in the middle of Superland
NAMED = {1168420525: "bumper", 174090737: "bumper", 485097304: "bumper", 1168420570: "ghost", 1168420574: "cinema", 1168420591: "ice", 1168140922: "gate", 1168420512: "tots", 1168444079: "stalls", 1168420504: "striped", 174085352: "station", 174085359: "timber", 174086848: "timber"}
SKIP = {1168420508, 1168420509, 1168420514, 1168420516, 1168420517, 1168420562, 1168420563, 1168420565, 1168420566, 1168420568, 1168420523, 174090732, 1168361544}   # rides mapped as buildings (built as rides), and the events hall beside Luna Park
FLOOR = dict(lunapark=[(3562, -3046), (3606, -3047), (3646, -3078), (3652, -3096), (3634, -3106), (3633, -3150), (3612, -3172), (3582, -3182), (3556, -3166), (3545, -3140), (3524, -3128), (3528, -3112), (3548, -3098), (3528, -3090), (3540, -3064), (3556, -3062)],
             superland=[(-2912, 10988), (-2890, 10962), (-2868, 10966), (-2846, 10976), (-2829, 10990), (-2832, 11012), (-2840, 11030), (-2845, 11052), (-2866, 11056), (-2884, 11044), (-2906, 11046), (-2922, 11030), (-2918, 11004)])
SIZE = dict(wheel=17, starflyer=9, spaceshot=6, fighter=9, topspin=9, ship=10, breakdance=9.5, tagada=6, minitower=2.5, carpet=6, horses=1.5, arms=2.5, cups=7, bungee=5, twister=11.5, rally=11, slides=0, boomerang=0, junior=0, kumba=0, kids=0, flume=0, boats=0, antique=0, miniwheel=5)
def area_of(k): A = layer("area"); i = np.nonzero(A.id == k)[0]; return A.g[i[0]] if len(i) else None
def lines_of(ids):
    L = layer("line"); return [L.g[i] for k in ids for i in np.nonzero(L.id == k)[0]]
def paved(): return [shapely.Polygon([(x, -z) for x, z in FLOOR[n]]) for n, k in (("lunapark", LUNA), ("superland", SUPER)) if _have(k)]
@functools.lru_cache(None)
def _have(k): return any(json.loads(t).get("tourism") == "theme_park" for t in _tags(k))
def _tags(k): t = pq.read_table(WORK / "osm_area.parquet", columns=["id", "tags"], filters=[("id", "=", k)]); return t["tags"].to_pylist()
def ground():
    """where no tree can stand: the rides, and low track"""
    out = [shapely.Point(x, -z).buffer(max(o.get("r", 0) + 2, SIZE[k])) for R in RIDES.values() for k, x, z, _, o in R if SIZE[k]]; L = layer("line"); A = layer("area")
    out += [shapely.buffer(g, 2.6) for g in L.geo(lambda t: t.get("roller_coaster") == "track")]; out += [shapely.buffer(g, 1.6) for n in LINES.values() for k, i in n.items() if k != "cable" for g in lines_of(i)]
    out += [shapely.buffer(g, 1.) for g in A.geo(lambda t: t.get("attraction") in ("water_slide", "bumper_car", "dark_ride", "amusement_ride"))]; out += [shapely.buffer(area_of(k), .5) for k in (*PETAL, *NAMED) if area_of(k) is not None]; out.append(shapely.buffer(shapely.LineString([(x, -z) for x, z in FLUME]), 3)); return [g for g in out if not g.is_empty]
FLUME = [(-2981, 11205), (-2972, 11200), (-2962, 11190), (-2963.5, 11170), (-2971, 11157), (-2975.7, 11148), (-2980, 11145), (-2984.2, 11149.6), (-2986.8, 11167), (-2987.5, 11184), (-2988.8, 11200)]
def free(Q): u = shapely.union_all(ground()); shapely.prepare(u); k = ~shapely.contains_xy(u, Q[:, 0], Q[:, 1]); print("trees and lamps moved out of the amusement parks' rides", int((~k).sum())); return Q[k]
@functools.lru_cache(None)
def _ways(k):
    """footways inside a park, and everything there that is not lawn"""
    a = max(polys(area_of(k)), key=lambda q: q.area); L = layer("line"); A = layer("area"); W = [shapely.intersection(L.g[i], a) for i in L.sel(lambda t: t.get("highway") in ("footway", "path", "pedestrian", "service", "steps"))]
    W = [g for g in W if not g.is_empty]; B = [A.g[i] for i in A.sel(lambda t: t.get("building", "no") != "no" or t.get("natural") == "water" or t.get("amenity") == "parking") if A.g[i].intersects(a)]; return a, W, shapely.union_all([*[shapely.buffer(g, 3.4) for g in W], *[shapely.buffer(g, 2.5) for g in B], *[g.buffer(1) for g in paved() if g.intersects(a)], *ground()])
def plant(Q):
    """Superland is full of tall trees; the satellite height map finds few of them. The rest by rule, between the paths and rides"""
    if area_of(SUPER) is None: return Q
    from scipy.spatial import cKDTree
    a, _, no = _ways(SUPER); R = np.random.default_rng(5); x0, y0, x1, y1 = a.bounds; X, Y = np.meshgrid(np.arange(x0, x1, 7.4), np.arange(y0, y1, 7.4)); c = np.column_stack([X.ravel(), Y.ravel()]) + R.uniform(-2.6, 2.6, (X.size, 2)); inner = a.buffer(-2); shapely.prepare(inner); shapely.prepare(no)
    c = c[shapely.contains_xy(inner, *c.T) & ~shapely.contains_xy(no, *c.T)]; c = c[(cKDTree(Q[:, :2]).query(c)[0] > 5) & (R.random(len(c)) < .72)]; kind = R.choice([0, 1, 7, 8, 3, 5, 6], len(c), p=[.30, .14, .16, .22, .06, .07, .05]); h = np.where(np.isin(kind, (7, 8)), R.uniform(8, 13, len(c)), R.uniform(5, 9.5, len(c))); print("trees by rule in Superland", len(c)); return np.concatenate([Q, np.column_stack([c, h * 3.2, kind, h])])
def lit(M):
    """low lanterns along the paths of both parks, every 17 m"""
    from scipy.spatial import cKDTree
    for k in (LUNA, SUPER):
        if area_of(k) is None: continue
        a, W, _ = _ways(k); N = []; hard = shapely.union_all([*ground(), *[shapely.buffer(g, 1.5) for g in W]]); shapely.prepare(hard)
        for g in W:
            for q in lines(g):
                for j, d in enumerate(np.arange(5, q.length, 17)):
                    p, e = q.interpolate(d), q.interpolate(min(d + .5, q.length)); l = math.hypot(e.x - p.x, e.y - p.y) or 1; s = 1.9 if j % 2 else -1.9; N.append((p.x - (e.y - p.y) / l * s, p.y + (e.x - p.x) / l * s))
        N = np.array(N); N = N[~shapely.contains_xy(hard, *N.T)]; keep = []
        for i, p in enumerate(N):
            if np.hypot(*(M[:, :2] - p).T).min() > 10 and all(math.hypot(*(N[j] - p)) > 11 for j in keep): keep.append(i)
        N = N[keep]; print("lanterns in a park", len(N)); M = np.concatenate([M, np.column_stack([N, np.zeros(len(N)), np.full(len(N), 2)])])
    return M
def model(Z, O):
    """for src/parks.js"""
    A = layer("area"); T = shapely.STRtree(O); out = {}; R1 = lambda v: round(float(v), 1); g = lambda x, z: round(float(np.atleast_1d(Z([x], [-z]))[0]), 2); line = lambda q: [[round(float(x), 2), round(float(-y), 2), g(x, -y)] for x, y in shapely.get_coordinates(q)[:, :2]]
    for n, k in (("lunapark", LUNA), ("superland", SUPER)):
        a = area_of(k)
        if a is None: print("not found", n); continue
        a = max(polys(a), key=lambda q: q.area); c = a.centroid; near = T.query(a, predicate="intersects"); hall = area_of(1168361544); hide = [int(i) for i in near if shapely.area(shapely.intersection(O[i], a)) > .5 * O[i].area and not (hall is not None and O[i].intersection(hall).area > .5 * O[i].area)]; houses = []
        for i in A.sel(lambda t: t.get("building", "no") != "no"):
            t, q = A.t[i], A.g[i]; j = int(A.id[i])
            if j in SKIP or not q.intersects(a) or q.intersection(a).area < .5 * q.area: continue
            kind = "petal" if j in PETAL else NAMED.get(j) or ("shelter" if t.get("amenity") == "shelter" or t["building"] == "roof" else "kiosk" if q.area < 60 else "hall")
            for p in polys(q): p = shapely.geometry.polygon.orient(shapely.simplify(p, .15), 1.); m = p.representative_point(); houses.append(dict(k=kind, id=j, c=PETAL.get(j, ""), g=g(m.x, -m.y), r=[[round(x, 2), round(-y, 2)] for x, y in np.asarray(p.exterior.coords)[:-1, :2]]))
        L = {m: line(shapely.line_merge(shapely.union_all(lines_of(i)))) if len(lines_of(i)) > 1 else line(lines_of(i)[0]) for m, i in LINES[n].items() if lines_of(i)}
        e = shapely.segmentize(a.exterior, 8); f = [[round(x, 2), round(-y, 2), g(x, -y)] for x, y in np.asarray(e.coords)[:, :2]]
        out[n] = dict(ring=[], x=R1(c.x), z=R1(-c.y), g=g(c.x, -c.y), h=0, hide=hide, rides=[dict(k=r, x=x, z=z, a=t, g=g(x, z), **o) for r, x, z, t, o in RIDES[n]], houses=houses, lines=L, fence=f, **(dict(pylons=[[x, z, g(x, z)] for x, z in PYLONS], flume=[[x, z, g(x, z)] for x, z in FLUME]) if n == "superland" else {})); print(n, "rides", len(RIDES[n]), "houses", len(houses), "placeholder houses taken out", len(hide))
    return out
if JLM: paved = lambda: []; free = plant = lit = lambda Q: Q; model = lambda Z, O: {}

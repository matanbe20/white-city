"""Two squares on Bialik Street in Ramat Gan, for src/bialik.js: Rambam Square ("Ordea") as rebuilt in 2022-23 and Independence Square ("Kofer HaYishuv").
Positions were read from satellite pictures and from photographs taken in the street, to about 1.5 m. x, north in metres."""
import math; from osm import *
ROAD = .359                              # the way the street through Rambam Square runs, anticlockwise from east
POND, MOUND = (3826.3, 613.5, 5.0), (3867.0, 624.7, 9.0)
LAWN = (3847.5, 611.5, 10.5, 5.0)        # centre, half length along the street, half width
STAGE = (3860.0, 576.0, 6.5, 6.0)
STATUE, BED = (3818.6, 605.2), (3810.5, 620.5, 5.5, 1.4)
KBEDS = [(3825.5, 125.0, 10.0, 2.2), (3799.0, 136.0, 3.4, 1.5)]   # flower beds of Independence Square: centre, half sizes
HATS = [(3800.0, 133.2, 0), (3814.0, 131.0, 1), (3824.5, 129.6, 0), (3790.0, 135.0, 1)]
# x, north, kind (as in tiles.py), height
PLANT = [(3867.0, 624.7, 0, 9.5), (3842.0, 612.5, 1, 14), (3851.5, 613.0, 1, 13), (3834.0, 628.5, 0, 6), (3842.0, 631.0, 0, 6.5), (3851.0, 634.0, 0, 6), (3812.0, 598.5, 0, 6), (3880.0, 620.5, 0, 5),
    (3800.8, 135.3, 5, 9.5), (3794.5, 134.6, 5, 9), (3810.3, 134.0, 6, 9), (3816.8, 130.0, 6, 15), (3818.6, 128.8, 6, 16), (3830.5, 134.0, 1, 11)]
import sites; PLANT += sites.PLANT
def turned(x, y, a, b, t): c, s = math.cos(t), math.sin(t); return shapely.Polygon([(x + c * u - s * v, y + s * u + c * v) for u, v in ((-a, -b), (a, -b), (a, b), (-a, b))])
def disc(x, y, r): return shapely.Point(x, y).buffer(r)
def lawn(): x, y, a, b = LAWN; return shapely.affinity.translate(shapely.affinity.rotate(shapely.affinity.scale(shapely.Point(0, 0).buffer(1), a, b), ROAD, origin=(0, 0), use_radians=True), x, y)
def solid(): return [disc(*POND), disc(*MOUND), lawn(), turned(*STAGE, ROAD), turned(*BED, ROAD), disc(*STATUE, 1.4), *[turned(*b, 0) for b in KBEDS], *sites.solid()]
def clear(Q):
    """trees of the old layout go, the ones seen in the photographs come"""
    new = np.array(PLANT); area = [*[g.buffer(1) for g in solid()], shapely.box(3784, 119, 3836, 143), *sites.paved()]; k = ~np.any([shapely.contains_xy(g, Q[:, 0], Q[:, 1]) for g in area], 0); k &= shapely.distance(shapely.points(Q[:, :2])[:, None], shapely.points(new[:, :2])[None]).min(1) > 3.5
    return np.concatenate([Q[k], np.column_stack([new[:, :2], new[:, 3] * 3.2, new[:, 2:]])])
def free(M):
    """lamps that would stand in the water or on the stage"""
    return M[~np.any([shapely.contains_xy(g.buffer(.5), M[:, 0], M[:, 1]) for g in solid()], 0)]
def posts():
    """what people walk around"""
    P = [np.array([r.interpolate(d).coords[0][:2] for d in np.arange(0, r.length, .7)]) for r in (g.exterior for g in solid())]; return np.concatenate([*P, np.array([h[:2] for h in HATS])])
def model(Z):
    g = lambda x, y: round(float(Z([x], [y])[0]), 2); at = lambda q: [q[0], -q[1], g(q[0], q[1]), *q[2:]]
    ordea = dict(pond=at(POND), mound=at(MOUND), lawn=at(LAWN), stage=at(STAGE), statue=at(STATUE), bed=at(BED), a=ROAD, chairs=[[round(x, 2), round(-y, 2), g(x, y), round(t, 2)] for t in (.3, .62, .95, 1.75, 2.3, 2.6, 3.35, 3.7, 4.5, 4.8, 5.75) for x, y in [(POND[0] + 6.9 * math.cos(t), POND[1] + 6.9 * math.sin(t))]], poles=[at(p) for p in ((3833.5, 606.5), (3841.0, 624.0), (3856.5, 632.0), (3873.0, 611.5), (3814.0, 612.5))])
    kofer = dict(beds=[at(b) for b in KBEDS], hats=[at(h) for h in HATS], flag=at((3805.5, 122.5)), lamps=[at(p) for p in ((3789.0, 128.0), (3808.5, 140.0), (3822.0, 137.5), (3837.0, 121.0))])
    return dict(ordeasquare=dict(ring=[], x=3845, z=-610, g=0, h=0, hide=[], **ordea), kofersquare=dict(ring=[], x=3812, z=-130, g=0, h=0, hide=[], **kofer))
if JLM: solid = lambda: []; clear = free = lambda Q: Q; posts = lambda: np.zeros((0, 2)); model = lambda Z: {}

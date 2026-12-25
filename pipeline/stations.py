"""The four railway stations along the Ayalon. Platforms are mapped; roofs, halls and footbridges were measured on the aerial photo of 2023.
Heights: platforms 1.1 m above the track bed, halls at the level of the street bridge beside them; the height of roofs is judged from photographs."""
import pickle; from osm import *
# strips of vaults: west and east corner at the south end, then at the north end, number of vaults
SAVIDOR = dict(strips=[((2245.8, 589.2), (2256.7, 588.0), (2271.5, 700.8), (2284.3, 698.7), 9), ((2260.3, 576.7), (2273.8, 574.2), (2286.5, 697.0), (2300.2, 694.2), 10), ((2273.8, 559.2), (2282.5, 555.8), (2301.0, 693.8), (2312.7, 691.7), 11)],
    thin=[((2272.0, 701.5), (2279.5, 700.0), (2277.0, 725.5), (2284.5, 724.5)), ((2287.0, 698.5), (2296.0, 696.8), (2294.0, 724.0), (2302.5, 722.5)), ((2302.0, 695.0), (2308.5, 693.6), (2308.5, 720.0), (2314.5, 718.8))],
    tubes=[((2215.8, 643.3), (2255.0, 633.6), 9.6), ((2255.0, 633.6), (2302.0, 624.0), 12.0), ((2302.0, 622.6), (2438.0, 624.8), 7.6)], piers=[(2234, 639), (2337, 623), (2388, 624), (2420, 624.5)],
    barrel=((2278.8, 734.2), (2279.2, 725.0), (2319.8, 730.0), (2318.3, 717.5)), flat=[((2288.5, 761.7), (2301.8, 759.0), (2299.3, 739.0), (2285.8, 740.0)), ((2307.7, 756.7), (2322.7, 754.0), (2320.0, 733.0), (2305.0, 736.7)), ((2301.8, 759.0), (2307.7, 756.7), (2305.0, 736.7), (2299.3, 739.0))])
SHALOM = dict(halls=[((1783.3, -474.0), (1806.2, -475.3), (1801.3, -560.3), (1779.2, -559.7)), ((1777.7, -593.2), (1799.8, -594.2), (1796.5, -675.5), (1774.0, -675.0))], bridge=((1737.5, -454.3), (1781.7, -503.5), 6.4))
HAGANA = dict(hall=((978.3, -2635.0), (1003.7, -2635.8), (1001.7, -2683.3), (975.3, -2681.7)), side=((1003.3, -2668.3), (1022.0, -2669.0), (1021.3, -2686.7), (1001.8, -2685.0)),
    thin=[((975.0, -2704.0), (981.0, -2704.0), (975.6, -2682.5), (981.6, -2682.5)), ((991.7, -2705.0), (1000.0, -2705.0), (992.6, -2684.0), (1000.8, -2684.0)), ((990.4, -2732.0), (998.4, -2732.0), (991.2, -2706.0), (999.4, -2706.0)), ((1010.8, -2712.5), (1016.8, -2712.5), (1012.4, -2687.0), (1018.4, -2687.0)), ((1013.6, -2668.0), (1020.0, -2668.0), (1014.8, -2643.0), (1021.0, -2643.0))])
UNIVERSITY = dict(roof=((2857.2, 2800.8), (2878.0, 2790.0), (2883.8, 2849.2), (2905.5, 2841.7)), n=9)
PLATFORM = {295284571: 0, 295284572: 0, 295284578: 0, 83841366: 1, 83841367: 1}   # mapped as areas
LINES = {83841365: (2, 8.6), 95201307: (2, 8.4), 95705151: (2, 7.2), 28563315: (3, 8.2), 295572892: (3, 8.0)}   # mapped as lines: width measured
q = lambda p: shapely.convex_hull(shapely.MultiPoint(p))
def own(O):
    """recorded buildings that the models replace"""
    z = [shapely.union_all([q(s[:4]) for s in SAVIDOR["strips"]] + [q(p) for p in (SAVIDOR["barrel"], *SAVIDOR["flat"], *SAVIDOR["thin"])] + [shapely.LineString(t[:2]).buffer(t[2] / 2) for t in SAVIDOR["tubes"]]).buffer(2), shapely.union_all([q(p) for p in SHALOM["halls"]]).buffer(2), shapely.union_all([q(HAGANA["hall"]), q(HAGANA["side"])]).buffer(2), q(UNIVERSITY["roof"]).buffer(2)]
    T = shapely.STRtree(O); return {int(i) for g in z for i in T.query(g, predicate="intersects") if shapely.intersection(O[i], g).area > .45 * O[i].area}
def model(Z, O):
    A, L = layer("area"), layer("line"); at = {int(k): i for i, k in enumerate(A.id)}; al = {int(k): i for i, k in enumerate(L.id)}; R = pickle.load(open(WORK / "roads.pkl", "rb"))
    def level(x, y, r=60):   # the street bridge beside the hall
        v = [p[2] for s in R if s["br"] and not s["foot"] and s["t"].get("highway", "").replace("_link", "") in ("primary", "secondary", "tertiary") for p in np.asarray(s["xyz"]) if np.hypot(p[0] - x, p[1] - y) < r]; return round(float(np.median(v)), 2) if v else None
    P = []
    rails = shapely.union_all(L.geo(lambda t: t.get("railway") in ("rail", "light_rail") and t.get("tunnel", "no") == "no")).buffer(1.65, cap_style="flat")   # half a train and a hand's width
    def plat(g, s):
        g = shapely.difference(g, rails); g = g.buffer(-.8).buffer(.8, join_style="mitre")
        g = max(polys(g), key=lambda p: p.area) if g.geom_type != "Polygon" else g; g = shapely.simplify(g, .15); c = np.asarray(g.exterior.coords)[:-1]; c = c if g.exterior.is_ccw else c[::-1]; h = float(np.median(Z(c[:, 0], c[:, 1]))); P.append(dict(s=s, y=round(h + 1.1, 2), r=[[round(float(x), 2), round(float(-y), 2)] for x, y in c]))
    for k, s in PLATFORM.items():
        if k in at: plat(A.g[at[k]], s)
    for k, (s, w) in LINES.items():
        if k in al: plat(L.g[al[k]].buffer(w / 2, cap_style="flat"), s)
    W = lambda p: [[round(x, 2), round(-y, 2)] for x, y in p]; top = lambda s: float(np.median([p["y"] for p in P if p["s"] == s])); lv = [level(2300, 790, 70), level(1790, -577), level(1000, -2620, 50)]
    print("stations: platforms", len(P), "at", [round(top(s), 1) for s in range(4)], "street bridges at", lv, "replace", len(own(O)), "buildings")
    G = lambda p: [round(p[0], 2), round(float(Z([p[0]], [p[1]])[0]), 2), round(-p[1], 2)]
    return dict(ring=[], x=0, z=0, g=0, h=0, hide=sorted(own(O)), plat=P, top=[round(top(s), 2) for s in range(4)], lv=lv,
        savidor=dict(strips=[[*W(s[:4]), s[4]] for s in SAVIDOR["strips"]], thin=[W(p) for p in SAVIDOR["thin"]], tubes=[[*W(t[:2]), t[2]] for t in SAVIDOR["tubes"]], piers=[G(p) for p in SAVIDOR["piers"]], barrel=W(SAVIDOR["barrel"]), flat=[W(p) for p in SAVIDOR["flat"]]),
        shalom=dict(halls=[W(p) for p in SHALOM["halls"]], bridge=[*W(SHALOM["bridge"][:2]), SHALOM["bridge"][2]]), hagana=dict(hall=W(HAGANA["hall"]), side=W(HAGANA["side"]), thin=[W(p) for p in HAGANA["thin"]]), university=dict(roof=W(UNIVERSITY["roof"]), n=UNIVERSITY["n"]))

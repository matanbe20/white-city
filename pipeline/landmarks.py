"""Outlines and ground levels for the hand-made landmarks (src/landmarks.js), and which surveyed blocks they replace -> tiles/landmarks.json"""
import math; from tiles import Z; from osm import *; from roads import num
# name: how to find the outline. Building ids: municipal first, then OpenStreetMap; "osm" takes map outlines that are not buildings of their own
WANT = dict(circ=["m19166", "w90723265"], tri=["m19141", "w90723261"], sq=["m19165", "w90723278"], shalom=["m19552", "w90837257"], habima=["m31439", "w149522836"], clock=["m7506", "w640627236"], peter=["m6813", "w256604699"], light=["m65933", "w560065217"], dellal=["m13813", "w218656641"])
MAP = dict(peterNave=103818601, peterTower=1185648014, clockO=640627236, chimney=99814944, fountain=1019049226, amir=1160236534, habimaO=149522836, lightO=560065217)
ALSO = dict(clock=["m7506", "w640627236"], chimney=["w99814944"], peter=["w103818601", "w256604699", "w1185648014"], light=["w560065216", "w560065217", "w560065218"], amir=["w1160236534"], tri=["w586301544"], habima=["ms122112223_207095ISR"])
def ring(g): p = max(polys(g), key=lambda q: q.area); p = shapely.simplify(p, .12); p = shapely.geometry.polygon.orient(p, 1.0); return [[round(x, 2), round(-y, 2)] for x, y in np.asarray(p.exterior.coords)[:-1, :2]]
if __name__ == "__main__":
    A = json.loads((WORK / "buildings.json").read_text(encoding="utf8")); O = shapely.from_wkb(np.load(WORK / "outlines.npy", allow_pickle=True)); by = {a["id"]: i for i, a in enumerate(A)}; L = layer("area"); at = {int(k): i for i, k in enumerate(L.id)}; out = {}
    def rec(g, hide, h): c = g.centroid; q = shapely.get_coordinates(shapely.segmentize(g, 4)); z = Z(q[:, 0], q[:, 1]); return dict(ring=ring(g), x=round(c.x, 2), z=round(-c.y, 2), g=round(float(np.median(z)), 2), lo=round(float(z.min()), 2), h=h, hide=hide)
    for n, ids in WANT.items():
        i = next((by[k] for k in ids if k in by), None)
        if i is None: print("not found", n); continue
        out[n] = rec(O[i], sorted({by[k] for k in ids + ALSO.get(n, []) if k in by}), A[i]["h"]); out[n]["muni"] = int(A[i]["id"][0] == "m" and A[i]["id"][1] != "s")
    for n, k in MAP.items():
        if k in at: out[n] = rec(L.g[at[k]], sorted({by[q] for q in ALSO.get(n, []) if q in by} | ({i for i in shapely.STRtree(O).query(L.g[at[k]], predicate="intersects").tolist() if shapely.intersection(O[i], L.g[at[k]]).area > .7 * O[i].area} if n in ("fountain", "chimney") else set())), num(L.t[at[k]].get("height")) if "height" in L.t[at[k]] else 0)
        else: print("not found", n)
    # Carmel Market: stalls on both sides of the mapped market street, wherever the houses leave room
    T = shapely.STRtree(O); W = layer("line"); l = next((W.g[i] for i in range(len(W.id)) if W.id[i] == 5013381), None); S = []
    for d in np.arange(6, l.length - 6, 2.7) if l is not None else []:
        p, q = l.interpolate(d - .5), l.interpolate(d + .5); u = np.array([q.x - p.x, q.y - p.y]); u /= np.hypot(*u); c = (np.array([p.x, p.y]) + [q.x, q.y]) / 2
        for s in (1, -1):
            n = np.array([-u[1], u[0]]) * s; f = next((o for o in (2.9, 2.5, 2.1) if not len(T.query(shapely.Point(c + n * (o + .9)), predicate="intersects"))), None)
            if f and int(d / 2.7) % 9 != 4: x, y = c + n * f; S.append([round(x, 2), round(float(Z([x], [y])[0]) + .13, 2), round(-y, 2), round(math.atan2(-n[1], -n[0]), 3)])
    if S: out["market"] = dict(ring=[], x=round(np.mean([s[0] for s in S]), 1), z=round(np.mean([s[2] for s in S]), 1), g=0, h=0, hide=[], at=S)
    P = layer("point"); k = next((i for i in range(len(P.t)) if P.t[i].get("wikidata") == "Q6596651"), None)
    if k is not None: p = P.g[k]; out["rising"] = dict(ring=[], x=round(p.x, 2), z=round(-p.y, 2), g=round(float(Z([p.x], [p.y])[0]) + .13, 2), h=15, hide=[])
    OUT.mkdir(parents=True, exist_ok=True); (OUT / "landmarks.json").write_text(json.dumps(out, separators=(",", ":"))); print({n: (len(v["ring"]), v["g"], v["h"], v["hide"]) for n, v in out.items()})

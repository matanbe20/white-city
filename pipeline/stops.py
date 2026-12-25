"""Bus stops: mapped points, moved to the kerb of the street they serve and turned toward it -> tiles/stops.json as [x, z, ground, angle, shelter, lines, name, English name].
Run after tiles.py and before traffic.py, which keeps parked cars out of the bays and leads each bus line from stop to stop."""
import pickle; import tiles; from tiles import Z; from scipy.spatial import cKDTree; from osm import *
if __name__ == "__main__":
    P, A = layer("point"), layer("area"); R = [r for r in pickle.load(open(WORK / "roads.pkl", "rb")) if r["k"] >= 1 and r["k"] < 6 and not r["br"] and len(r["xyz"]) > 1]; G = np.array([shapely.LineString(r["xyz"][:, :2]) for r in R]); T = shapely.STRtree(G); O = shapely.from_wkb(np.load(WORK / "outlines.npy", allow_pickle=True)); B = shapely.STRtree(O); x0, y0, x1, y1 = box(DETAIL) if "DETAIL" in globals() else (-3500, -6000, 6500, 5500); out, seen = [], []; no = 0
    tiles.init(WORK / "tiles_state.pkl"); posts = cKDTree(np.concatenate([tiles.S["trees"][:, :2], tiles.S["lamps"][:, :2]])); serve = []
    for i in P.sel(lambda t: t.get("highway") == "bus_stop"):
        p = P.g[i]; t = P.t[i]
        if not (x0 < p.x < x1 and y0 < p.y < y1): continue
        k = T.query_nearest(p, max_distance=22)
        if not len(k): no += 1; continue
        r, g = R[k[0]], G[k[0]]; s = g.project(p); a, b = (np.array(g.interpolate(np.clip(s + o, 0, g.length)).coords[0]) for o in (-1, 1)); d = (b - a) / (np.hypot(*(b - a)) + 1e-9); c = (a + b) / 2; n = np.array([-d[1], d[0]]); q = np.array([p.x, p.y]) - c; side = 1 if q @ n >= 0 else -1; n = n * side
        for sh, deep, o in [(t.get("shelter") != "no", 2.0, o) for o in (0, 1.5, -1.5, 3, -3, 5, -5, 7, -7)] + [(False, .7, o) for o in (0, 1, -1, 2.5, -2.5, 5, -5)]:   # a shelter where there is room for one, else only the pole; a few metres aside if a tree or a lamp stands there
            at = c + n * (r["w"] / 2 + .55 + deep / 2) + d * o
            if any(abs((posts.data[j] - at) @ d) < (2.5 if sh else .6) and abs((posts.data[j] - at) @ n) < deep / 2 + .25 for j in posts.query_ball_point(at, 3.2)): continue
            f = shapely.Polygon([at + d * u * (2.2 if sh else .3) + n * v * deep / 2 for u, v in ((1, 1), (1, -1), (-1, -1), (-1, 1))])
            if not len(B.query(f.buffer(.5), predicate="intersects")) and all(shapely.distance(G[j], f) > R[j]["w"] / 2 + .2 for j in T.query(f, predicate="dwithin", distance=14)): break
        else: no += 1; continue
        if any(np.hypot(*(at - v)) < 6 for v in seen[-400:]): continue
        seen.append(at); out.append([round(float(at[0]), 2), round(float(-at[1]), 2), round(float(Z([at[0]], [at[1]])[0]) + .14, 2), round(float(np.arctan2(-n[0], n[1])), 3), int(sh), t.get("route_ref", ""), t.get("name", ""), t.get("name:en", "")])   # the open side looks at the street
        serve.append([float(at[0]), float(at[1]), float(-n[1]), float(n[0]), t.get("route_ref", "")])   # with the direction of travel: the stop is on its right
    (OUT / "stops.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf8"); (WORK / "stops.json").write_text(json.dumps(serve), encoding="utf8"); print("bus stops", len(out), "with shelter", sum(q[4] for q in out), "no room or no street", no)

"""Lifts at the ends of raised footbridges (mapped as highway=elevator) -> "lifts" in tiles/landmarks.json: x, z, ground, deck, direction the deck comes from"""
import pickle, math
from osm import *
def model(Z):
    P = layer("point"); at = {tuple(np.round(shapely.get_coordinates(P.g[i])[0][:2], 1)) for i in P.sel(lambda t: t.get("highway") == "elevator")}; out = {}
    for r in pickle.load(open(WORK / "roads.pkl", "rb")):
        q = np.asarray(r["xyz"]) if len(r["xyz"]) > 1 and not r["rail"] and r["br"] else None
        if q is None: continue
        for e, n in ((0, 1), (-1, -2)):
            k = tuple(np.round(q[e][:2], 1)); g = float(np.atleast_1d(Z([q[e][0]], [q[e][1]]))[0])
            if k in at and q[e][2] - g > 2.5: d = q[n] - q[e]; l = math.hypot(d[0], d[1]) or 1; c = 1.25 / l; out[k] = [round(float(q[e][0] - d[0] * c), 2), round(float(-q[e][1] + d[1] * c), 2), round(g, 2), round(float(q[e][2]), 2), round(math.atan2(d[0] / l, -d[1] / l), 3)]
    print("lifts at footbridges", len(out)); return dict(lifts=dict(ring=[], x=0, z=0, g=0, h=0, hide=[], at=list(out.values())))

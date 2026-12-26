"""Checks of the built city against facts that do not come from our own pipeline: published heights, known coordinates, known addresses. python tests/accuracy.py"""
import gzip, json, re, sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import numpy as np, shapely; from scipy.spatial import cKDTree
from config import *; from tiles import Z
A = json.loads((WORK / "buildings.json").read_text(encoding="utf8")); G = shapely.from_wkb(np.load(WORK / "outlines.npy", allow_pickle=True)); T = shapely.STRtree(G); F = json.loads(gzip.decompress((OUT / "find.bin").read_bytes())); bad = 0
def check(name, ok, got):
    global bad; bad += not ok; print("ok  " if ok else "FAIL", name, got)
def near(lat, lon, r=45): x, y = to_m.transform(lon, lat); p = shapely.Point(x - OX, y - OY); i = T.query(p.buffer(r), predicate="intersects"); return p, i
# published heights (Wikidata) against the survey, for towers inside Tel Aviv-Yafo, where the pipeline does not use them. Matched by the building's identity in OpenStreetMap, not by height; buildings that took their height from this same list are left out
bad_items = {"Q9141733", "Q131338833", "Q20501898"}   # 377 m is feet; the other two are not finished
B = json.loads((RAW / "wikidata_heights.json").read_text(encoding="utf8"))["results"]["bindings"]; seen, E, FL = set(), [], []
from osm import layer, detail_area; L = layer("area"); cl = lambda n: re.sub(r"[^a-z0-9\u05d0-\u05ea]+", " ", re.sub(r"\(.*?\)|building|hotel", " ", (n or "").lower())).strip(); O = {}
for k in L.sel(lambda t: "building" in t):   # the outline that carries the item's own id or name
    t = L.t[k]
    for n in {t.get("wikidata", ""), cl(t.get("name")), cl(t.get("name:en")), cl(t.get("name:he"))}:
        if len(n) > 5: O.setdefault(n, k)
for b in B:
    q = b["i"]["value"].rsplit("/", 1)[1]; h = float(b.get("h", {}).get("value", 0)); k = next((O[n] for n in (q, cl(b["iLabel"]["value"]), cl(b.get("he", {}).get("value"))) if n in O), None)
    f = float(b.get("f", {}).get("value", 0))
    if q in seen or q in bad_items or not 60 <= h <= 300 or k is None or f and not 2.4 < h / f < 7: continue   # the same sanity rule as in the pipeline: a published height with impossible storeys counts a mast or is a mistake
    seen.add(q); g = L.g[k]; i = [j for j in T.query(g, predicate="intersects") if shapely.intersection(G[j], g).area > .4 * min(G[j].area, g.area) and A[j]["city"] == "Tel Aviv-Yafo"]
    if i and not any(A[j]["e"] & 32 for j in i): j = max(i, key=lambda j: A[j]["h"]); E.append((b["iLabel"]["value"], h, A[j]["h"])); FL += [(b["iLabel"]["value"], f, A[j]["fl"])] if f else []
d = np.array([o - h for _, h, o in E]); ok = np.abs(d) < np.maximum(8, .07 * np.array([h for _, h, _ in E])); print("     outside 7 %:", [(n[:26], round(h), round(o)) for (n, h, o), g in zip(E, ok) if not g]); check(f"{len(E)} published tower heights in Tel Aviv: at least 80 % within 7 %, median error under 4 m", ok.mean() >= .8 and np.median(np.abs(d)) < 4, f"{ok.mean():.0%} within, median error {np.median(np.abs(d)):.1f} m")
r = np.array([o / f for _, f, o in FL]); ok = np.abs(r - 1) < .2; print("     floors off by more than a fifth:", [(n[:24], int(f), int(o)) for (n, f, o), g in zip(FL, ok) if not g]); check(f"floors of {len(FL)} published towers: at least 70 % within a fifth", ok.mean() >= .7, f"{ok.mean():.0%}")
n = [a["id"] for a in A if a["h"] > 60 and a["h"] / max(a["fl"], 1) > 5.2]; check("no tower with storeys over 5.2 m", not n, n[:6])
W, m = np.load(WORK / "water.npy"), json.loads((WORK / "dem.json").read_text()); w = lambda x, y: float(W[int((m["y1"] - y) / m["water"]), int((x - m["x0"]) / m["water"])]); q = [w(-650, 927), w(1864, 9315)]; check("the marinas of Tel Aviv and Herzliya lie at sea level: -0.5 to 0.5 m", all(-.5 < v < .5 for v in q), [round(v, 2) for v in q]); from osm import sea; check("the old port of Jaffa is open sea", shapely.contains_xy(sea(), -2330, -2790), "")
v = np.concatenate([(lambda t: t["gV"][t["gC"] == 13])(np.load(f)) for f in (WORK / "tiles").glob("*.npz")]); d = v[:, 2] - Z(v[:, 0], v[:, 1]); q = v[d.argmax()]; check("no water standing in the air: at most 5 m over the ground beside it", d.max() < 5, f"{d.max():.1f} m at {q.round().tolist()}")
q = max((a["h"] for j in T.query(shapely.Point(1385, -666).buffer(20), predicate="intersects") for a in [A[j]]), default=0); check("Azrieli Sarona stands: 238 m", abs(q - 238) < 17, f"{q:.0f} m"); p, i = near(32.083333, 34.803889, 60); k = max(i, key=lambda k: A[k]["h"]); check("Moshe Aviv Tower, Ramat Gan: 244 m (published height, used by the pipeline)", abs(A[k]["h"] - 244) < 12, f"{A[k]['h']:.0f} m {A[k]['id']}")
for i, h in [("m19151", 40), ("m31607", 40), ("m23862", 20)]:
    k = next((k for k, a in enumerate(A) if a["id"] == i), None)
    if k is not None: check(f"podium {i} ({A[k]['name']}) is not a tower: under {h} m", A[k]["h"] < h, f"{A[k]['h']:.0f} m")
if any(a["id"].startswith("g") for a in A):   # Ramat Gan's own records: local build only
    q = F and [A[j]["fl"] for j in T.query(shapely.Point(4165, 1217).buffer(40), predicate="intersects")]; check("Jabotinsky 112, Ramat Gan, has its 17 floors (seen in street photographs)", 17 in q, sorted(q))
N, K, PK = [], [], []   # the street network, parked cars
for f in (WORK / "traffic").glob("*.json"): q = json.loads(f.read_text(encoding="utf8")); N += q["graph"]; PK.append(np.load(f.with_suffix(".npz"))["cars"])
PK = np.concatenate(PK); e = lambda p: (p[0], p[1]); st, en = set(), set()
for r in N: st.add(e(r["p"][0])); en.add(e(r["p"][-1])); (None if r["d"] else (st.add(e(r["p"][-1])), en.add(e(r["p"][0]))))
check("the street network holds together: under 3 % of all ends lead nowhere", len(en - st) / len(en) < .03, f"{len(en - st) / len(en):.1%} of {len(en)}")
i = T.query(shapely.points(PK[:, :2]), predicate="within")[0]; check("no parked car stands inside a building: under 0.1 %", len(set(i)) / len(PK) < .001, f"{len(set(i))} of {len(PK)}")
LP = np.concatenate([q for f in (WORK / "tiles").glob("*.npz") if len(q := np.load(f)["lamps"])]); MP = np.concatenate([np.array(r["p"])[:, :2] for r in N if r["t"] in (2, 3, 4) and not r["z"]]); far = (cKDTree(LP[:, :2]).query(MP)[0] > 34).mean(); check("main streets are lit: under 4 % of their points lie over 34 m from a lamp", far < .04, f"{far:.1%}")
kt = cKDTree(PK[:, :2]); c = sum(1 for a, b in kt.query_pairs(1.7)); check("no parked car stands in another", c == 0, c)
for n, lanes, (w0, s0, e0, n0) in [("איילון דרום", 3, (1000, -1500, 3000, 3000)), ("שדרות רוטשילד", 1, (-900, -2500, 800, -400))]:
    q = [r for r in N if n in r["n"][0] and w0 < r["p"][0][0] < e0 and s0 < r["p"][0][1] < n0]; ln = [sum(np.hypot(*np.diff(np.array(r["p"])[:, :2], axis=0).T)) for r in q]; ok = sum(l for l, r in zip(ln, q) if r["d"] == 1 and r["l"] >= lanes) / max(sum(ln), 1); check(f"{n} in the city: one way with at least {lanes} lanes on 80 % of its length", ok > .8, f"{ok:.0%} of {sum(ln) / 1000:.1f} km")
for i, lo, hi in [("m64468", 55, 66), ("m29701", 95, 108)]:
    k = next((k for k, a in enumerate(A) if a["id"] == i), None)   # these numbers exist only in the municipal build
    if k is not None: check(f"tower {i} (City Hall 62 m, Isrotel 104 m)", lo < A[k]["h"] < hi, f"{A[k]['h']:.0f} m")
# every ordinary building against its own line in the survey: a shifted row or a rule gone wrong shows here
from muni_read import MUNI; import muni_read
if MUNI and any(a["id"][0] == "m" and a["id"][1] != "s" for a in A):
    V = {f"m{m['id_binyan']}": m for m in muni_read.buildings()[1]}; fl = lambda v: float(v) if v not in (None, "") else np.nan; q = [(a, V[a["id"]]) for a in A if a["id"] in V]
    b = np.array([a["h"] for a, _ in q]); r = np.array([fl(m["gova_simplex_2019"]) for _, m in q]); t = np.array([fl(m["dsm_max"]) for _, m in q]); mn = np.array([fl(m["dsm_mean"]) for _, m in q]); k = (r > 6) & (t > 6) & (np.abs(r - t) < 4) & (mn > .6 * r) & (mn < t + 1);   # tall over most of the outline, so not a podium with a tower
    e = np.abs(b - r)[k] / r[k]; check(f"{k.sum()} ordinary buildings keep their surveyed height (within 15 %)", (e < .15).mean() > .985, f"{(e < .15).mean() * 100:.1f} %")
i = [j for j in T.query(shapely.Point(540, -600).buffer(18), predicate="intersects")]; check("Habima Square is open ground", not i, [A[j]["id"] for j in i]); z = Z([1645, 1660, 1720, 1600], [-400, -470, -394, -520]); check("no false hill under the Azrieli towers: 10 to 20 m", z.min() > 10 and z.max() < 20, z.round(1))
# no whole plot (over 3,000 m2) as tall as a tower that stands on it. Steps of one tower mapped as separate pieces are fine; three known plots carry only slim mapped pieces
K = [k for k, a in enumerate(A) if a["h"] > 60]; Q = shapely.STRtree(G[K]); p, q = Q.query(G[K], predicate="intersects"); m = p < q; p, q = p[m], q[m]; s = shapely.area(shapely.intersection(G[K][p], G[K][q])) / np.minimum(shapely.area(G[K][p]), shapely.area(G[K][q])); w = [(A[K[i]]["id"], A[K[j]]["id"], A[K[i]]["name"][:18]) for i, j, v in zip(p, q, s) if v > .5 and max(A[K[i]]["area"], A[K[j]]["area"]) > 3000]; check("no plot repeats the tower that stands on it", len(w) <= 3, f"{len(w)} {w[:6]}")
# ground levels, metres over the sea
for n, lat, lon, lo, hi in [("Gordon beach", 32.0826, 34.7672, -.5, 4), ("Old Jaffa hill", 32.0541, 34.7522, 18, 40), ("Dizengoff Square", 32.07806, 34.77415, 5, 16), ("Givatayim hill (Kozlovsky)", 32.0693, 34.8133, 55, 90), ("Ayalon at HaShalom", 32.0735, 34.7930, 3, 20)]: p, _ = near(lat, lon); z = float(Z([p.x], [p.y])[0]); check(f"ground at {n}: {lo} to {hi} m", lo <= z <= hi, f"{z:.1f} m")
from scipy import ndimage as nd; D = np.asarray(np.load(WORK / "dem.npy", mmap_mode="r")); J = json.loads((WORK / "dem.json").read_text()); dry = ~nd.binary_dilation(D[::8, ::8] < -1, iterations=12)   # 200 m from the sea: cliffs and quays there are real
S = [(float(d[a, b]), int(J["x0"] + 2 * b), int(J["y1"] - 2 * a)) for k in (0, 1) for d in [np.abs(np.diff(D, axis=k))] for a, b in zip(*np.nonzero(d > 5)) if dry[min(a // 8, dry.shape[0] - 1), min(b // 8, dry.shape[1] - 1)]]; check("no walls in the ground inland: steps over 5 m between points 2 m apart, at bridge ramps only", len(S) < 300 and max(S, default=(0,))[0] < 8, f"{len(S)}, largest {max(S, default=(0, 0, 0))}")
# every building stands on a tile that was built
TS_ = {tuple(t) for t in json.loads((WORK / "tiles.json").read_text())}; miss = sum((int(a["x"] // 512), int(a["n"] // 512)) not in TS_ for a in A); check("no building without its map tile", miss == 0, miss)
# old quarters and boulevards
import pickle; C = np.array([(a["x"], a["n"]) for a in A]); hood = lambda n: shapely.contains_xy(shapely.union_all(L.g[L.sel(lambda t: t.get("name:en") == n and t.get("place"))]), *C.T); low = np.array([a["fl"] <= 5 and a["h"] < 20 and a["st"] != 11 and a["area"] > 40 for a in A]); sty = np.array([a["st"] for a in A]); tiled = np.array([a["tile"] for a in A])
k = hood("Old Jaffa, Jaffa Port") & low; check("Old Jaffa is built of stone: 85 % of its low houses", (sty[k] == 10).mean() > .85, f"{(sty[k] == 10).mean():.0%} of {k.sum()}"); k = hood("Neve Tzedek") & low & np.array([a["fl"] <= 3 for a in A]); check("Neve Tzedek has tiled roofs: 30 to 70 % of its small houses", .30 < tiled[k].mean() < .70, f"{tiled[k].mean():.0%} of {k.sum()}")
TR = np.concatenate([t[:, :2] for f in (WORK / "tiles").glob("*.npz") if len(t := np.load(f)["trees"])]); TT = cKDTree(TR); RD = [r for r in pickle.load(open(WORK / "roads.pkl", "rb")) if len(r["xyz"]) > 1 and r["k"] >= 1 and not r["br"]]; RL = np.array([shapely.linestrings(r["xyz"][:, :2]) for r in RD]); RW = np.array([r["w"] / 2 for r in RD])
i = [k for k, r in enumerate(RD) if "רוטשילד" in r["t"].get("name", "") and -400 < r["xyz"][0][0] < 520 and -1750 < r["xyz"][0][1] < -700]; m = shapely.union_all(RL[i]).buffer(15).buffer(-14); n = int(shapely.contains_xy(m, *TR.T).sum()); check("Rothschild Boulevard has its trees: over 60 between the carriageways", n > 60, n)
(a, b), d = shapely.STRtree(RL).query_nearest(shapely.points(TR), max_distance=12, return_distance=True, all_matches=False); w = (d < RW[b] - .3).sum() / len(TR); check("trees standing in the street: under 0.5 %", w < .005, f"{w:.2%}")
if MUNI and any(a["id"][0] == "m" and a["id"][1] != "s" for a in A):
    q = np.array([(f["geometry"]["x"] - OX, f["geometry"]["y"] - OY) for f in muni_read.features("trees") if isinstance((f.get("geometry") or {}).get("x"), float)]); d = TT.query(q)[0]; check("surveyed trees stand where the survey has them: 85 % within 2.5 m", (d < 2.5).mean() > .85, f"{(d < 2.5).mean():.0%} of {len(q)}")
# addresses: city hall, theatres, museums... within 60 m of their known position
S = {}; k = 0
for (h, e), c, sc in zip(F["streets"], F["count"], F["sc"]):
    for q in range(k, k + c): S[h, F["hn"][q], F["cities"][sc][1]] = q
    k += c
TA, RG, GV = "Tel Aviv-Yafo", "Ramat Gan", "Givatayim"
for s, no, city, lat, lon in [("אבן גבירול", "69", TA, 32.08155, 34.78075), ("דיזנגוף", "50", TA, 32.0752, 34.7749), ("רוטשילד", "16", TA, 32.0631, 34.7706), ("אלנבי", "110", TA, 32.06441, 34.77219), ("שאול המלך", "27", TA, 32.0774, 34.7868)]:
    q = next((v for (h, n, c), v in S.items() if n == no and c == city and s in h), None)
    if q is None: check(f"address {s} {no}", False, "missing"); continue
    p, _ = near(lat, lon); d = np.hypot(F["x"][q] - p.x, F["n"][q] - p.y); check(f"address {s} {no}, {city}", d < 80, f"{d:.0f} m off, building height {A[F['b'][q]]['h']:.0f} m")
n = {c: sum(k for k, sc in zip(F["count"], F["sc"]) if F["cities"][sc][1] == c) for c in (TA, RG, GV)}; check("addresses in Tel Aviv, Ramat Gan, Givatayim", n[TA] > 5e4, n)
z = Z(*np.meshgrid(np.arange(575, 660, 10.), np.arange(190, 350, 10.))); check("Rabin Square is level ground (houses around it: 9.4 to 11 m)", 8.5 < z.min() and z.max() < 12, f"{z.min():.1f} to {z.max():.1f} m")
q = [A[j]["id"] for j in T.query(shapely.box(582, 180, 655, 345), predicate="intersects") if A[j]["h"] > 5]; check("no house stands on Rabin Square", not q, q)
import tayelet; en, ex, eh, ew, _ = tayelet.edge(); m = (en > -1040) & (en < 720); z = Z(ex[m] + 8, en[m]); s0 = Z(ex[m] - ew[m] - 6, en[m]); check("the promenade lies at the level of its hotels, above the sand", np.abs(z - eh[m]).max() < 1.2 and np.median(z - s0) > 1.5, f"off by up to {np.abs(z - eh[m]).max():.1f} m, {np.median(z - s0):.1f} m above the beach")
ZO = json.loads((OUT / "zoo.json").read_text()); ar = layer("area"); zg = ar.g[list(ar.id).index(1003998576)]; q = np.array([v for k in ZO["herds"] for v in k["p"]]); pt = shapely.points(q[:, 0], -q[:, 1]); check("animals stay inside the Safari and out of its houses", shapely.contains(zg, pt).all() and not len(T.query(pt, predicate="within")[0]), f"{len(q)} places, {len(ZO['herds'])} herds")
wet = 0
for f in (WORK / "tiles").glob("*.npz"):
    d = np.load(f); k = d["gC"][d["gI"][:, 0]] == 13
    if k.any() and len(d["trees"]): wet += len(np.unique(shapely.STRtree(shapely.polygons(d["gV"][d["gI"][k]][:, :, :2])).query(shapely.points(d["trees"][:, :2]), predicate="within")[0]))
check("no tree stands in the water: under 20", wet < 20, wet)
raw = json.loads((OUT / "stops.json").read_text(encoding="utf8")); BS = np.array([v[:4] for v in raw], float); hit = T.query(shapely.points(BS[:, 0], -BS[:, 1]), predicate="within")[0]; check("bus stops at their mapped places, none inside a house", len(BS) > 1000 and not len(hit), f"{len(BS)}, {len(set(hit))} inside; with lines {sum(bool(v[5]) for v in raw)}")
import re; ln, near_, far_ = {}, 0, 0
for f in (WORK / "traffic").glob("*.json"):
    for s in json.loads(f.read_text(encoding="utf8"))["graph"]:
        for l in {x for q in s.get("b", ()) for x in q.split(",") if x}: ln.setdefault(l, []).append(shapely.LineString(s["p"]))
if (WORK / "osm_buslines.json").exists():
    L_ = layer("line"); at_ = {int(k): i for i, k in enumerate(L_.id)}; D_ = detail_area(); shapely.prepare(D_); got = []
    for t, w in json.loads((WORK / "osm_buslines.json").read_text(encoding="utf8")):
        w = [L_.g[at_[k]] for k in w if k in at_]; w = [g for g in w if shapely.contains(D_, g)]; r = re.sub(r"\s", "", t.get("ref", ""))
        if r in ("1", "2", "104", "174") and sum(g.length for g in w) > 6000: a = shapely.union_all(w); got.append(shapely.intersection(a, shapely.union_all(ln[r]).buffer(14)).length / a.length)
    check("bus lines run where the map draws them in full (city lines 1, 2, 104, 174): over 70 % on average", len(got) > 4 and np.mean(got) > .7, f"{len(ln)} lines; " + ", ".join(f"{v:.0%}" for v in got))
SB = json.loads((WORK / "stops.json").read_text(encoding="utf8")); SP = np.array([v[:4] for v in SB]); CA = np.concatenate([np.load(f)["cars"][:, :2] for f in (WORK / "traffic").glob("*.npz")]); from scipy.spatial import cKDTree as KD
bay = sum(any(abs((CA[j] - p[:2]) @ p[2:]) < 6 and abs((CA[j] - p[:2]) @ (-p[3], p[2])) < 4.5 for j in I) for p, I in zip(SP, KD(CA).query_ball_point(SP[:, :2], 8))); check("no parked car stands in the bay of a bus stop: under 2 %", bay < .02 * len(SP), f"{bay} of {len(SP)}")
sail = json.loads((OUT / "landmarks.json").read_text())["tayelet"]; low = [A[j]["id"] for j in range(len(A)) if A[j]["h"] > 15 and A[j]["e"] & 4 and -1200 < A[j]["x"] < -560 and -1100 < A[j]["n"] < 760 and shapely.contains(shapely.union_all(layer("area").geo(lambda t: t.get("natural") == "beach")), shapely.Point(A[j]["x"], A[j]["n"]))]; check("no tall house without a recorded height on the beach", not low, low)
LJ = json.loads((OUT / "landmarks.json").read_text()); q = [k for k in "cityhall ganhair einav tumarkin rabin century lakehouse centuryfountain tents bialikmall tayelet stadium mall spiral dan hilton habima clock".split() if k not in LJ]; check("hand-made landmarks have their place", not q, q or len(LJ))
# milestone 8: no invented house across a street, filling stations, railway stations, the Diamond Exchange district
W_ = layer("line"); D_ = detail_area(); shapely.prepare(D_); st = np.array([g for g in W_.geo(lambda t: (t.get("highway") in ("motorway", "trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "living_street") or t.get("railway") in ("rail", "light_rail")) and t.get("tunnel", "no") == "no" and t.get("bridge", "no") == "no" and not t.get("covered"))], object)
hide = {i for v in LJ.values() if isinstance(v, dict) for i in v.get("hide", [])}; ms = [j for j in range(len(A)) if A[j]["id"].startswith("ms") and j not in hide]; a_, b_ = shapely.STRtree(st).query(G[ms], predicate="intersects"); q = sorted({A[ms[i]]["id"] for i, k in zip(a_, b_) if shapely.intersection(G[ms[i]], st[k]).length > 4}); check("no machine-found house stands across a street or a railway", not q, q[:8] or len(ms))
import fuel, stations; C_ = fuel.outlines(); at = LJ["fuel"]["at"]; P_ = layer("point"); fp = [g for g in P_.geo(lambda t: t.get("amenity") == "fuel")] + [g.centroid for g in layer("area").geo(lambda t: t.get("amenity") == "fuel")]; ft = shapely.STRtree(fp); d = np.array([shapely.distance(c, fp[ft.nearest(c)]) for c in C_]); check("filling stations: 40 stand, nine in ten canopies within 45 m of one on the map", len(at) == 40 and (d < 45).mean() > .85, f"{len(at)}; {(d < 45).mean():.0%}, farthest {d.max():.0f} m")
pm = np.array([[p[0], -p[2]] for v in at for p in v["p"]]); q = [A[j]["id"] for j in np.unique(T.query(shapely.points(pm), predicate="within")[1]) if j not in hide and A[j]["h"] > 2]; check("no pump stands inside a house", not q, q or len(pm))
rl = shapely.STRtree(W_.geo(lambda t: t.get("railway") in ("rail", "light_rail"))); pl = [shapely.Polygon([(x, -z) for x, z in p["r"]]) for p in LJ["stations"]["plat"]]; d = [shapely.distance(p, rl.geometries[rl.nearest(p)]) for p in pl]; check("ten platforms at four stations, each beside its track (0.8 to 4 m)", len(pl) == 10 and len({p["s"] for p in LJ["stations"]["plat"]}) == 4 and min(d) > .8 and max(d) < 4, [round(v, 1) for v in d])
JS = (Path(__file__).resolve().parent.parent / "src" / "bursa.js").read_text(encoding="utf8"); PUB = dict(leonardo=157, diamond=103, shimshon=81.4, maccabi=86.5, noam=50.3, avgad=59.6, silver=56.4, twins=53.6, onetower=158)   # Hebrew Wikipedia, Skyscraper Center
got = {k: float(re.search(r"(?:H = |y \+ 153, y \+ )([\d.]+)", JS[JS.index(f"  {k}(B, d"):]).group(1)) for k in PUB}; check("towers of the Diamond Exchange district within 8 m of their published heights, and on their outlines", all(abs(got[k] - v) <= 8 for k, v in PUB.items()) and all(LJ[k]["hide"] for k in PUB), {k: f"{got[k]:g}/{v:g}" for k, v in PUB.items()})
import sites, squares; from tiles import Z as Z_; q = {}
for n, w, u0, u1, w0, w1, tilt in (("Microsoft", sites.MS, -84, 84, -24, 24, 1.6), ("AppsFlyer", sites.FEDCO, -26, 27, -38, 39, 2), ("O2", sites.O2, -54, 53, -31, 18, 2.6)): c = np.array([sites.world(w, u, v) for u in np.linspace(u0, u1, 9) for v in np.linspace(w0, w1, 5)]); z = Z_(c[:, 0], c[:, 1]); q[n] = round(float(z.max() - z.min()), 1); q[n + " ok"] = q[n] <= tilt
check("ground under the three sites in Herzliya is level", all(v for k, v in q.items() if k.endswith("ok")), {k: v for k, v in q.items() if not k.endswith("ok")})
tr = np.concatenate([np.load(f)["trees"][:, :2] for f in sorted((WORK / "tiles").glob("*.npz"))]); q = [round(float(np.hypot(*(tr - p[:2]).T).min()), 1) for p in squares.PLANT]; stray = tr[shapely.distance(shapely.points(tr), shapely.multipoints(np.array([p[:2] for p in squares.PLANT]))) > .5]; inside = sum(int(shapely.contains_xy(g.buffer(-.3), stray[:, 0], stray[:, 1]).sum()) for g in squares.solid()); check("squares and gardens: nine in ten trees seen in photographs stand, no others in ponds, beds and on stages", np.mean(np.array(q) < 1.5) >= .9 and inside == 0, f"{np.mean(np.array(q) < 1.5):.0%} of {len(q)}, {inside} strays")
import bridges; Y = LJ["yarkonroads"]; wt = shapely.union_all([g for g, t in zip(layer("area").g, layer("area").t) if t.get("natural") == "water" and 1900 < g.centroid.y < 12000]); pr = [p for n in bridges.GROUPS for p in Y[n]["piers"]]; q = sum(bool(shapely.contains_xy(wt, p[0], -p[1])) for p in pr); rl = {n: round(sum(2 * len(r) for r in Y[n]["rails"])) for n in bridges.GROUPS}
check("road bridges over the Yarkon: railings on all four, no pier in the river", all(v > 80 for v in rl.values()) and len(pr) > 8 and q == 0, f"{rl} m, {len(pr)} piers, {q} in the water")
mq = sites.quay(); gx, gy = np.meshgrid(np.arange(1980, 2160, 3.), np.arange(9292, 9600, 3.)); wb = [g for i, g in zip(layer("area").id, layer("area").g) if i == 277505336][0]; k = shapely.contains_xy(mq, gx, gy) & (shapely.distance(shapely.points(gx, gy), wb) > 6); zz = Z(gx[k], gy[k])
dz = Z(*shapely.get_coordinates(shapely.segmentize(sites.deck()[0], 3)).T); dc = np.concatenate([Z(*shapely.get_coordinates(shapely.segmentize(q.buffer(-1), 3)).T) for q in sites.cliff()]); check("the tall hotels of Herzliya stand on level ground", np.ptp(dc) < .5 and abs(np.median(dc) - sites.CLIFF) < .2, f"{dc.min():.2f} to {dc.max():.2f} m"); check("pool terrace of the Dan Accadia is level", np.ptp(dz) < .3 and abs(np.median(dz) - sites.DECK) < .2, f"{dz.min():.2f} to {dz.max():.2f} m")
check("quay of Herzliya marina is level, none of it in the water", k.sum() > 300 and np.ptp(zz) < .35 and mq.intersection(wb).area < 1, f"{k.sum()} points, {zz.min():.2f} to {zz.max():.2f} m, {mq.area:.0f} m2")
WI, RL = (json.loads((OUT / f"{n}.json").read_text()) for n in ("wires", "rails")); wp = np.array(WI["pts"]); sp = np.array(WI["spans"]).reshape(-1, 2); f = np.linspace(0, 1, 9)[None, :, None]; wm = (wp[sp[:, :1]] * (1 - f) + wp[sp[:, 1:]] * f).reshape(-1, 4); tg = [shapely.LineString([p[:2] for p in w["p"]]) for w in RL]; ti, td = shapely.STRtree(tg).query_nearest(shapely.points(wm[:, :2]), return_distance=True, all_matches=False); near = td < 1.6
def over(k, t): p = np.array(RL[t]["p"]); return wm[k, 2] - np.interp(tg[t].project(shapely.Point(wm[k, :2])), np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))], p[:, 2])
wh = np.array([over(k, t) for k, t in zip(ti[0][near], ti[1][near])]); check("the overhead line hangs over its track, 4 to 6.4 m up", len(wh) > 30000 and np.percentile(td[near], 95) < .7 and ((wh > 4) & (wh < 6.4)).mean() > .998, f"{len(wh)} places, sideways up to {np.percentile(td[near], 95):.2f} m, {np.percentile(wh, .5):.1f} to {np.percentile(wh, 99.5):.1f} m, lowest {wh.min():.1f}, masts {len(WI['posts'])}")
js = [(round(float(abs(p[i + 1, 2] - p[i, 2])), 1), *p[i, :2].round().tolist()) for w in RL for p in [np.array(w["p"])] for i in np.nonzero(np.abs(np.diff(p[:, 2])) > .5)[0] if abs(p[i + 1, 2] - p[i, 2]) > .2 * np.hypot(*(p[i + 1, :2] - p[i, :2]))]; check("no track jumps from one level to another", all(j[0] < 1.5 for j in js), sorted(js, reverse=True)[:4])
h = np.array([a["h"] for a in A]); g = np.array([a["g"] for a in A]); check("no building without height or under the sea", (h > 1.5).all() and (g > -1.5).all(), f"lowest {h.min():.1f}, ground {g.min():.1f} to {g.max():.1f}"); print("failed", bad); sys.exit(bool(bad))

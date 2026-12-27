"""Outlines and ground levels for the hand-made landmarks (src/landmarks.js), and which surveyed blocks they replace -> tiles/landmarks.json"""
import math; from tiles import Z; from osm import *; from roads import num
# name: how to find the outline. Building ids: municipal first, then OpenStreetMap; "osm" takes map outlines that are not buildings of their own
WANT = dict(circ=["m19166", "w90723265"], tri=["m19141", "w90723261"], sq=["m19165", "w90723278"], shalom=["m19552", "w90837257"], habima=["m31439", "w149522836"], clock=["m7506", "w640627236"], peter=["m6813", "w256604699"], light=["m65933", "w560065217"], dellal=["m13813", "w218656641"])
MAP = dict(peterNave=103818601, peterTower=1185648014, clockO=640627236, chimney=99814944, fountain=1019049226, amir=1160236534, habimaO=149522836, lightO=560065217)
ALSO = dict(clock=["m7506", "w640627236"], chimney=["w99814944"], peter=["w103818601", "w256604699", "w1185648014"], light=["w560065216", "w560065217", "w560065218"], amir=["w1160236534"], tri=["w586301544"], habima=["ms122112223_207095ISR"])
# towers and big buildings (src/towers.js): map outlines in the order the model uses them (ids of buildings when they start with a letter), then buildings to hide besides those that stand inside the outlines
TOWERS = dict(spiral=(["1421220023"], ["m15625"]), toha1=(["596325030"], ["m9596", "r8376733"]), toha2=(["1551624980"], ["m9650"]), sapir=(["699687111"], []), icon=(["1252559087"], []), aviv=(["503369428", "503512749"], []), menora=(["1588392714", "1588401911", "488918064"], []), harel=(["1575881130", "503088185", "1575881129"], []),
    atrium=(["363472882", "487924331", "1489683751"], []), gruner=(["164669823", "507674659"], []), sarona=(["509799258", "509799257"], []), electra=(["512052062", "90723266"], []), stadium=(["294628634", "881631534", "1185173931"], []), mall=(["294635033"], []))
# hotels of the seafront (src/hotels.js), the same way; LEVELS: towers whose steps are mapped as 3D parts, cut into storeys of one shape each
TOWERS |= dict(dan=(["491790921", "491790917"], []), hilton=(["491906167", "491906169", "491906171"], []), renaissance=(["2589781"], []), sheraton=(["87699880", "491810967", "491872311"], []), herods=(["87699862"], []), crowne=(["87699873"], []), carlton=(["42562436"], []), david=(["90846147"], []), panorama=(["90846144"], []), kempinski=(["1254529617"], []), isrotel=(["90843668"], ["m29700", "m29701"]), opera=(["491273222", "87700339"], []))
# Rabin Square (src/square.js): city hall body, its deck, the pool; `st` is the flight of stairs between deck and square
TOWERS |= dict(cityhall=(["31786632", "203810057", "203810095"], ["m64468", "m23862"]), ganhair=(["90843660"], ["m62963"]), einav=(["491297758"], []), century=(["539793996", "539793692", "539793697", "539793695"], ["m28917", "m28918", "m28919", "m28920"]))
# Ramat Gan (src/ramatgan.js): the National Park's lake house, fountain and tents, and Bialik Mall
TOWERS |= dict(lakehouse=(["1004176296", "1167851532", "15796095"], ["g6353"]), centuryfountain=(["503211675"], []), tents=(["391603162"], []), bialikmall=(["129843506"], []))
# the Diamond Exchange district
# two shops asked for by name (src/shops.js)
TOWERS |= dict(tuval20=(["194838555"], ["g494"]), yehudit19=(["157388106"], ["g551"]))
TOWERS |= dict(gibor=(["1182741435"], []), ayalontower=(["1182746852"], []), leonardo=(["1587070015"], []), diamond=(["91065424"], []), shimshon=(["503467605"], []), maccabi=(["126469107"], []), noam=(["342512964"], []), crystal=(["1587568911"], []), onetower=(["1413824344"], []), timetower=(["506502615"], []), samsung=(["173056759"], []), shoham=(["1587568900"], []), avgad=(["91213742"], []), silver=(["183322045"], []), shap=(["1587816824"], []), insurance=(["173059129"], []), hugi=(["173059130"], []), gindi=(["173057897", "173057898"], []), twins=(["503370416", "166149796"], []), hakikar=(["173057353"], []), beyond=(["1250693015"], []), hitower=(["860931324"], []), shachar=(["367017464"], []), exchange=(["1512319050", "1512319051"], []), oz=(["91213741", "91213740"], []))
# Bialik Street (src/bialik.js): round Rambam Square and Independence Square
TOWERS |= dict(ordcinema=(["175068439"], ["g4402"]), synagogue=(["175068407"], ["h9889"]), beitezrach=(["334238942", "334238829"], ["h9877"]), ordeatower=(["503813559", "503813557"], ["w503813559"]), ochre=(["175068397"], ["g4492"]), koferhouse=(["1324350479"], ["g2338"]), hotelbialik=(["334244043"], ["w334244043"]), miriamtower=(["330286384", "539823807"], ["g2012", "w330286384"]), koferblock=(["236762674"], ["g2062"]))
# Herzliya Pituach (src/herzliya.js)
TOWERS |= dict(microsoft=(["850603618"], ["w850603618"]), fedco=(["1076716546", "1076716544"], ["w1076716546", "w1076716544"]), o2=(["840542532"], ["w840542532"]), daniel=(["1008856976", "1008860216"], []), oceanos=(["976680658"], []), sharon=(["1180198564"], []), marinahouses=(["98045877", "98045874", "98045876", "437567036", "98045878", "98045879", "437567037", "1022121382", "977388398"], []), accadia=(["976703515", "976703514", "976703516", "976703518", "976703519"], ["w976703521", "w976703524", "w976795958"]), marina=(["12529439", "476062100", "976438367"], ["ms122112223_32376ISR", "ms122112223_209243ISR", "ms122112223_223545ISR", "ms122112223_246158ISR", "ms122112223_319243ISR", "ms122112223_325290ISR", "ms122112223_366010ISR", "ms122112223_398659ISR"]), ahuzat=(["1591400579", "1591400580", "1427652683"], ["w1250693014", "ms122112223_400732ISR"]))
SPOTS = dict(tumarkin=1067614291, rabin=3176663724)   # monuments mapped as points
LEVELS = dict(isrotel=(90843668, 3), opera=(87700339, 2))
ALLEYS = (182735292, 37557857, 182735295, 157902459, 43513543, 182735296, 182735297, 312911734, 469428063, 619898535, 182735293)   # side streets of Carmel Market
def levels(L, base, grow):
    """[bottom, top, outlines] for every height at which the union of the mapped parts changes"""
    P = []
    for i in L.sel(lambda t: t.get("building:part", "no") != "no" or t.get("building", "no") != "no"):
        t = L.t[i]; h = num(t.get("height")) or 3.3 * num(t.get("building:levels")); lo = num(t.get("min_height")) or (3.3 * num(t.get("building:min_level")) if not t.get("height") else 0)
        if h > lo and L.g[i].representative_point().within(base.buffer(grow)): P.append((lo, h, L.g[i]))
    Y = sorted({round(v, 1) for p in P for v in p[:2]}); out = []
    for a, b in zip(Y, Y[1:]):
        g = [p[2] for p in P if p[0] <= a + .06 and p[1] >= b - .06]
        if g and b - a > .3: out.append([a, b, [ring(q) for q in polys(shapely.union_all(g).buffer(.15, join_style="mitre").buffer(-.15, join_style="mitre")) if q.area > 12]])
    return out
def ring(g): p = max(polys(g), key=lambda q: q.area); p = shapely.simplify(p, .12); p = shapely.geometry.polygon.orient(p, 1.0); return [[round(x, 2), round(-y, 2)] for x, y in np.asarray(p.exterior.coords)[:-1, :2]]
if __name__ == "__main__":
    A = json.loads((WORK / "buildings.json").read_text(encoding="utf8")); O = shapely.from_wkb(np.load(WORK / "outlines.npy", allow_pickle=True)); by = {a["id"]: i for i, a in enumerate(A)}; L = layer("area"); at = {int(k): i for i, k in enumerate(L.id)}; out = {}
    if JLM: import jerusalem, fuel, lifts, sys; out = jerusalem.model(Z, O, by, A) | lifts.model(Z) | dict(fuel=fuel.model(Z, O)); OUT.mkdir(parents=True, exist_ok=True); (OUT / "landmarks.json").write_text(json.dumps(out, separators=(",", ":"))); print({n: (len(v["ring"]), v["g"], len(v["hide"])) for n, v in out.items()}); sys.exit()
    def rec(g, hide, h): c = g.centroid; q = shapely.get_coordinates(shapely.segmentize(g, 4)); z = Z(q[:, 0], q[:, 1]); return dict(ring=ring(g), x=round(c.x, 2), z=round(-c.y, 2), g=round(float(np.median(z)), 2), lo=round(float(z.min()), 2), h=h, hide=hide)
    for n, ids in WANT.items():
        i = next((by[k] for k in ids if k in by), None)
        if i is None: print("not found", n); continue
        out[n] = rec(O[i], sorted({by[k] for k in ids + ALSO.get(n, []) if k in by}), A[i]["h"]); out[n]["muni"] = int(A[i]["id"][0] == "m" and A[i]["id"][1] != "s")
    for n, k in MAP.items():
        if k in at: out[n] = rec(L.g[at[k]], sorted({by[q] for q in ALSO.get(n, []) if q in by} | ({i for i in shapely.STRtree(O).query(L.g[at[k]], predicate="intersects").tolist() if shapely.intersection(O[i], L.g[at[k]]).area > .7 * O[i].area} if n in ("fountain", "chimney") else set())), num(L.t[at[k]].get("height")) if "height" in L.t[at[k]] else 0)
        else: print("not found", n)
    OT = shapely.STRtree(O); oa = shapely.area(O)
    at |= {-int(k): i for k, i in list(at.items()) if k < 0}   # relations carry negative numbers
    for n, (R, extra) in TOWERS.items():
        g = [O[by[k]] if k in by else L.g[at[int(k)]] if k.isdigit() and int(k) in at else None for k in R]
        if any(q is None for q in g): print("not found", n, [k for k, q in zip(R, g) if q is None]); continue
        u = shapely.union_all(g); q = OT.query(u, predicate="intersects"); inside = q[shapely.area(shapely.intersection(O[q], u)) > (.8 if n == "stadium" else .5) * oa[q]]; out[n] = rec(max(polys(u), key=lambda p: p.area), sorted({int(i) for i in inside} | {by[k] for k in extra if k in by}), 0); out[n]["r"] = [ring(q) for q in g]
        if n == "bialikmall": out[n]["hide"] = [i for i in out[n]["hide"] if A[i]["id"] != "w340427651"]   # the Elram tower stands on the mall
        if n == "marina":   # the paved quay between the mall and the basin
            import sites; q = sites.quay(); out[n]["quay"] = [ring(q)]; print("quay", round(q.area), "holes", len(q.interiors))
        if n == "marinahouses":
            import sites; q, l = sites.edges(); out[n]["quay"] = [ring(p) for p in q]; out[n]["rail"] = [[[round(x, 2), round(-y, 2)] for x, y in np.asarray(k.simplify(.15).coords)[:, :2]] for k in l]
        if n == "accadia":   # the low halls between the mapped houses, the pool
            import sites; p, q = sites.deck(); low = shapely.make_valid(L.g[at[976703524]]).difference(shapely.union_all(g).buffer(.3)); out[n]["low"] = [ring(k) for k in polys(low) if k.area > 200]; out[n]["pool"] = ring(p); out[n]["deck"] = [ring(q), sites.DECK]
        if n == "einav": out[n]["hide"] = []   # stands on the roof of the shopping centre
        if n == "cityhall": q = L.g[at[203810058]].bounds; out[n]["st"] = [round(q[0], 2), round(-q[3], 2), round(q[2], 2), round(-q[1], 2)]; out[n]["hide"] = [by[k] for k in extra if k in by] or out[n]["hide"]
        if n in LEVELS and LEVELS[n][0] in at: out[n]["lv"] = levels(L, L.g[at[LEVELS[n][0]]], LEVELS[n][1])
    # Carmel Market: stalls on both sides of the mapped market street, wherever the houses leave room
    # footbridges over the Yarkon: the line of their decks
    import pickle; R = pickle.load(open(WORK / "roads.pkl", "rb")); q = {k: [[round(float(v), 2) for v in (x, -y, z)] for x, y, z in r["xyz"]] for r in R if r["br"] for k, m in (("wauchope", "גשר ווקופ"), ("expo", "גשר התערוכה")) if r["t"].get("name") == m and r["foot"]}
    if len(q) == 2: out["yarkon"] = dict(ring=[], x=290, z=-2500, g=0, h=0, hide=[], **q)
    v = {k: [[round(float(v), 2) for v in (x, -y, z)] for x, y, z in r["xyz"]] for r in R for k, i in (("ussishkin", 30780461), ("yehudit", 321303490)) if r["id"] == i}; print("bridges", list(v))
    if len(v) == 2: out["crossings"] = dict(ring=[], x=1300, z=-500, g=0, h=0, hide=[], **v)
    import bridges; out["yarkonroads"] = dict(ring=[], x=1000, z=-2150, g=0, h=0, hide=[], **bridges.model(R, L, Z))
    import tayelet; q = tayelet.model(Z); out["tayelet"] = dict(ring=[], x=-750, z=100, g=0, h=0, hide=sorted({int(i) for a, b in tayelet.PERGOLA for i in shapely.STRtree(O).query(shapely.box(a - 6, b - 6, a + 6, b + 6), predicate="intersects") if O[i].area < 500} | {int(i) for d in tayelet.decks() for i in shapely.STRtree(O).query(d, predicate="intersects") if shapely.intersection(O[i], d).area > .35 * O[i].area}), **q)   # what is built in below a deck is no house on it
    # planned and being dug: the plot is mapped, the towers are drawn only on request (src/future.js). What a machine once saw there is gone
    if 157445606 in at: q = L.g[at[157445606]]; out["verticalcity"] = rec(q, [int(i) for i in shapely.STRtree(O).query(q.buffer(3), predicate="intersects") if A[i]["id"][:2] == "ms" and shapely.intersection(O[i], q).area > .4 * O[i].area], 0); out["verticalcity"]["r"] = [ring(q)]
    import squares; out |= squares.model(Z)
    import parks; out |= parks.model(Z, O); import lifts; out |= lifts.model(Z)
    import fuel, stations; out["fuel"] = fuel.model(Z, O); out["stations"] = stations.model(Z, O)
    T = shapely.STRtree(O); W = layer("line"); l = next((W.g[i] for i in range(len(W.id)) if W.id[i] == 5013381), None); S = []
    for d in np.arange(6, l.length - 6, 2.7) if l is not None else []:
        p, q = l.interpolate(d - .5), l.interpolate(d + .5); u = np.array([q.x - p.x, q.y - p.y]); u /= np.hypot(*u); c = (np.array([p.x, p.y]) + [q.x, q.y]) / 2
        for s in (1, -1):
            n = np.array([-u[1], u[0]]) * s; f = next((o for o in (2.9, 2.5, 2.1) if not len(T.query(shapely.Point(c + n * (o + .9)), predicate="intersects"))), None)
            if f and int(d / 2.7) % 9 != 4: x, y = c + n * f; S.append([round(x, 2), round(float(Z([x], [y])[0]) + .13, 2), round(-y, 2), round(math.atan2(-n[1], -n[0]), 3)])
    # the alleys: stalls on the first metres off the market street, further in the tables of the cafes the map shows there, under strings of lights
    C, H = [], []; rnd = np.random.default_rng(5); main = l
    for a in ALLEYS if main is not None else []:
        l = next((W.g[i] for i in range(len(W.id)) if W.id[i] == a), None)
        if l is None: continue
        free = lambda c, n: next((o for o in np.arange(3.6, .9, -.3) if not len(T.query(shapely.Point(c + n * (o + .95)), predicate="intersects"))), None)
        for d in np.arange(2.5, l.length - 2.5, 2.9):
            p, q = l.interpolate(d - .5), l.interpolate(d + .5); u = np.array([q.x - p.x, q.y - p.y]); u /= np.hypot(*u); c = (np.array([p.x, p.y]) + [q.x, q.y]) / 2; m = main.distance(shapely.Point(c)); A2 = []
            for s in (1, -1):
                n = np.array([-u[1], u[0]]) * s; f = free(c, n); A2.append(f)
                if f is None or f < 1.5 and s < 0 or m < 4.5: continue
                x, y = c + n * f; e = [round(x, 2), round(float(Z([x], [y])[0]) + .13, 2), round(-y, 2), round(math.atan2(-n[1], -n[0]), 3)]
                if m < 32: S += [e] if rnd.random() < .8 else []
                elif rnd.random() < .62: C.append(e + [int(rnd.random() < .45)])
            if m > 12 and int(d / 2.9) % 2 == 0: n = np.array([-u[1], u[0]]); z = round(float(Z([c[0]], [c[1]])[0]) + 4.3, 2); H.append([round(float(v), 2) for v in (*(c + n * ((A2[0] or 1) + .9)), *(c - n * ((A2[1] or 1) + .9)))] + [z])
    print("market stalls", len(S), "cafe tables", len(C), "strings of lights", len(H))
    if S: out["market"] = dict(cafe=C, lights=H, ring=[], x=round(np.mean([s[0] for s in S]), 1), z=round(np.mean([s[2] for s in S]), 1), g=0, h=0, hide=[], at=S)
    P = layer("point"); se = shapely.boundary(sea()); T = shapely.STRtree(O); gu, hi = [], []   # lifeguard huts, facing the water
    for g in L.geo(lambda t: t.get("emergency") == "lifeguard" and t.get("building")):
        c = g.centroid; q = shapely.shortest_line(c, se).coords[1]; gu.append([round(c.x, 2), round(float(Z([c.x], [c.y])[0]) + .1, 2), round(-c.y, 2), round(math.atan2(q[0] - c.x, -(q[1] - c.y)), 3)]); hi += [int(i) for i in T.query(g, predicate="intersects") if O[i].area < 200]
    if gu: out["guards"] = dict(ring=[], x=gu[0][0], z=gu[0][2], g=0, h=0, hide=sorted(set(hi)), at=gu)
    k = next((i for i in range(len(P.t)) if P.t[i].get("man_made") == "crane" and "נמל" in P.t[i].get("name", "")), None)
    if k is not None: p = P.g[k]; out["crane"] = dict(ring=[], x=round(p.x, 2), z=round(-p.y, 2), g=2.6, h=0, hide=[])
    for n, w in SPOTS.items():
        for i in np.nonzero(P.id == w)[0]: p = P.g[i]; out[n] = dict(ring=[], x=round(p.x, 2), z=round(-p.y, 2), g=round(float(Z([p.x], [p.y])[0]) + .13, 2), h=0, hide=[])
    k = next((i for i in range(len(P.t)) if P.t[i].get("wikidata") == "Q6596651"), None)
    if k is not None: p = P.g[k]; out["rising"] = dict(ring=[], x=round(p.x, 2), z=round(-p.y, 2), g=round(float(Z([p.x], [p.y])[0]) + .13, 2), h=15, hide=[])
    import kerbs; K = np.concatenate([kerbs.paths(1.3), kerbs.curves()]); T = shapely.STRtree(K); poly = lambda q: shapely.make_valid(shapely.Polygon([(x, -z) for x, z in q])); cut = {}
    def clear(n, q):   # no corner of a landmark stands in a lane either
        p = poly(q); j = T.query(p, predicate="intersects"); r = shapely.union_all(K[j]) if len(j) else None; a = p.intersection(r).area if len(j) else 0
        if a < .05 or a > .05 * p.area: return q
        cut[n] = round(cut.get(n, 0) + a, 1); return ring(shapely.simplify(p.difference(r), .3))
    for n, o in out.items():
        if n == "cityhall" or not o.get("ring"): continue
        o["ring"] = clear(n, o["ring"]); o.update(r=[clear(n, q) for q in o["r"]]) if "r" in o else None
    if "cityhall" in out:   # Ben Gurion runs through under its deck: what stops a car there is the ground floor, the stairs, the pool and the columns, and those stand beside the lanes
        o = out["cityhall"]; b = [(min(p[0] for p in q), min(p[1] for p in q), max(p[0] for p in q), max(p[1] for p in q)) for q in o["r"]]; X0, X1, z0, z1, dz = min(b[0][0], b[1][0]), max(b[0][2], b[1][2]), b[0][1], b[0][3], b[1][3]; box = lambda a, e, c, f: [[a, e], [a, f], [c, f], [c, e]]; o["col"] = []
        for x in np.arange(X0 + 4, X1 - 2, 8.1):
            for z in np.arange(z1 + 4, dz - 1, 8.4):
                for m in (0, .8, -.8, 1.6, -1.6, 2.4, -2.4, 3.2, -3.2):
                    if z1 + 2 < z + m < dz - .6 and not len(T.query(shapely.Point(x, -z - m).buffer(.6), predicate="intersects")): o["col"].append([round(float(x), 2), round(float(z + m), 2)]); break
        o["wall"] = [box(X0 + 3, z0, X1 - 3, z1 + 1), box(*o["st"]), box(*b[2]), *[box(x - .42, z - .42, x + .42, z + .42) for x, z in o["col"]]]; print("city hall columns", len(o["col"]))
    print("landmarks cut back to the lanes, m2", cut)
    OUT.mkdir(parents=True, exist_ok=True); (OUT / "landmarks.json").write_text(json.dumps(out, separators=(",", ":"))); print({n: (len(v["ring"]), v["g"], v["h"], v["hide"]) for n, v in out.items()})

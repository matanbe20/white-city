"""Every building: outline, height, floors, year, style. Tel Aviv-Yafo from the municipal survey (local use), the rest from OpenStreetMap, gaps from Microsoft outlines.
-> work/buildings.npz (mesh soup sorted by building), work/buildings.json (attributes), work/props.npy (roof equipment)"""
import collections, concurrent.futures as cf, math, re, sys, time, zlib, mapbox_earcut as earcut, pyarrow.parquet as pq
from scipy.spatial import cKDTree
import shapely.affinity; from PIL import ImageColor; from osm import *; from roads import Dem, num; from muni_read import MUNI; import muni_read, ortho
STYLES = ["bauhaus", "eclectic", "block", "slab", "modern", "restower", "glass", "concrete", "civic", "industrial", "stone", "shed"]; ST = {k: i for i, k in enumerate(STYLES)}
PAR = dict(bauhaus=.9, eclectic=.7, block=.9, slab=1.0, modern=1.0, restower=1.1, glass=.8, concrete=1.0, civic=.9, industrial=.5, stone=.8, shed=.05)
USE = dict(apartments=1, residential=1, house=1, detached=1, terrace=1, semidetached_house=1, dormitory=1, office=2, commercial=2, government=2, retail=3, supermarket=3, kiosk=3, mall=3, hotel=2, industrial=4, warehouse=4, garage=4, garages=4, hangar=4, service=4, school=5, university=5, college=5, kindergarten=5, hospital=5, public=5, civic=5, synagogue=5, church=5, mosque=5, train_station=5, stadium=5, sports_hall=5, sports_centre=5, religious=5, museum=5)
LM = json.loads((Path(__file__).parent / "landmarks.json").read_text(encoding="utf8"))   # what is known about single buildings
OLD = shapely.Polygon([((x - OX), (y - OY)) for x, y in (to_m.transform(*q) for q in ((34.7490, 32.0520), (34.7520, 32.0575), (34.7575, 32.0580), (34.7605, 32.0545), (34.7575, 32.0490), (34.7510, 32.0480)))])   # Old Jaffa and its market quarter: stone houses
def style(o):
    if JLM: return jstyle(o)
    y, f, u, h = o["y"], o["fl"], o["use"], o["h"]
    if o["shed"]: return "shed"
    if o.get("hood") == "jaffa" and f <= 7 and h < 25: return "stone"   # everything on the hill was rebuilt in its own stone, whatever year the survey gives; on the slope heights count from the low side
    if u == 5: return "civic"
    if o.get("keep") in ("bauhaus", "eclectic") and h < 30: return o["keep"]   # the municipality's preservation list names the style
    q, old = o.get("hood"), y < 1950 or o["est"] & 1   # the survey gives 1948 or so to every house of the old quarters whose year nobody knows
    if (OLD.contains(o["c"]) or q == "jaffa") and old and f <= 4: return "stone"
    if q in ("tzedek", "kerem") and old and f <= (3 if q == "tzedek" else 2) and u != 4: return "eclectic"
    if u == 4 and f <= 4: return "industrial"
    if h > 45: return "glass" if u in (2, 3) else "restower"
    if u in (2, 3) and f >= 4: return "glass" if y >= 1996 or y >= 1990 and not o["est"] & 1 else "concrete"
    if y < 1928: return "eclectic"
    if y < 1949: return "bauhaus" if f <= 6 else "slab"
    if y < 1990: return "block" if f <= 5 else "slab"
    return "modern"
# old quarters by their mapped outlines, and when their houses went up (only used where no year is known nearby)
HOODS = {"Neve Tzedek": ("tzedek", 1905), "Kerem HaTeimanim": ("kerem", 1915), "Old Jaffa, Jaffa Port": ("jaffa", 1880), "Florentin": ("florentin", 1933), "Neve Sha'anan": ("shaanan", 1933), "The Old North - Southern part": ("north", 1937), "The Old North - Northern part": ("north", 1946), "Shapira": ("shapira", 1936)}
# Jerusalem: quarters of before 1948, by outline or by a circle round the mapped name: metres, year its houses are given where none is known
JHOODS = {"Nahlaot": (330, 1900), "Meah Shearim": (300, 1885), "Batei Ungarin": (120, 1891), "Beit Yisroel": (230, 1895), "HaBukharim": (300, 1905), "Zikhron Moshe": (220, 1908), "Geula": (260, 1928), "Kerem Avraham": (260, 1930), "Nahalat Shiva": (170, 1880), "Russian Compound": (230, 1864), "Morasha": (260, 1900), "Mamilla": (160, 1900), "Yemin Moshe": (230, 1893), "Talbiyeh": (380, 1930), "Rehavia": (430, 1934), "Shaarei Hesed": (170, 1910), "German Colony": (430, 1890), "Greek Colony": (300, 1910), "Baka": (560, 1928), "Old Katamon": (380, 1930), "Kiryat Shmuel": (260, 1934), "Abu Tor": (330, 1925), "Allenby Compound": (150, 1925), "Bab a-Zahara": (350, 1932), "Sheikh Jarrah": (380, 1925), "Wadi al-Joz": (250, 1935), "at-Tur": (260, 1930), "Ein Kerem": (480, 1880), "Moskoviya": (200, 1890), "Silwan": (300, 1925), "Mahane Israel": (130, 1868), "Mekor Haim": (260, 1930), "Beit HaKerem": (330, 1930), "Kiryat Moshe": (200, 1930)}
def jquarters(B):
    a, p = layer("area"), layer("point"); T = shapely.STRtree(np.array([o["c"] for o in B], object)); old = shapely.union_all([a.g[i] for i in np.nonzero(a.id == -5862586)[0]])
    for i in p.sel(lambda t: t.get("name:en") in JHOODS and t.get("place")):
        r, y = JHOODS[p.t[i]["name:en"]]
        for k in T.query(p.g[i], predicate="dwithin", distance=r): B[k]["hood"], B[k]["hy"] = "old", y
    for k in T.query(old, predicate="contains"): B[k]["hood"], B[k]["hy"] = "city", 1850
    print("houses in the Old City", sum(o.get("hood") == "city" for o in B), "in other old quarters", sum(o.get("hood") == "old" for o in B))
def jstyle(o):
    """everything in Jerusalem is faced with its stone by law since 1918 (src/facade.js gives it); this chooses the windows"""
    y, f, u, h = o["y"], o["fl"], o["use"], o["h"]
    if o["shed"]: return "shed"
    if o.get("hood") == "city" and h < 24: return "stone"
    if u == 5: return "stone" if y < 1948 and f <= 4 else "civic"
    if u == 4 and f <= 4 and y > 1948: return "industrial"
    if h > 45: return "glass" if u in (2, 3) else "restower"
    if u in (2, 3) and f >= 4: return "glass" if y >= 1996 else "concrete"
    if y < 1949: return "stone" if f <= 4 else "eclectic"
    if y < 1990: return "block" if f <= 5 else "slab"
    return "modern"
def quarters(B):
    if JLM: return jquarters(B)
    """name the old quarters, and take the style from the municipality's preservation list where it has one"""
    a = layer("area"); P = np.array([o["c"] for o in B], object); T = shapely.STRtree(P); n = 0
    for i in a.sel(lambda t: t.get("name:en") in HOODS and t.get("place")):
        for k in T.query(a.g[i], predicate="contains"): B[k]["hood"], B[k]["hy"] = HOODS[a.t[i]["name:en"]]
    if MUNI:
        for f in muni_read.features("preserved"):
            s = f["attributes"].get("t_hatraa") or ""; st = "bauhaus" if "בינלאומי" in s else "eclectic" if "אקלקטי" in s else None
            if not st or not (f.get("geometry") or {}).get("rings"): continue
            g = muni_read.poly(f["geometry"])
            for k in T.query(g, predicate="contains"):
                if B[k]["area"] > 40: B[k]["keep"] = st; n += 1
    print("houses in old quarters", sum("hood" in o for o in B), "styles from the preservation list", n)
def roofing(B):
    """tiled roofs, and the tone of flat ones: read from the aerial photo in the local build. Limits tried on 289 mapped roofs: 2 % of the flat ones pass for tiled. In the open build every second small house of Neve Tzedek gets tiles, about the share the photo shows; which ones is a guess."""
    R = ortho.roofs(np.array([o["g"] for o in B], object)); ok = np.isfinite(R[:, 0]); L = R[:, 1:].mean(1); n = 0
    for k, o in enumerate(B):
        low = o["h"] < 19 and "parts" not in o and not o["shed"] and o["area"] > 25
        if o["id"] in LM: continue
        if ok[k]:
            if R[k, 0] > .4 and low: o.setdefault("tile", "hipped"); n += 1; continue
            if np.isfinite(L[k]) and R[k, 0] < .15: r, g, b = R[k, 1:]; w = (r - b) / L[k]; o["tone"] = 1 + int(np.clip((L[k] - .34) / .06, 0, 4)) * 3 + (0 if w < .02 else 1 if w < .16 else 2)
        elif o.get("hood") == "tzedek" and low and o["fl"] <= 3 and o["area"] < 420 and o["st"] == "eclectic" and zlib.crc32(o["id"].encode()) % 2: o.setdefault("tile", "hipped"); n += 1
    print("tiled roofs", sum("tile" in o for o in B), "of them read from the photo or the quarter", n, "roof tones", sum("tone" in o for o in B), "photo brightness", np.nanpercentile(L, [5, 25, 50, 75, 95]).round(2) if ok.any() else "")
def f0(v, d=np.nan):
    try: return float(str(v).split(";")[0].replace("m", "").strip())
    except ValueError: return d
def atlas(B, a):
    """Jerusalem: heights the GlobalBuildingAtlas gives for buildings of the map, by their number there. It reads too low; bent to 688 buildings whose height or floors are mapped"""
    if not JLM: return
    H = json.loads((RAW / "gba_osm.json").read_text()); n = 0
    for o in B:
        if o["osm"] < 0 or o["h"] > 0: continue
        k = a.id[o["osm"]]; v = H.get(f"{k}ISR", H.get(f"{k}PSE"))
        if v: o["h"] = float(np.interp(v, [1, 2, 4, 6.5, 10, 15, 24, 45, 90], [2.7, 3.4, 6.2, 9.2, 13.6, 20, 34, 60, 110])); o["est"] |= 2; n += 1
    print("heights from the atlas", n)
def gather(dem):
    a = layer("area"); C = cities(); B = []; bi = a.sel(lambda t: t.get("building", "no") not in ("no", "roof", "demolished", "construction") and num(t.get("layer")) >= 0 and t.get("location") != "underground"); pi = a.sel(lambda t: t.get("building:part", "no") not in ("no",) and f0(t.get("height", num(t.get("building:levels")) * 3.4 or np.nan)) > 2)
    G = a.g[bi]; keep = shapely.area(G) > 9; bi, G = bi[keep], G[keep]
    def new(g, **k): return dict(g=g, c=shapely.centroid(g), id="", h=0., fl=0., y=0, use=0, shed=0, pil=0, est=0, name="", t={}, **{**dict(lo=np.nan), **k}) if False else {**dict(g=g, c=shapely.centroid(g), id="", h=0., fl=0., y=0, use=0, shed=0, pil=0, est=0, name="", lo=np.nan, muni=0, osm=-1, hh=0.), **k}
    used = np.zeros(len(G), bool); kept = {}
    if MUNI:
        mg, MA = muni_read.buildings(); kind = np.array([m["t_sug_mivne"] or "" for m in MA]); ok = (shapely.area(mg) > 9) & (kind != "תחנת אוטובוס"); mg, MA = mg[ok], [m for m, k in zip(MA, ok) if k]; T = shapely.STRtree(mg); p, q = T.query(G, predicate="intersects"); s = shapely.area(shapely.intersection(G[p], mg[q])); own = np.bincount(p, s, len(G)) / shapely.area(G); used = own > .25; best = {}
        for x, y, z in zip(p, q, s):
            if z > .5 * shapely.area(mg[y]) and z > best.get(y, (0, 0))[1]: best[y] = (x, z)
        moved = gone = 0
        for i, (g, m) in enumerate(zip(mg, MA)):
            k = m["t_sug_mivne"] or ""; dm, y0 = f0(m["dsm_mean"]), num(m["year"])
            flat = f0(m["dsm_max"]) < 1.5 and dm < .8 and i not in best and y0 < 2015 and (not f0(m["gova_simplex_2019"], 0) > 2.2 or g.area > 1000)   # nothing rises above the ground here: car parks below squares, demolished sheds, even Andromeda's rock
            h, lo, dx, fl = f0(m["gova_simplex_2019"]), f0(m["min_height"]), f0(m["dsm_max"]), num(m["ms_komot"]); o = new(g, id=f"m{m['id_binyan']}", muni=1, lo=lo, fl=fl, y=int(num(m["year"])), shed=int(k == "מבנה ארעי"), use=5 if k == "מבנה ציבור" else 0, name=(m["shem_mivne"] or "").strip(), pil=int((m["t_amudim"] or "") in ("כן", "קיימת קומה מפולשת")))
            if not 1700 < o["y"] < 2030: o["y"] = 0
            o["h"] = h if np.isfinite(h) and h > 1.8 else f0(m["gova_mpi_2009"], 0) or 0
            if o["h"] < 2.2 and np.isfinite(dx) and dx > 2.2: o["h"] = dx
            if np.isfinite(lo) and lo > -3 and o["h"] > 2.2 and abs(up := lo - float(dem([o["c"].x], [o["c"].y])[0])) > 4 and o["h"] + up > 4 and np.isfinite(dx) and .75 * (o["h"] + up) < dx < 1.3 * (o["h"] + up) and abs(o["h"] + up - dx) < abs(o["h"] - dx) - 1: o["h"] += up; moved += 1   # measured from a podium's roof, or from the bottom of a ramp: count from the street
            if (mn := f0(m["dsm_mean"], 0)) > max(1.25 * o["h"] + 3, 8) and not mn > dx + 1: o["h"] = max(mn, dx if np.isfinite(dx) else 0)   # the recorded height is lower than the average of its own roof
            if i in best: o["osm"] = int(bi[best[i][0]])
            o["gone"] = flat; gone += flat; B.append(o)   # taken out below: until then B and MA must keep the same order
        # the survey gives a plot the height of its tallest part. Its mean height tells how much of it is that tall: the rest is a podium of the recorded floors
        mh = np.array([o["h"] for o in B]); mm = np.array([f0(m["dsm_mean"], 0) for m in MA]); ma = shapely.area(mg); p, q = T.query(mg, predicate="dwithin", distance=3); w = p != q; p, q = p[w], q[w]; s = shapely.area(shapely.intersection(mg[p], mg[q])); split = low = 0
        for i, (o, m) in enumerate(zip(B, MA)):
            h, mean, fl = o["h"], mm[i], num(m["ms_komot"])
            if not (h > 22 and 0 < mean < (.6 if ma[i] > 400 else .5) * h): continue   # on a small plot the sloping edges of the survey pull the mean down
            k = p == i; Q, S = q[k], s[k]; tall = (mm[Q] > .5 * h) & (ma[Q] < ma[i] * 1.5); cov = S[tall].sum(); rest = (mean * ma[i] - (mm[Q] * S)[tall].sum()) / max(ma[i] - cov, 1); real = fl >= 1 and fl * 5.5 < h
            b = rest if tall.any() and 3.5 < rest < .5 * h else min(max(fl * 4.2, 4.5), .5 * h) if real else min(9, .3 * h); frac = (mean - b) / (h - b) - cov / ma[i]
            if not tall.any() and frac > .1 and frac * ma[i] > 120: o["mid"] = (b, frac); o["est"] |= 16; split += 1
            else: o["h0"] = h; o["h"] = b; o["fl"] = fl if real and 2.6 < b / fl < 6.5 else max(1, round(b / 4)); o["est"] |= 2; o["pod"] = 1; low += 1
        print("heights counted from the street", moved, "outlines without a building above ground", gone)
        assert len(B) == len(MA); print("plots split into podium and tower", split, "plots that are only a podium", low); B = [o for o in B if not o.pop("gone")]
    if muni_read.RG:   # Ramat Gan's own survey: true outlines, floors, years. The map keeps what it knows better: towers with a height or 3D parts
        rg, RA = muni_read.ramat_gan(); T = shapely.STRtree(rg); PB = shapely.STRtree(pt := shapely.point_on_surface(a.g[pi])); tall = np.array([f0(a.t[k].get("height")) > 0 and f0(a.t[k].get("height")) > 25 or num(a.t[k].get("building:levels")) > 13 for k in bi]); tp = np.array([f0(a.t[k].get("height"), num(a.t[k].get("building:levels")) * 3.4) > 25 for k in pi]); x, y = PB.query(G, predicate="contains"); tall[x[tp[y]]] = True
        p, q = T.query(G, predicate="intersects"); s = shapely.area(shapely.intersection(G[p], rg[q])); cov = np.bincount(p, s, len(G)) / shapely.area(G); m = tall[p]; own = np.bincount(q[m], s[m], len(rg)) > .5 * shapely.area(rg); best = {}; extra = {}
        for x, y, z in zip(p, q, s):
            if tall[x]:
                if z > .4 * shapely.area(rg[y]) and z > extra.get(x, (0, 0))[1]: extra[x] = (y, z)
            elif z > .5 * shapely.area(rg[y]) and z > best.get(y, (0, 0))[1]: best[y] = (x, z)
        n0 = len(B)
        for i, (g, m) in enumerate(zip(rg, RA)):
            if own[i]: continue
            fl = m["fl"]; B.append(new(g, id=m["id"], rg=m, fl=fl, h=fl * 3.2 + (1.5 if fl > 1 else .6) if fl else 0., y=m["y"], use=m["use"], name=m["name"], addr=m["addr"], tname=["", ""], biz=m["biz"], est=0 if not fl else 2, osm=int(bi[best[i][0]]) if i in best else -1))
        for x, (y, z) in extra.items(): kept[int(bi[x])] = RA[y]
        used |= (cov > .25) & ~tall; print("Ramat Gan's survey", len(B) - n0, "towers kept from the map", int((tall & (cov > .25)).sum()), "map outlines replaced", int(((cov > .25) & ~tall).sum()))
    for i in np.nonzero(~used)[0]: B.append(new(G[i], id=("r" if a.id[bi[i]] < 0 else "w") + str(abs(a.id[bi[i]])), osm=int(bi[i])))
    for o in B:
        if o["osm"] < 0: continue
        if k := kept.get(o["osm"]): o["y"] = o["y"] or k["y"]; o["biz"] = k["biz"]
        t = a.t[o["osm"]]; b = t.get("building"); o["use"] = o["use"] or USE.get(b, 0) or (2 if t.get("office") else 3 if t.get("shop") else 5 if t.get("amenity") in ("school", "place_of_worship", "hospital", "university", "community_centre", "townhall") else 0); o["name"] = t.get("name", "") or o["name"]; o["tname"] = [t.get("name:en", ""), t.get("name:he", "")]; o["addr"] = [t.get("addr:street", ""), t.get("addr:housenumber", "")] if t.get("addr:housenumber") or "addr" not in o else o["addr"]
        o["y"] = o["y"] or (int(num(t.get("start_date", "0")[:4])) if t.get("start_date") else 0); th, tl = f0(t.get("height")), num(t.get("building:levels")); th = th if th > 2 else np.nan
        if o["muni"]:     # finished after the 2019 survey: the map knows better
            if np.isfinite(th) and th > max(o["h"] * 1.3 + 6, 25) or (o["h"] < 2 and tl): o["h"] = th if np.isfinite(th) else tl * 3.2 + 1.5; o["fl"] = tl or round(o["h"] / 3.5); o["est"] |= 2
        elif o.get("rg"):   # the city counts the floors, the map may have measured them
            if o["rg"]["sure"]: o["h"], o["est"] = (th, 0) if np.isfinite(th) and 2.6 < th / o["fl"] < 5 else (o["h"], 2)
            elif tl or np.isfinite(th): o["fl"], o["h"] = tl, th if np.isfinite(th) else tl * 3.2 + (1.5 if tl > 1 else .6); o["est"] = 0 if np.isfinite(th) else 2
        else: o["fl"], o["h"] = tl, th if np.isfinite(th) else tl * 3.2 + (1.5 if tl > 1 else .6) if tl else 0; o["est"] |= 0 if np.isfinite(th) else 2
        o["shed"] = o["shed"] or int(b in ("shed", "greenhouse", "tent", "carport", "container", "cabin"))
    atlas(B, a)
    # a building mapped as its base, with the tower above it as a part of its own: the tower gives height, floors, colour and material
    PX = a.g[pi]; PQ = shapely.STRtree(PX); own = {o["osm"] for o in B}; grown = 0
    for o in B:
        if o["muni"] or o["osm"] < 0 or o["g"].area < 60: continue
        near = o["g"].buffer(2); L = []
        for i in PQ.query(near, predicate="intersects"):
            if (pi[i] != o["osm"] and pi[i] in own) or shapely.area(shapely.intersection(PX[i], near)) < .75 * PX[i].area or PX[i].area < 40: continue
            t = a.t[pi[i]]; lv = num(t.get("building:levels")); h = f0(t.get("height")); L.append((h if h > 0 else lv * 3.4, lv, h > 0, t, PX[i].area))
        if not L: continue
        top = max(l[0] for l in L); big = max(L, key=lambda l: l[4] * l[0]); T0 = a.t[o["osm"]]
        if top > o["h"] * 1.15 + 3: o["h"], o["fl"] = top, max(l[1] for l in L if l[0] > .8 * top) or round(top / 3.5); o["est"] = o["est"] & ~2 | (0 if any(l[2] for l in L if l[0] == top) else 2); grown += 1
        o["look"] = {k: big[3][k] for k in ("building:colour", "building:material") if k in big[3] and k not in T0}
    print("buildings that got the height of their mapped tower", grown)
    # published heights (Wikidata, CC0) for buildings whose height nobody measured
    W, seen = {}, 0; cl = lambda n: re.sub(r"[^a-z0-9\u05d0-\u05ea]+", " ", re.sub(r"\(.*?\)|building|hotel", " ", (n or "").lower())).strip()
    for b in json.loads((RAW / "wikidata_heights.json").read_text(encoding="utf8"))["results"]["bindings"] if (RAW / "wikidata_heights.json").exists() else []:
        v = lambda k: b.get(k, {}).get("value", ""); h, fl = f0(v("h") or None), num(v("f")); q = v("i").rsplit("/", 1)[1]
        if not np.isfinite(h) and fl >= 9: h = fl * 3.5
        if not 30 < h < 300 or fl and not 2.4 < h / fl < 7: continue
        for k in (q, cl(v("iLabel")), cl(v("he"))):
            if len(k) > 5: W[k] = (h, fl)
    for o in B:
        if o["osm"] < 0: continue
        t = a.t[o["osm"]]; m = next((W[k] for k in (t.get("wikidata", ""), cl(t.get("name:en")), cl(t.get("name:he")), cl(t.get("name"))) if k in W), None)
        if m and not o.get("pod") and o["g"].area > 250 and (o["h"] == 0 or (m[0] > 1.3 * o["h"] and m[0] > 60 if o["muni"] else o["est"] & 2)): o["h"], o["fl"], seen = m[0], m[1] or round(m[0] / 3.6), seen + 1; o["est"] = o["est"] & ~2 | 32; o.pop("mid", 0)
    print("published heights used", seen)
    # Microsoft outlines where neither source has a building
    t = pq.read_table(RAW / "gba.parquet"); g = shapely.make_valid(shapely.transform(shapely.from_wkb(np.array(t["wkb"].to_pylist(), object)), lambda c: c - (OX, OY))); X = np.array([o["g"] for o in B], object); T = shapely.STRtree(X); hit = np.unique(T.query(g, predicate="intersects")[0]); free = np.ones(len(g), bool); free[hit] = False; free &= shapely.area(g) > 45
    if MUNI: ta = C[HOME]; shapely.prepare(ta); free &= ~shapely.contains(ta, shapely.centroid(g))
    # found by a machine in aerial photos: some "houses" are paving, awnings or playing fields. What the map calls open ground stays open; plazas and playgrounds only in Tel Aviv-Yafo, where the map has every house
    ta = C[HOME]; shapely.prepare(ta); intown = shapely.contains(ta, shapely.centroid(g)); s = np.zeros((2, len(g)))
    for n, f in enumerate((lambda t: t.get("place") == "square" or t.get("paved") == "square" or t.get("leisure") in ("pitch", "track") or t.get("natural") in ("beach", "water", "sand"), lambda t: t.get("highway") in ("pedestrian", "footway") or t.get("leisure") == "playground" or "square" in (t.get("place"), t.get("paved")))):
        Q = np.array(a.geo(lambda t: f(t) and not t.get("building")), object); i, j = shapely.STRtree(Q).query(g, predicate="intersects"); np.maximum.at(s[n], i, shapely.area(shapely.intersection(g[i], Q[j])) / np.maximum(shapely.area(g[i]), 1e-6))
    no = (s[0] > .5) | (intown & (s[1] > .3)); print("machine-found outlines on open ground dropped", (no & free).sum(), "of", free.sum()); free &= ~no
    # a building site or a parked train in the middle of a street is no house either
    W = layer("line"); W = np.array([W.g[k] for k in W.sel(lambda t: (t.get("highway", "").replace("_link", "") in ("motorway", "trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "living_street") or t.get("railway") in ("rail", "light_rail", "tram")) and t.get("tunnel", "no") == "no" and t.get("covered", "no") == "no" and t.get("bridge", "no") == "no" and not str(t.get("layer", "0")).startswith("-"))], object)
    i, j = shapely.STRtree(W).query(g, predicate="intersects"); s = np.zeros(len(g)); np.add.at(s, i, shapely.length(shapely.intersection(g[i], W[j]))); no = s > 4; print("machine-found outlines across a street or railway dropped", (no & free).sum()); free &= ~no
    ids = t["id"].to_pylist(); n0 = len(B); B += [new(max(polys(g[i]), key=lambda p: p.area), id=ids[i].replace("msIsrael_", "ms").replace("msWestBank_", "msw")) for i in np.nonzero(free)[0]]; print("municipal", sum(o["muni"] for o in B), "osm", sum(1 for o in B if o["id"][0] in "rw"), "microsoft", len(B) - n0, flush=True)
    c = np.array([(o["c"].x, o["c"].y) for o in B]); area = np.array([o["g"].area for o in B]); P = shapely.points(c); city = np.full(len(B), "", object)
    for n, z in C.items(): shapely.prepare(z); city[shapely.contains(z, P)] = n
    for o, n, z in zip(B, city, area): o["city"], o["area"] = n, z
    # heights nobody recorded: weighted median of the nearest recorded buildings of similar size
    H = np.array([o["h"] for o in B]); know = (H > 2.2) & (H < 45); shed = np.array([o["shed"] for o in B], bool); K = np.nonzero(know & ~shed)[0]; tree = cKDTree(c[K])
    def guess(I, skip=False):
        d, q = tree.query(c[I], 24); out = np.zeros(len(I))
        for n, i in enumerate(I):
            j = K[q[n]]; w = 1 / (30 + d[n]) * np.exp(-np.log(area[j] / area[i]) ** 2 / .5) * (j != i if skip else 1); s = np.argsort(H[j]); cw = np.cumsum(w[s]); out[n] = H[j][s][np.searchsorted(cw, cw[-1] / 2)] if cw[-1] > 1e-9 else 6
        return np.where(area[I] < 45, np.minimum(out, 4), out)
    for n in CITY.values():
        I = np.array([i for i in K if city[i] == n and area[i] > 80]); I = I[np.linspace(0, len(I) - 1, min(len(I), 3000)).astype(int)]; e = guess(I, True) - H[I]; print(f"height guess tested on {n}: {len(I)} known buildings, median error {np.median(abs(e)):.1f} m, 90 % within {np.percentile(abs(e), 90):.1f} m, bias {e.mean():.1f}", flush=True)
    I = np.nonzero(H <= 2.2)[0]; E = guess(I)
    for i, h in zip(I, E): B[i]["h"] = 3.0 if B[i]["shed"] else float(h); B[i]["est"] |= 4
    sand = shapely.union_all(layer("area").geo(lambda t: t.get("natural") in ("beach", "sand"))); shapely.prepare(sand); low = [i for i in I if shapely.contains(sand, B[i]["c"])]   # a house on the beach that nobody measured is a kiosk or a cafe, not as tall as the hotels behind it
    for i in low: B[i]["h"], B[i]["fl"] = 3.8, 1
    print("unmeasured houses on the beach made one storey", len(low))
    Y = np.array([o["y"] for o in B]); K = np.nonzero(Y > 0)[0]; yt = cKDTree(c[K]); d, q = yt.query(c, 7); my = np.median(Y[K][q], 1); us = [o["use"] for o in B]
    sh = layer("point"); si = sh.sel(lambda t: t.get("shop") not in (None, "vacant") or t.get("amenity") in ("cafe", "restaurant", "bar", "fast_food", "pub", "bank", "pharmacy", "ice_cream")); G = np.array([o["g"] for o in B], object); ii = shapely.STRtree(G).query_nearest(sh.g[si], max_distance=5); shop = np.zeros(len(B), int); np.add.at(shop, ii[1], 1)
    quarters(B)
    lz = shapely.STRtree(lu := a.g[(lk := a.sel(lambda t: t.get("landuse") in ("industrial", "commercial", "retail")))]); lt = [a.t[k]["landuse"] for k in lk]; z = {}
    for x, y in zip(*lz.query(P, predicate="within")): z[x] = lt[y]
    park = {x for x, y in zip(*lz.query(P, predicate="within")) if a.t[lk[y]].get("name") == "אזור התעשייה הרצליה פיתוח"}
    for i, o in enumerate(B):
        o["ang"] = 0.; o["shop"] = int(shop[i] > 0 or o.pop("biz", 0) > 0); o.pop("rg", 0); fl = o["fl"]; k = o["h"] / fl if fl else 0
        if not 2.6 <= k <= (4.8 if o["h"] > 60 else 6.5) or o["area"] < 30: o["fl"] = max(1, round((o["h"] - (2.5 if o["h"] > 9 else .4)) / (3.75 if o["h"] > 60 else 3.15))); o["est"] |= 8 if fl else 0   # towers: storeys of 3.75 m, halls and plant floors included
        if not o["y"] and "hy" in o and d[i, 2] >= 160 and o["fl"] <= 5: o["y"] = o["hy"]; o["est"] |= 1
        if not o["y"]: o["y"] = (int(my[i]) if o["fl"] < 9 else 1998) if d[i, 2] < 160 else 1967 if o["fl"] <= 5 else 1980 if o["fl"] <= 9 else 2006; o["est"] |= 1   # far from any known year: most walk-ups went up in the 1950s to 70s
        if i in park and o["est"] & 1 and o["area"] > 250 and o["fl"] >= 3 and o["use"] in (0, 2, 4): o["use"] = 2; o["y"] = 1988 + int(abs(math.sin(o["c"].x * 12.9898 + o["c"].y * 78.233)) * 43758.5) % 26   # the high-tech district of Herzliya was built over since the 1990s; nobody mapped which house when
        if not o["use"] and z.get(i) and o["area"] > 250: o["use"] = {"industrial": 4 if o["fl"] < 6 else 2, "commercial": 2, "retail": 3}[z[i]]
        if not o["use"] and not o["shed"] and o["area"] > 60: o["use"] = 1
        o["st"] = style(o); t = {**a.t[o["osm"]], **o.pop("look", {})} if o["osm"] >= 0 else {}; o["rgb"] = 0; mt = t.get("building:material", "")
        if mt in ("glass", "mirror") and o["h"] > 14: o["st"] = "glass"
        if c := t.get("building:colour"):
            try: o["rgb"] = 1 + sum((v >> 3) << s for v, s in zip(ImageColor.getrgb(c.strip()), (10, 5, 0)))
            except ValueError: pass
            else:
                if o["h"] > 40 and ((o["rgb"] - 1) & 31) > ((o["rgb"] - 1) >> 10) + 4: o["st"], o["rgb"] = "glass", 0   # a tower mapped as blue is a tower of glass
        if k := LM.get(o["id"]):   # colour as "#rrggbb", and a complex that the survey has as one block split into its mapped wings
            o.update({a: b for a, b in k.items() if a not in ("rgb", "wings")})
            if "rgb" in k: o["rgb"] = 1 + sum((v >> 3) << s for v, s in zip(ImageColor.getrgb(k["rgb"]), (10, 5, 0)))
            if "wings" in k: o["parts"] = [(a.g[i], 0, h, None, 0) for w, h in k["wings"].items() for i in np.nonzero(a.id == int(w))[0][:1]]
        if t.get("roof:shape") in ("hipped", "gabled", "half-hipped", "gambrel", "mansard", "pyramidal") and o["h"] < 22 and "parts" not in o: o["tile"] = "gabled" if t["roof:shape"] in ("gabled", "gambrel") else "hipped"
    roofing(B)
    # mapped 3D parts for the tall ones
    # a whole plot that carries the height of a tower which stands on it as a building of its own is only that tower's base
    BG = np.array([o["g"] for o in B], object); BT = shapely.STRtree(BG); BA = shapely.area(BG); BH = np.array([o["h"] for o in B]); plots = 0
    inside = lambda g, k, h: any(j != k and BA[j] < .7 * BA[k] and BH[j] > .75 * h and shapely.intersection(BG[j], g).area > .6 * min(BA[j], g.area) for j in BT.query(g, predicate="intersects"))
    for k, o in enumerate(B):
        if o["h"] > 45 and o["area"] > 3000 and o["est"] & 34 and inside(o["g"], k, o["h"]): o["h"] = min(o["h"], max(11., 4. * min(o["fl"], 4))); o["fl"] = min(o["fl"], 4) or 3; o["est"] = (o["est"] | 2) & ~32; o.pop("mid", 0); o.pop("h0", 0); plots += 1
    print("plots lowered to the base of their towers", plots)
    PG = a.g[pi]; PT = [a.t[k] for k in pi]; T = shapely.STRtree(PG); used = 0; own = {o["osm"] for o in B if not o["muni"]}   # pieces that are also buildings of their own already stand
    OI = [i for i in bi if f0(a.t[i].get("height"), 0) > 30 or num(a.t[i].get("building:levels")) > 8]; OG = a.g[OI]; OT = shapely.STRtree(OG); bodies = placed = 0
    def body(o):   # mapped outlines of towers that stand on this plot, as (outline, height, tags)
        near = o["g"].buffer(2); R = []
        for i in OT.query(near, predicate="intersects"):
            t = a.t[OI[i]]; g = OG[i]
            if OI[i] not in own and shapely.intersection(g, near).area > .85 * g.area and g.area > 120: h = f0(t.get("height"), 0); R.append((g, h if h > 0 else num(t.get("building:levels")) * 3.5, t))
        return sorted(R, key=lambda r: (-round(r[1] / 12), -r[0].area))
    def dress(o, t):   # what the map says of the tower holds for the whole
        if t.get("building:material") in ("glass", "mirror"): o["st"], o["rgb"] = "glass", 0
        if t.get("name") and not o.get("name"): o["name"], o["tname"] = t["name"], [t.get("name:en", ""), t.get("name:he", "")]
    def hangs(L):   # pieces high up with nothing below or beside them
        return [k for k, p in enumerate(L) if p[1] > 14 and not any(j != k and q[1] < p[1] - 1 and q[2] > p[1] - 2 and q[0].distance(p[0]) < .5 for j, q in enumerate(L))]
    for ko, o in enumerate(B):
        H0 = o.get("h0", o["h"])   # a podium takes mapped parts only when they reach its tower
        if H0 < 18 and not (o["osm"] >= 0 and "building:part" in str(o.get("t"))) or o["area"] < 60: continue
        near = o["g"].buffer(2); idx = [i for i in T.query(near, predicate="intersects") if shapely.intersection(PG[i], near).area > .75 * PG[i].area and (pi[i] == o["osm"] or pi[i] not in own)]
        idx = [i for i in idx if not inside(PG[i], ko, f0(PT[i].get("height"), num(PT[i].get("building:levels")) * 3.4) if f0(PT[i].get("height")) > 0 else num(PT[i].get("building:levels")) * 3.4) or f0(PT[i].get("height"), 0) < 45]
        if not idx: continue
        L = []
        for i in idx:
            t = PT[i]; lv, ml = num(t.get("building:levels")), num(t.get("building:min_level")); h = f0(t.get("height")); h = h if h > 0 else lv * 3.4; m = f0(t.get("min_height"), ml * 3.4); L.append((PG[i], m, h, t.get("roof:shape") if t.get("roof:shape") in ("pyramidal", "skillion") and f0(t.get("roof:height"), 0) > 0 else None, f0(t.get("roof:height"), 0)))
        if hangs(L):
            for g, h, t in body(o)[:1]:
                r = g.difference(shapely.union_all([l[0] for l in L if l[1] < 1] or [shapely.Point()]).buffer(.05)).buffer(-.3).buffer(.3)
                if r.area > 40: L.append((r, 0, h, None, 0)); dress(o, t); bodies += 1
            for k in hangs(L): L[k] = (L[k][0], 0, *L[k][2:])   # no body mapped either: it stands on the ground
        top = max(l[2] for l in L)
        if not (.75 * H0 < top < 1.35 * H0 or (top > H0 and o["est"] & 6) or not o["muni"] and any(abs(l[1] - H0) < 1.5 and l[2] > H0 + 3 for l in L)): continue   # the outline is only the lowest piece: the next one starts on its roof
        if o["muni"] and (not o["est"] & 2 or "h0" in o): o["h"] = H0; k = H0 / top; L = [(g, m * k, h * k, s, r * k) for g, m, h, s, r in L]
        else: o["h"] = top
        low = shapely.union_all([l[0] for l in L if l[1] < 1]); rest = o["g"].difference(low.buffer(.5)).buffer(-.5).buffer(.5); pod = min([l[2] for l in L if l[1] < 1 and l[2] > 6] + [12.] if low.area > .1 * o["area"] else [l[1] for l in L])   # parts that start in the air stand on the rest
        if rest.area > 25: L.append((rest, 0, pod if len(L) > 1 or rest.area > .3 * o["area"] else o["h"], None, 0))
        o["parts"] = L; used += 1
        if o["h"] > 24 and o["h"] / max(o["fl"], 1) > 4.8: o["fl"] = round(o["h"] / 3.6); o["est"] |= 8   # the city counted the floors of the podium only
    for o in B:   # a tower of the surveyed share of the plot, on its podium
        if "mid" not in o or "parts" in o: continue
        b, k = o["mid"]; g = o["g"]; F = [r for r in body(o) if .12 * g.area < r[0].area < .9 * g.area and r[1] > .6 * o["h"]]
        if F: o["parts"] = [(g, 0, b, None, 0)] + [(shapely.intersection(r[0], g.buffer(1)), b - .1, o["h"] if n == 0 else min(o["h"], r[1]), None, 0) for n, r in enumerate(F[:3])]; o["est"] &= ~16; dress(o, F[0][2]); placed += 1; continue
        q = shapely.simplify(g.buffer(-1).buffer(1), 1); q = q if q.area > .5 * g.area else g; f = math.sqrt(min(k * 1.05, .95) * g.area / q.area); q = polys(shapely.affinity.scale(q, f, f, origin="centroid").intersection(g))
        if q: o["parts"] = [(g, 0, b, None, 0), (max(q, key=lambda p: p.area), b - .1, o["h"], None, 0)]
    print("buildings with mapped 3D parts", used, "given the body their pieces hung on", bodies, "towers put where the map has them", placed, flush=True); return B
# ---------- geometry ----------
def tri(r): return earcut.triangulate_float64(r, np.array([len(r)], np.uint32)).reshape(-1, 3).astype("i8")
def rings(p): return [np.asarray(p.exterior.coords)[:-1, :2]] + [np.asarray(r.coords)[:-1, :2] for r in p.interiors]
def extrude(g, y0, y1, under=False, simp=.15):
    out = []
    for p in polys(g):
        q = shapely.simplify(p, simp); q = q if q.is_valid and q.geom_type == "Polygon" and not q.is_empty else p; q = shapely.geometry.polygon.orient(q, 1.0); R = rings(q); v = np.concatenate(R); t = earcut.triangulate_float64(v, np.cumsum([len(r) for r in R]).astype(np.uint32)).reshape(-1, 3).astype("i8")
        out.append((np.column_stack([v, np.full(len(v), y1)]), np.array([0, 0, 1.]), t))
        if under: out.append((np.column_stack([v, np.full(len(v), y0)]), np.array([0, 0, -1.]), t))
        for r in R:
            for a, b in zip(r, np.roll(r, -1, 0)):
                d = b - a; L = math.hypot(*d)
                if L > .05: out.append((np.array([[*a, y0], [*b, y0], [*b, y1], [*a, y1]]), np.array([d[1] / L, -d[0] / L, 0]), np.array([[0, 1, 2], [0, 2, 3]])))
    return out
def pyramid(g, y0, y1, rh):
    out = [f for f in extrude(g, y0, y1 - rh) if f[1][2] < .5]
    for p in polys(g):
        r = np.asarray(shapely.geometry.polygon.orient(p, 1.0).exterior.coords)[:-1, :2]; c = r.mean(0)
        for a, b in zip(r, np.roll(r, -1, 0)):
            q = np.array([[*a, y1 - rh], [*b, y1 - rh], [*c, y1]]); n = np.cross(q[1] - q[0], q[2] - q[0]); l = np.linalg.norm(n)
            if l > .01 and n[2] > 0: out.append((q, n / l, np.array([[0, 1, 2]])))
    return out
def tiled(g, y0, eaves, kind):
    """walls and a tiled roof over the outline: slopes of the enclosing rectangle, cut to the building, with a small overhang"""
    out = []; r = np.asarray(shapely.minimum_rotated_rectangle(g).exterior.coords)[:4, :2]; e = r[1] - r[0], r[2] - r[1]; L, W = math.hypot(*e[0]), math.hypot(*e[1])
    if L < W: r = np.roll(r, -1, 0); e = r[1] - r[0], r[2] - r[1]; L, W = W, L
    u, v = e[0] / L, e[1] / W; c = r.mean(0); s = .55; a, b = L / 2, W / 2; h = b * s; m = a - b if kind == "hipped" else a; P = lambda x, y: c + u * x + v * y; big = 1.4
    for q, n in (([(-a * big, -b * big), (a * big, -b * big), (m, 0), (-m, 0)], -v), ([(a * big, b * big), (-a * big, b * big), (-m, 0), (m, 0)], v)) + (() if kind != "hipped" else (([(a * big, -b * big), (a * big, b * big), (m, 0)], u), ([(-a * big, b * big), (-a * big, -b * big), (-m, 0)], -u))):
        if kind == "hipped": q = [(m + (abs(x) - m) * 1 if x > 0 else -(m + (abs(x) - m) * 1), y) if y == 0 else (math.copysign(m + b * big, x), y) for x, y in q]   # hips at 45 degrees
        f = shapely.make_valid(shapely.Polygon([P(x, y) for x, y in q])); N = np.array([n[0] * s, n[1] * s, 1.]); N /= np.linalg.norm(N)
        for p in polys(shapely.intersection(f, g.buffer(.45, join_style="mitre"))):
            if p.area < .3: continue
            p = shapely.geometry.polygon.orient(p, 1.0); R = rings(p); w = np.concatenate(R); d = b - (w - c) @ n if n is v or n is not u and abs(n @ v) > .5 else a - (w - c) @ n; out.append((np.column_stack([w, eaves + d * s]), N, earcut.triangulate_float64(w, np.cumsum([len(x) for x in R]).astype(np.uint32)).reshape(-1, 3).astype("i8")))
    walls = [f for f in extrude(g, y0, eaves + .02) if f[1][2] < .5]
    if kind == "gabled":   # the triangle of wall under the ridge
        for k in (1, -1):
            q = np.array([[*P(k * a, -k * b), eaves], [*P(k * a, k * b), eaves], [*P(k * a, 0), eaves + h]]); walls.append((q, np.array([*(u * k), 0.]), np.array([[0, 1, 2]])))
    return walls + out, h
def domes(g, o, z, rng):
    """the low plastered domes on the houses of the Old City: over each vaulted room one. Rooms are not mapped: a grid of about 5 m along the house, two in three of them domed"""
    out = []; u = np.array([math.cos(o["ang"]), math.sin(o["ang"])]); v = np.array([-u[1], u[0]]); K = 10
    for p in polys(g):
        if p.area < 16 or p.area > 2500: continue
        c = shapely.get_coordinates(p); a, b = c @ u, c @ v; L, W = np.ptp(a), np.ptp(b); n, m = max(1, round(L / 5.3)), max(1, round(W / 5.3)); free = p.buffer(-.35)
        for i in range(n):
            for j in range(m):
                q = u * (a.min() + (i + .5) * L / n) + v * (b.min() + (j + .5) * W / m); r = min(L / n, W / m, 6.4) * rng.uniform(.36, .43)
                if rng.random() > .66 or r < 1.05 or not free.contains(shapely.Point(q).buffer(r)): continue
                h = r * rng.uniform(.5, .72); P, N, I = [], [], []
                for y, s in ((-.1, 1.), (.42, .9), (.8, .6)):
                    for k in range(K): t = 2 * math.pi * k / K; d = np.array([math.cos(t), math.sin(t)]); P.append([*(q + d * r * s), z + .12 + h * y]); w = np.array([*(d * s / r), max(y, .05) / h]); N.append(w / np.linalg.norm(w))
                P.append([*q, z + .12 + h]); N.append([0, 0, 1.])
                for l in range(2):
                    for k in range(K): e = l * K + k; f = l * K + (k + 1) % K; I += [[e, f, f + K], [e, f + K, e + K]]
                I += [[2 * K + k, 2 * K + (k + 1) % K, 3 * K] for k in range(K)]; out.append((np.array(P), np.array(N), np.array(I)))
    return out
def boxat(x, y, w, d, ang, z0, z1):
    u = np.array([math.cos(ang), math.sin(ang)]); v = np.array([-u[1], u[0]]); return extrude(shapely.Polygon([(x, y) + u * a * w / 2 + v * b * d / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]), z0, z1, simp=0)
def inside(free, w, d, ang, rng, tries=26):
    """a spot where a w x d box fits, as near the middle as chance allows"""
    x0, y0, x1, y1 = free.bounds; c = free.centroid; best = None; u = np.array([math.cos(ang), math.sin(ang)]); v = np.array([-u[1], u[0]])
    for k in range(tries):
        q = np.array([c.x, c.y]) if k == 0 else np.array([rng.uniform(x0, x1), rng.uniform(y0, y1)]); b = shapely.Polygon([q + u * a * w / 2 + v * e * d / 2 for a, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        if free.contains(b): s = b.centroid.distance(c); best = (s, q, b) if best is None or s < best[0] else best
    return best
_S = {}
def init(st): _S.update(st); _S["tree"] = shapely.STRtree(_S["g"])
def compile_one(k):
    o = _S["o"][k]; g = _S["g"][k]; z0, z1 = o["lo"], o["hi"]; rng = np.random.default_rng(zlib.crc32(o["id"].encode())); ang = o["ang"]; props = []; st = o["st"]; roof = o["roof"]; par = PAR[st]; src = 0
    if o.get("parts"):
        F = []; src = 2
        for p, a, b, s, rh in o["parts"]: F += pyramid(p, z0 + a - (1.5 if a < 1 else 0), o["gz"] + b, rh) if s == "pyramidal" else extrude(p, (z0 - 1.5) if a < 1 else o["gz"] + a, o["gz"] + b, under=a > 2)
    elif o.get("tile"):
        rh = min(math.sqrt(g.area) * .27, .45 * o["h"]); F, h = tiled(g, z0 - 1.5, max(o["gz"] + o["h"] - rh, o["gz"] + 2.6), o["tile"]); src = 2
    elif o["pil"]:   # the block stands on pillars: an open ground floor with a stair lobby, and the pillars along its edge
        lift = o["gz"] + 2.75; F = extrude(g, lift, roof, under=True); src = 4; free = g.buffer(-1.4)
        for p in polys(free):
            if p.area < 14: continue
            r = shapely.minimum_rotated_rectangle(p); q = np.asarray(r.exterior.coords); w, d = np.hypot(*(q[1] - q[0])), np.hypot(*(q[2] - q[1])); s = inside(p, min(w * .42, 9) if w > d else min(w * .7, 5), min(d * .42, 9) if d >= w else min(d * .7, 5), math.atan2(*(q[1] - q[0])[::-1]), rng)
            if s: F += [f for f in extrude(s[2], z0 - 1.5, lift + .1) if f[1][2] < .5]
            e = shapely.simplify(p, .8).exterior; n = max(4, int(e.length / 4.6)); at = [e.interpolate(i / n, normalized=True) for i in range(n)]
            for c in at:
                if s and s[2].distance(c) < .5: continue
                F += [f for f in boxat(c.x, c.y, .38, .38, ang, z0 - 1.5, lift + .1) if f[1][2] < .5]
    elif o.get("arc"):   # shops set back behind a row of pillars, the flats above reach out over the pavement
        back, line = o["arc"]; lift = o["gz"] + min(max(o["h"] / max(o["fl"], 1) * 1.25, 3.6), 5.5) - .45; F = extrude(g, lift, roof, under=True) + [f for f in extrude(back, z0 - 1.5, lift + .1) if f[1][2] < .5]
        for l in lines(line):
            n = max(1, round(l.length / 4.7))
            for i in range(n + 1): c = l.interpolate(min(max(i * l.length / n, .3), l.length - .3)); F += [f for f in boxat(c.x, c.y, .5, .5, ang, z0 - 1.5, lift + .1) if f[1][2] < .5]
    else: F = extrude(g, z0 - 1.5, roof)
    # roof: stair head, water heaters, air conditioners
    if not src == 2 and not o["shed"] and st not in ("industrial",) and roof > z0 + 5.5:
        for p in polys(g):
            free = p.buffer(-1.3)
            if free.is_empty or free.area < 30: continue
            if z1 - roof > 1.2:
                s = inside(max(polys(free), key=lambda q: q.area), 3.1, 5.4 if p.area > 160 else 3.6, ang, rng)
                if s: F += boxat(*s[1], 3.1, 5.4 if p.area > 160 else 3.6, ang, roof - par, z1); free = free.difference(s[2].buffer(1.0))
            if free.is_empty or o["fl"] > 14: continue
            flats = p.area * .8 / 85 * o["fl"]; u = np.array([1., 0.]); want = int(min(flats if o["use"] == 1 else 1, 16, p.area / 14)); x0, y0, x1, y1 = free.bounds; row = []
            for y in np.arange(y1 - .4, y0, -3.0):   # rows face south, as real ones do
                for x in np.arange(x0 + .8, x1, 2.35): row.append((x + rng.normal(0, .12), y + rng.normal(0, .12)))
            if row:
                row = np.array(row); ok = shapely.contains_xy(free.buffer(-.7), row[:, 0], row[:, 1]); row = row[ok]
                for x, y in row[:max(0, want)]: props.append((0, x, y, roof - par, rng.normal(0, .07), rng.uniform(.92, 1.06)))
                for x, y in row[want:want + int(min(6, p.area / 110))]: props.append((2, x, y, roof - par, ang, rng.uniform(.8, 1.1)))
    elif o["h"] > 25 or o["area"] > 700:
        top = max((f for f in F if f[1][2] > .99), key=lambda f: (round(f[0][0, 2]), np.ptp(f[0][:, 0])), default=None); p = shapely.Polygon() if top is None else shapely.make_valid(shapely.Polygon(top[0][:, :2])).buffer(-2.2)
        if not p.is_empty:
            x0, y0, x1, y1 = p.bounds
            for t in [1] * int(min(6, p.area / 160)) + [2] * int(min(6, p.area / 120)):
                for _ in range(6):
                    x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
                    if shapely.contains_xy(p, x, y) and all(math.hypot(x - q[1], y - q[2]) > 4.5 for q in props): props.append((t, x, y, top[0][0, 2] - par, ang, rng.uniform(.85, 1.2))); break
    DM = domes(g, o, roof - par, rng) if o.get("hood") == "city" and not o.get("tile") and not o.get("parts") and o["h"] < 24 else []
    # one U axis for coplanar walls, narrow facets chained round curves
    walls, info = {}, {}
    for i, (c, n, t) in enumerate(F):
        if abs(n[2]) > .12: continue
        nn = n[:2]; u = np.array([-nn[1], nn[0]]); s = c[:, :2] @ u; walls.setdefault((round(math.atan2(nn[1], nn[0]) * 57.3 / 2), round(float((c[:, :2] @ nn).mean()) / .4)), []).append((s.min(), s.max(), i, u))
    for L in walls.values():
        L.sort(key=lambda x: x[0]); grp, hi = [L[0]], L[0][1]
        def flush():
            lo, h_ = min(x[0] for x in grp), max(x[1] for x in grp)
            for x in grp: info[x[2]] = (x[3], lo, h_ - lo)
        for x in L[1:]:
            if x[0] <= hi + .3: grp.append(x); hi = max(hi, x[1])
            else: flush(); grp, hi = [x], x[1]
        flush()
    nar = [i for i in info if info[i][2] < 3.2]
    if len(nar) > 2:
        E0, E1, nxt = {}, {}, {}
        for i in nar: c = F[i][0]; s = c[:, :2] @ info[i][0]; a, b = c[s.argmin(), :2], c[s.argmax(), :2]; z = round(float(c[:, 2].max()) / 2); E0.setdefault((round(a[0] / .3), round(a[1] / .3), z), i); E1[i] = (round(b[0] / .3), round(b[1] / .3), z)
        for i in nar:
            j = E0.get(E1[i])
            if j is not None and j != i and float(info[i][0] @ info[j][0]) > .84: nxt[i] = j
        tails, seen = set(nxt.values()), set()
        for i in [e for e in nxt if e not in tails] + list(nxt):
            if i in seen: continue
            ch = [i]; seen.add(i)
            while ch[-1] in nxt and nxt[ch[-1]] not in seen: ch.append(nxt[ch[-1]]); seen.add(ch[-1])
            tot = sum(info[e][2] for e in ch); off = 0.
            if len(ch) < 3 or tot < 2.5: continue
            for e in ch: u, s0, w = info[e]; info[e] = (u, s0 - off, tot); off += w
    # party walls
    W = list(info); blind = {}
    if W:
        P = []
        for i in W:
            c, n, _ = F[i]; u, lo, _w = info[i]; s = c[:, :2] @ u; m = c[:, :2].mean(0); m = m - u * (m @ u)
            for q in (.12, .5, .88): P.append(m + u * (s.min() + np.ptp(s) * q) + n[:2] * .9)
        a, b = _S["tree"].query(shapely.points(np.array(P)), predicate="intersects"); H = np.full(len(P), -1e9)
        for x, y in zip(a, b):
            if y != k and not _S["o"][y]["pil"]: H[x] = max(H[x], _S["o"][y]["roof"])
        H = H.reshape(-1, 3); blind = {i: (H[j].min(), H[j].max()) for j, i in enumerate(W)}
    zlow = min(f[0][:, 2].min() for f in F); V, N_, D, I, nv = [], [], [], [], 0
    for i, (c, n, t) in enumerate(F):
        zt = c[:, 2].max(); t = np.asarray(t)
        if i in info:
            lo, hi = blind[i]
            if lo > zt + .2 and not o["pil"]: continue
            u, s0, w = info[i]; d = np.column_stack([c[:, :2] @ u - s0, np.full(len(c), w), np.full(len(c), zt), np.full(len(c), max(hi, -30))])
        else:
            if n[2] > .995 and zt - zlow > 3.2 and np.ptp(c[:, 0]) > 2 and np.ptp(c[:, 1]) > 2 and not (zt > roof + .5 and src != 2): c = c.copy(); c[:, 2] -= par
            d = np.column_stack([np.zeros(len(c)), np.full(len(c), -1.), np.full(len(c), zt), np.full(len(c), -30.)])
        m = np.cross(c[t[:, 1]] - c[t[:, 0]], c[t[:, 2]] - c[t[:, 0]]).sum(0)
        if m @ n < 0: t = t[:, ::-1]
        V.append(c); N_.append(np.tile(n, (len(c), 1))); D.append(d); I.append(t + nv); nv += len(c)
    for c, n, t in DM: V.append(c); N_.append(n); D.append(np.tile([0., -1., c[:, 2].max(), -30.], (len(c), 1))); I.append(t + nv); nv += len(c)
    return (np.concatenate(V).astype("f4"), np.concatenate(N_).astype("f4"), np.concatenate(D).astype("f4"), np.concatenate(I).astype("u4"), src, props)
ARCADES = {"אבן גבירול": (-620, 1960)}   # streets whose houses stand over the pavement, and between which latitudes (metres north)
def arcades(B):
    """Ibn Gabirol: the ground floors along the street are set back 3.6 m behind pillars (seen on photographs of many of its houses; which ones exactly is not mapped)"""
    L = layer("line"); T = shapely.STRtree(np.array([o["g"] for o in B], object)); n = 0
    for name, (a, b) in ARCADES.items():
        U = shapely.union_all(shapely.intersection(L.geo(lambda t: t.get("name") == name and t.get("highway") in ("primary", "secondary", "tertiary")), shapely.box(-3000, a, 3000, b)))
        for i in T.query(U, predicate="dwithin", distance=15.5):
            o = B[i]; g = o["g"]
            if not (3 <= o["fl"] <= 9 and 9 < o["h"] < 34 and o["area"] > 130 and o["y"] < 2003) or o.get("parts") or o.get("tile") or o["city"] != "Tel Aviv-Yafo": continue
            d = g.distance(U); s = safe_cut(g, U.buffer(d + 3.6)); r = g.difference(s.buffer(.02)).buffer(-.4, join_style="mitre").buffer(.4, join_style="mitre").intersection(g)
            if s.area < 3.6 * 5 or s.area > .45 * g.area or r.area < .5 * g.area: continue
            e = U.buffer(d + .45).exterior if U.buffer(d + .45).geom_type == "Polygon" else U.buffer(d + .45).boundary; l = shapely.line_merge(shapely.intersection(e, g.buffer(-.3))); l = [q for q in lines(l) if q.length > 2.5]
            if not l: continue
            o["arc"] = (r, shapely.MultiLineString(l)); o["pil"] = 0; o["shop"] = 1; n += 1
    return n
def safe_cut(a, b): return shapely.make_valid(shapely.intersection(a, b))
def chunk(ks):
    out = []
    for k in ks:
        try: out.append((k, compile_one(k)))
        except Exception as e: out.append((k, repr(e)))
    return out
if __name__ == "__main__":
    t0 = time.time(); m = json.loads((WORK / "dem.json").read_text()); dem = Dem(np.load(WORK / "dem.npy", mmap_mode="r"), m["x0"], m["y1"]); B = gather(dem); import kerbs; B = kerbs.trim(B); print("gathered", round(time.time() - t0, 1), flush=True); S = sea(); shapely.prepare(S)
    if JLM: import jerusalem; jerusalem.terrace(B)
    dz = []
    for o in B:
        c = shapely.get_coordinates(shapely.segmentize(o["g"], 8)); z = dem(c[:, 0], c[:, 1]); lo = float(z.min()); o["gz"] = float(np.median(z)) if o.get("gz") is None else o["gz"]; o["gz"] = o["gz"] if o["gz"] > -.3 else 1.5; o["mlo"] = o["lo"]; o["lo"] = lo
        if np.isfinite(o["mlo"]): dz.append(o["mlo"] - o["gz"])
        r = np.asarray(shapely.minimum_rotated_rectangle(o["g"]).exterior.coords) if o["area"] > 1 else np.zeros((3, 2)); o["ang"] = math.atan2(r[1][1] - r[0][1], r[1][0] - r[0][0]); o["hi"] = o["gz"] + o["h"]; o["pil"] = int(o["pil"] and o["fl"] >= 2 and 7 < o["h"] < 45 and o["area"] > 70)
        spare = o["h"] - (o["fl"] * 3.0 + (2.6 if o["pil"] else .6)); o["roof"] = o["hi"] - (2.6 if spare > 1.6 and o["fl"] >= 3 and o["h"] < 45 else 0)   # the measured top is the stair head, one storey above the roof itself
    if len(dz): print("ground at buildings against the survey: median", np.median(dz).round(2), "abs 50/90 %", np.percentile(np.abs(dz), [50, 90]).round(2))
    print("houses with arcades", 0 if JLM else arcades(B)); G = np.array([o["g"] for o in B], object); st = dict(o=[{k: o[k] for k in ("arc", "id", "lo", "hi", "gz", "roof", "ang", "st", "fl", "h", "shed", "pil", "parts", "area", "use", "tile", "hood") if k in o} for o in B], g=G)
    order = np.argsort([o["c"].y for o in B]); R = [None] * len(B)
    with cf.ProcessPoolExecutor(12, initializer=init, initargs=(st,)) as ex:
        for r in ex.map(chunk, np.array_split(order, 240)):
            for k, x in r: R[k] = x
    bad = [(B[k]["id"], R[k]) for k in range(len(B)) if isinstance(R[k], str)]; print("failed", len(bad), bad[:4]); bx = box(CONTEXT); inn = lambda c: bx[0] // 512 <= c.x // 512 < -(-bx[2] // 512) and bx[1] // 512 <= c.y // 512 < -(-bx[3] // 512)   # the map data reaches a little further than the map tiles
    keep = [k for k in range(len(B)) if not isinstance(R[k], str) and inn(B[k]["g"].representative_point())]
    if len(bad) > 50: sys.exit("too many failures: not writing an incomplete city")
    vo, io = np.cumsum([0] + [len(R[k][0]) for k in keep]), np.cumsum([0] + [R[k][3].size for k in keep]); np.savez(WORK / "buildings.npz", V=np.concatenate([R[k][0] for k in keep]), N=np.concatenate([R[k][1] for k in keep]), D=np.concatenate([R[k][2] for k in keep]), I=np.concatenate([R[k][3].ravel() for k in keep]), vo=vo, io=io)
    P = np.array([(i, *q) for i, k in enumerate(keep) for q in R[k][5]], "f8"); np.save(WORK / "props.npy", P); A = []
    for k in keep: o = B[k]; c = o["g"].representative_point(); A.append(dict(id=o["id"], x=round(c.x, 2), n=round(c.y, 2), h=round(o["h"], 2), g=round(o["gz"], 2), lo=round(o["lo"], 2), top=round(o["hi"], 2), roof=round(o["roof"], 2), fl=o["fl"], y=o["y"], st=ST[o["st"]], use=o["use"], r=o["shop"], pil=o["pil"], e=o["est"], src=R[k][4], rgb=o.get("rgb", 0), tone=o.get("tone", 0), tile=int("tile" in o), ang=round(o["ang"], 3), area=round(o["area"], 1), city=o["city"], name=o["name"], tname=o.get("tname", ["", ""]), addr=o.get("addr", ["", ""]), osm=int(layer("area").id[o["osm"]]) if o["osm"] >= 0 else 0))
    (WORK / "buildings.json").write_text(json.dumps(A, ensure_ascii=False, separators=(",", ":")), encoding="utf8"); np.save(WORK / "outlines.npy", shapely.to_wkb(G[keep]), allow_pickle=True)
    import pickle; from roads import dock; RD = pickle.load(open(WORK / "roads.pkl", "rb")); dock(RD, G[keep]); pickle.dump(RD, open(WORK / "roads.pkl", "wb"), 5)   # footbridges reach the walls
    print("buildings", len(A), "vertices", vo[-1], "triangles", io[-1] // 3, "roof equipment", len(P), "on pillars", sum(a["pil"] for a in A), "time", round(time.time() - t0, 1)); print(collections.Counter(STYLES[a["st"]] for a in A)); print("estimated heights by city", {n: f"{sum(1 for a in A if a['city'] == n and a['e'] & 4)}/{sum(1 for a in A if a['city'] == n)}" for n in ("Tel Aviv-Yafo", "Ramat Gan", "Givatayim", "Bat Yam", "Holon", "Bnei Brak")})

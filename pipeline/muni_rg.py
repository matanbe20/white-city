"""Ramat Gan: layers that its municipality (and Bar-Ilan's shade study) share openly on ArcGIS Online: buildings of February 2025 with floors, year, use and address,
house numbers, tree canopies, the 2019 aerial photo. No licence is given, so LOCAL use only like the other municipal layers (muni.py): never committed or published.
One request at a time with a pause; any refusal stops the run. -> data/raw/muni/rg_*.json, data/raw/muni/rg_ortho/<x>_<y>.jpg"""
import math, muni; from muni import *
A = "https://services8.arcgis.com/MdnyDq2GlaTWezhQ/arcgis/rest/services/"; SETS = dict(rg_buildings=A + "building_23_02_2025/FeatureServer/0", rg_buildings23=A + "all_bld_21_11_23_sort1/FeatureServer/0", rg_numbers=A + "H_num1/FeatureServer/0",
    rg_canopies="https://services6.arcgis.com/nG0E8qiB1KqDjFkh/arcgis/rest/services/Ramat_Gan_Shadowes_WFL1/FeatureServer/13")
ORTHO = "https://tiles.arcgis.com/tiles/MdnyDq2GlaTWezhQ/arcgis/rest/services/Ortho_2019/MapServer/tile/18/{}/{}"; Z = 18
def layers():
    for name, u in SETS.items():
        f = RAW / f"muni/{name}.json"
        if f.exists(): continue
        m = get(u); oid = next(x["name"] for x in m["fields"] if x["type"] == "esriFieldTypeOID"); n = get(u + "/query", where="1=1", returnCountOnly="true")["count"]; F, last = [], -1; drop = {"Creator", "Editor", "CreationDate", "EditDate"}
        while q := get(u + "/query", where=f"{oid}>{last}", outFields=",".join(x["name"] for x in m["fields"] if x["name"] not in drop), orderByFields=oid, resultRecordCount=min(m.get("maxRecordCount", 1000), 2000), outSR=2039, returnGeometry="true")["features"]: F += q; last = q[-1]["attributes"][oid]
        f.write_text(json.dumps(dict(name=m["name"], features=F), ensure_ascii=False), encoding="utf8"); print(name, m["name"], len(F), "of", n, flush=True)
def tile(lon, lat): n = 2 ** Z; return (lon + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
def ortho():
    from osm import cities; import shapely; D = RAW / "muni/rg_ortho"; D.mkdir(exist_ok=True); c = cities()["Ramat Gan"]; P = [to_ll.transform(x + OX, y + OY) for x in c.bounds[::2] for y in c.bounds[1::2]]; T = [tile(*p) for p in P]; n = miss = 0; shapely.prepare(c)
    for x in range(int(min(t[0] for t in T)), int(max(t[0] for t in T)) + 1):
        for y in range(int(min(t[1] for t in T)), int(max(t[1] for t in T)) + 1):
            f = D / f"{x}_{y}.jpg"
            if f.exists(): continue
            lo = (x + .5) / 2 ** Z * 360 - 180; la = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (y + .5) / 2 ** Z)))); e, m = to_m.transform(lo, la)
            if c.distance(shapely.Point(e - OX, m - OY)) > 90: continue
            r = muni.S.get(ORTHO.format(y, x), timeout=60); time.sleep(.05)
            if r.status_code == 404: miss += 1; continue
            if r.status_code != 200: sys.exit(f"server answered {r.status_code}: stopping")
            f.write_bytes(r.content); n += 1
    print("tiles of the photo", n, "not there", miss)
if __name__ == "__main__": layers(); ortho()

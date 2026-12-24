"""Tel Aviv-Yafo municipal GIS layers, for LOCAL use only: the terms at opendata.tel-aviv.gov.il/he/terms forbid redistribution, so data/raw/muni is never
committed or published and the build works without it. One request at a time with a pause; any refusal stops the run. -> data/raw/muni/<name>.json"""
import json, sys, time, requests
from config import *
URL = "https://gisn.tel-aviv.gov.il/arcgis/rest/services/IView2/MapServer/{}"; S = requests.Session(); S.headers["User-Agent"] = "telaviv3d-pipeline"
LAYERS = dict(buildings=513, addresses=527, trees=628, lamps=543, streets=507, bridges=550, preserved=682, canopies=574)
def get(u, **p):
    for k in range(3):   # a transfer cut short is asked for again; an answer that says no is not
        try: r = S.get(u, params={"f": "json", **p}, timeout=90); break
        except (requests.exceptions.ChunkedEncodingError, requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            if k == 2: raise
            time.sleep(5)
    if r.status_code != 200: sys.exit(f"server answered {r.status_code}: stopping")
    j = r.json()
    if "error" in j: sys.exit(f"server error {j['error']}: stopping")
    time.sleep(.4); return j
if __name__ == "__main__":
    out = RAW / "muni"; out.mkdir(exist_ok=True)
    for name, i in LAYERS.items():
        f = out / f"{name}.json"
        if f.exists(): continue
        m = get(URL.format(i)); oid = next(x["name"] for x in m["fields"] if x["type"] == "esriFieldTypeOID"); n = get(URL.format(i) + "/query", where="1=1", returnCountOnly="true")["count"]; F, last, step = [], -1, 500 if name == "canopies" else min(m.get("maxRecordCount", 1000), 2000)
        while True:
            q = get(URL.format(i) + "/query", where=f"{oid}>{last}", outFields="*", orderByFields=oid, resultRecordCount=step, outSR=2039, returnGeometry="true")["features"]
            if not q: break
            F += q; last = q[-1]["attributes"][oid]
        f.write_text(json.dumps(dict(layer=i, name=m["name"], fields=[(x["name"], x["type"], x.get("alias")) for x in m["fields"]], features=F), ensure_ascii=False), encoding="utf8"); print(name, m["name"], len(F), "of", n, flush=True)

"""Modelled building heights: GlobalBuildingAtlas LoD1 (TU Munich, CC BY-NC 4.0), whose ids for Israel are Microsoft's own quadkey + line number.
The outlines come from Microsoft's Global ML Building Footprints (ODbL). -> data/raw/gba.parquet (id, height, var, wkb in EPSG:2039)"""
import csv, gzip, io, json, re, numpy as np, requests, shapely, pyarrow as pa, pyarrow.parquet as pq
from concurrent.futures import ThreadPoolExecutor
from pyproj import Transformer
from config import *
A = {"User-Agent": "telaviv3d-pipeline"}; KEYS = ("122130001", "122130010") if JLM else ("122112221", "122112223"); LAND = {"Israel": "ISR", "WestBank": "ISR"} if JLM else {"Israel": "ISR"}
def grab(r):
    f = RAW0 / f"ms_{r['QuadKey']}.csv.gz" if not JLM else RAW / f"ms_{r['Location']}_{r['QuadKey']}.csv.gz"
    if not f.exists(): f.write_bytes(requests.get(r["Url"], headers=A, timeout=300).content)
    k = re.compile(r"coordinates\": \[\[\[([\d.]+), ([\d.]+)"); out = []
    for i, l in enumerate(gzip.open(f, "rt", encoding="utf8")):
        q = k.search(l)
        if q and CONTEXT[0] < float(q[1]) < CONTEXT[2] and CONTEXT[1] < float(q[2]) < CONTEXT[3]: out.append((f"ms{r['Location']}_{r['QuadKey']}_{i}{LAND[r['Location']]}", json.dumps(json.loads(l)["geometry"])))
    print(r["QuadKey"], i + 1, "outlines, kept", len(out), flush=True); return out
if __name__ == "__main__":
    links = requests.get("https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv", headers=A, timeout=60).text; rows = [r for r in csv.DictReader(io.StringIO(links)) if r["Location"] in LAND and r["QuadKey"] in KEYS]
    with ThreadPoolExecutor(2) as p: F = sum(p.map(grab, rows), [])
    small = RAW / "gba_israel.json"
    if not small.exists(): small.write_text(json.dumps({k: v for g in ([RAW0 / "gba.json", RAW / "gba35.json"] if JLM else [RAW0 / "gba.json"]) for k, v in json.load(open(g)).items() if k.startswith(tuple(f"ms{l}_{q}_" for q in KEYS for l in LAND))}))
    H = json.loads(small.read_text()); t = Transformer.from_crs("EPSG:4326", CRS, always_xy=True); g = shapely.transform(shapely.from_geojson([f[1] for f in F]), lambda c: np.stack(t.transform(c[:, 0], c[:, 1]), 1)); h = [H.get(f[0]) or H.get(f[0][:-3] + "PSE") for f in F]
    pq.write_table(pa.table({"id": [f[0] for f in F], "height": [v["height"] if v else None for v in h], "var": [v["var"] if v else None for v in h], "wkb": shapely.to_wkb(g)}), RAW / "gba.parquet"); print("outlines", len(F), "with heights", sum(v is not None for v in h))

"""The municipality's 2023 aerial photo of Tel Aviv-Yafo at 0.5 m, for LOCAL use only like the other municipal layers (see muni.py): never committed or published.
It is only read for the material and tone of each roof (roofs() below). One request at a time with a pause; any refusal stops the run. -> data/raw/muni/ortho/<i>_<j>.jpg"""
import sys, time, requests, numpy as np, shapely
from muni_read import MUNI; from osm import *
URL = "https://gisn.tel-aviv.gov.il/arcgis/rest/services/IView2Ortho2023/MapServer/export"; DIR = RAW / "muni/ortho"; T, N = 1024, 2048   # metres and pixels of a piece
def fetch():
    DIR.mkdir(exist_ok=True); S = requests.Session(); S.headers["User-Agent"] = "telaviv3d-pipeline"; c = cities()["Tel Aviv-Yafo"]; x0, y0, x1, y1 = c.bounds; n = 0
    for i in range(int(x0 // T), int(x1 // T) + 1):
        for j in range(int(y0 // T), int(y1 // T) + 1):
            f = DIR / f"{i}_{j}.jpg"
            if f.exists() or shapely.intersection(c, shapely.box(i * T, j * T, i * T + T, j * T + T)).area < 2000: continue
            for k in range(5):   # a transfer cut short is asked for again; an answer that says no is not
                try: r = S.get(URL, params=dict(bbox=f"{i * T + OX},{j * T + OY},{i * T + T + OX},{j * T + T + OY}", bboxSR=2039, imageSR=2039, size=f"{N},{N}", format="jpg", f="image"), timeout=90); break
                except (requests.exceptions.ChunkedEncodingError, requests.exceptions.ConnectionError, requests.exceptions.Timeout):
                    if k == 4: raise
                    time.sleep(5)
            if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image"): sys.exit(f"server answered {r.status_code} {r.text[:200]}: stopping")
            f.write_bytes(r.content); n += 1; print(f.stem, len(r.content), flush=True); time.sleep(.4)
    print("pieces fetched", n, "in all", len(list(DIR.glob("*.jpg"))))
def pieces():
    """file, west and north edge, metres per pixel, pixels, city: the photo of Tel Aviv in our own frame, then the web tiles of Ramat Gan's (2019; the turn between the two frames is under half a metre over a tile)"""
    for f in DIR.glob("*.jpg"): i, j = map(int, f.stem.split("_")); yield f, i * T, j * T + T, T / N, N, "Tel Aviv-Yafo"
    if not (RAW / "muni/rg_ortho").exists(): return
    n = 2 ** 18; lon = lambda x: x / n * 360 - 180; lat = lambda y: np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * y / n))))
    for f in (RAW / "muni/rg_ortho").glob("*.jpg"): x, y = map(int, f.stem.split("_")); (e0, e1), (n0, n1) = to_m.transform([lon(x), lon(x + 1)], [lat(y + .5)] * 2), to_m.transform([lon(x + .5)] * 2, [lat(y), lat(y + 1)]); yield f, e0[0] - OX, n1[0] - OY, (e0[1] - e0[0]) / 256, 256, "Ramat Gan"
def roofs(G):
    """for each outline: share of red tiles, and the mean colour of the rest (0-1 sRGB), or nan where the photo does not reach"""
    out = np.full((len(G), 4), np.nan)
    if not (MUNI and DIR.exists()): return out
    import rasterio.features; from rasterio.transform import from_origin; from PIL import Image
    tree = shapely.STRtree(G); acc = np.zeros((len(G), 5)); C = cities(); P = shapely.centroid(G); own = {n: shapely.dwithin(C[n], P, 60 if n[0] == "T" else 0) for n in ("Tel Aviv-Yafo", "Ramat Gan")}; own["Tel Aviv-Yafo"] &= ~own["Ramat Gan"]
    for f, x0, y1, s, N, city in pieces():
        k = tree.query(shapely.box(x0, y1 - s * N, x0 + s * N, y1), predicate="intersects"); k = k[own[city][k]]
        if not len(k): continue
        g = shapely.buffer(G[k], -.8); ok = ~shapely.is_empty(g); k, g = k[ok], g[ok]
        if not len(k): continue
        m = rasterio.features.rasterize(zip(g, (k + 1).tolist()), (N, N), transform=from_origin(x0, y1, s, s), dtype="i4").ravel(); a = np.asarray(Image.open(f).convert("RGB"), "f4").reshape(-1, 3) / 255; p = m > 0; q, a = m[p] - 1, a[p]
        R, Gr, B = a.T; red = (R > 1.13 * Gr) & (R > 1.2 * B) & (R > .22); green = (Gr > R * 1.03) & (Gr > B * 1.08); rest = ~red & ~green & (a.sum(1) > .55) & (a.min(1) < .985)   # shade, leaves and the white beyond the edge of the photo say nothing about the roof
        n = len(G); acc[:, 0] += np.bincount(q[red], minlength=n); acc[:, 1] += np.bincount(q[rest], minlength=n)
        for c in range(3): acc[:, 2 + c] += np.bincount(q[rest], a[rest, c], n)
    t = acc[:, 0] + acc[:, 1]; ok = t > 12; out[ok, 0] = acc[ok, 0] / t[ok]; h = acc[:, 1] > 25; out[h, 1:] = acc[h, 2:] / acc[h, 1:2]; return out
if __name__ == "__main__": fetch()

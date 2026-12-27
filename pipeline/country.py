"""The country between and around the two cities, for the view from the air: terrain (Copernicus DEM GLO-30) and colour (Sentinel-2, 16 September 2026, a day without clouds) -> tiles/country.json, country.webp, country_h.bin
In Tel Aviv's frame, whichever region is loaded. Contains modified Copernicus Sentinel data 2026; Copernicus WorldDEM-30 (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA."""
import gzip, json, os, numpy as np, rasterio
from concurrent.futures import ThreadPoolExecutor
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from scipy import ndimage as nd
from PIL import Image
from config import *
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_HTTP_USERAGENT="telaviv3d-pipeline", GDAL_HTTP_MAX_RETRY="4")
BOX = (-14000, -76000, 86000, 32000); PX, STEP = 32, 200
S2 = [f"/vsicurl/https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/36/{a}/{b}/2026/9/S2B_36{a}{b}_20260916_0_L2A/TCI.tif" for a, b in (("R", "XV"), ("R", "YV"), ("S", "XA"), ("S", "YA"))]
DEM = [f"/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif" for n in (f"Copernicus_DSM_COG_10_N{a}_00_E0{b}_00_DEM" for a in (31, 32) for b in (34, 35))]
WC = "/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N30E033_Map.tif"   # (c) ESA WorldCover project 2021, CC BY 4.0
def warp(src, bands, px, how, dtype):
    W, H = (BOX[2] - BOX[0]) // px, (BOX[3] - BOX[1]) // px; out = np.zeros((bands, H, W), dtype)
    with rasterio.open(src) as s:   # the overview that fits: a tenth of the download
        k = max(1, int(px / (abs(s.transform.a) * (1 if s.crs.is_projected else 105000)))); a = s.read(list(range(1, bands + 1)), out_shape=(bands, s.height // k, s.width // k), resampling=Resampling.average); t = s.transform * s.transform.scale(s.width / a.shape[2], s.height / a.shape[1])
        reproject(a, out, src_transform=t, src_crs=s.crs, dst_transform=from_origin(OX0 + BOX[0], OY0 + BOX[3], px, px), dst_crs=CRS, resampling=how, src_nodata=0 if bands == 3 else None, dst_nodata=0)
    print(src[-60:], out.shape, (out[0] > 0).mean().round(2), flush=True); return out
def built(px):
    from rasterio.windows import from_bounds
    W, H = (BOX[2] - BOX[0]) // px, (BOX[3] - BOX[1]) // px; out = np.zeros((H, W), "f4")
    with rasterio.open(WC) as s: w = from_bounds(34.55, 31.35, 35.75, 32.45, s.transform).round_offsets().round_lengths(); a = (s.read(1, window=w) == 50).astype("f4"); reproject(a, out, src_transform=s.window_transform(w), src_crs=s.crs, dst_transform=from_origin(OX0 + BOX[0], OY0 + BOX[3], px, px), dst_crs=CRS, resampling=Resampling.average)
    print("built-up", out.shape, out.mean().round(3), flush=True); return out
if __name__ == "__main__":
    OX0, OY0 = (OX - SHIFT[0], OY - SHIFT[1]) if JLM else (OX, OY); c = RAW0 / "country.npz"
    if not c.exists():
        with ThreadPoolExecutor(8) as ex: im = [ex.submit(warp, s, 3, PX, Resampling.bilinear, "u1") for s in S2]; dm = [ex.submit(warp, s, 1, STEP // 2, Resampling.bilinear, "f4") for s in DEM]; bu = ex.submit(built, 64); im = [f.result() for f in im]; dm = [f.result() for f in dm]
        a = im[0]
        for b in im[1:]: a = np.where(a.sum(0) > 0, a, b)
        np.savez(c, rgb=a, h=np.sum([d[0] for d in dm], 0), b=bu.result())
    z = np.load(c); a, h = z["rgb"], z["h"]; print("colour", a.shape, "empty", (a.sum(0) == 0).mean().round(4), "heights", h.shape, h.min(), h.max())
    # terrain: a surface model, so woods and towns are smoothed down a little; the sea and what lies below it get a floor
    H, W = h.shape; k = STEP // 2 // 100; sea = nd.binary_opening((np.abs(h) < .8), iterations=2); lb, n = nd.label(sea); big = np.bincount(lb.ravel()); sea = np.isin(lb, np.flatnonzero(big > 3000)[1:] if big[0] > 3000 else np.flatnonzero(big > 3000)); h = nd.minimum_filter(h, 3) * .5 + h * .5; h = nd.gaussian_filter(h, .8); h = np.where(sea, -25, np.clip(h, -432, None))
    q = h[::2, ::2]; q = np.pad(q, ((0, 1), (0, 1)), mode="edge"); im = np.moveaxis(a, 0, -1).astype("f4") / 255
    # TCI is reflectance, 255 = 0.355: to sRGB, the haze below the darkest hundredth taken off, a third brighter to stand beside the ground maps of the two cities
    im = np.maximum(im - np.percentile(im[::9, ::9], .5, (0, 1)) * .7, 0) * .355 * 1.35; l = im.mean(-1, keepdims=True); im = np.clip(l + (im - l) * .88, 0, 1); im = np.where(im < .0031308, im * 12.92, 1.055 * im ** (1 / 2.4) - .055)
    OUT0 = OUT.parent if JLM else OUT; Image.fromarray((im * 255).astype("u1")).save(OUT0 / "country.webp", quality=82, method=5); (OUT0 / "country_h.bin").write_bytes(gzip.compress(np.round(q * 10).astype("<i2").tobytes())); (OUT0 / "country.json").write_text(json.dumps(dict(x0=BOX[0], z0=-BOX[3], w=BOX[2] - BOX[0], h=BOX[3] - BOX[1], step=STEP, gw=q.shape[1], gh=q.shape[0])))
    Image.fromarray((np.clip(z["b"], 0, 1) ** .6 * 255).astype("u1")).save(OUT0 / "country_l.webp", quality=70, method=5)
    Image.fromarray((im[::3, ::3] * 255).astype("u1")).save(ROOT / "shots/country.png"); print("country", q.shape, "sea", sea.mean().round(3), (OUT0 / "country.webp").stat().st_size // 1024, "KB", (OUT0 / "country_h.bin").stat().st_size // 1024, "KB; mean colour", im.mean((0, 1)).round(3))

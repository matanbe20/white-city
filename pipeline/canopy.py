"""Meta / World Resources Institute 1 m canopy height (CC BY 4.0), window over the map -> data/raw/canopy.tif"""
import math, rasterio
from rasterio.windows import from_bounds
from rasterio.merge import merge
from rasterio.warp import transform_bounds
from config import *
def key(lon, lat, z=9):
    n = 2 ** z; x = int((lon + 180) / 360 * n); y = int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
    return "".join(str(((x >> i) & 1) + 2 * ((y >> i) & 1)) for i in range(z - 1, -1, -1))
CONTEXT = (CONTEXT[0], CONTEXT[1] - .0075, *CONTEXT[2:]); W, S, E, N = CONTEXT;  K = sorted({key(a, b) for a in (W, E) for b in (S, N)}); print(K); P = []
for k in K:
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_USERAGENT="telaviv3d-pipeline"), rasterio.open(f"/vsicurl/https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/{k}.tif") as r:
        b = transform_bounds("EPSG:4326", r.crs, *CONTEXT); b = (max(b[0], r.bounds.left), max(b[1], r.bounds.bottom), min(b[2], r.bounds.right), min(b[3], r.bounds.top))
        w = from_bounds(*b, r.transform).round_offsets().round_lengths(); a = r.read(1, window=w); p = RAW / f"canopy_{k}.tif"; P.append(p); print(k, a.shape, (a > 3).mean().round(3), a.max())
        with rasterio.open(p, "w", driver="GTiff", width=a.shape[1], height=a.shape[0], count=1, dtype=a.dtype, crs=r.crs, transform=r.window_transform(w), compress="deflate", tiled=True) as o: o.write(a, 1)
a, t = merge([rasterio.open(p) for p in P])
with rasterio.open(P[0]) as r: c = r.crs
with rasterio.open(RAW / "canopy.tif", "w", driver="GTiff", width=a.shape[2], height=a.shape[1], count=1, dtype=a.dtype, crs=c, transform=t, compress="deflate", tiled=True) as o: o.write(a)

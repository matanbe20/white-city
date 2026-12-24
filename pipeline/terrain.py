"""Bare-earth terrain: GEDTM30 v1.2 (OpenGeoHub, CC BY 4.0), window over the map -> data/raw/gedtm.tif"""
import rasterio
from rasterio.windows import from_bounds
from config import *
U = "/vsicurl/https://s3.opengeohub.org/global/dtm/v1.2/gedtm_rf_m_30m_s_20060101_20151231_go_epsg.4326.3855_v1.2.tif"
with rasterio.open(U) as r:
    b = (CONTEXT[0] - .02, CONTEXT[1] - .02, CONTEXT[2] + .06, CONTEXT[3] + .02); w = from_bounds(*b, r.transform).round_offsets().round_lengths(); a = r.read(1, window=w); print(r.dtypes, r.scales, r.offsets, r.nodata, a.shape, a.min(), a.max(), r.res)
    p = dict(driver="GTiff", width=a.shape[1], height=a.shape[0], count=1, dtype=a.dtype, crs=r.crs, transform=r.window_transform(w), nodata=r.nodata, compress="deflate")
    with rasterio.open(RAW / "gedtm.tif", "w", **p) as o: o.write(a, 1)

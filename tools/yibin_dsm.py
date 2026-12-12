"""Resample Copernicus GLO-30 DSM to a south-to-north, campus-local grid.

Requires Pillow, NumPy and pyproj. Supply the N28 E104 COP-DEM GeoTIFF
referenced in docs/yibin/survey.md. Do not use this DSM as a campus DTM.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/yibin/survey/dsm.json"
CRS = "+proj=aeqd +lat_0=28.8321458 +lon_0=104.6910081 +datum=WGS84 +units=m +no_defs"
CREDIT = (
    "Produced using Copernicus WorldDEM™-30 © DLR e.V. 2010-2014 "
    "and © Airbus Defence and Space GmbH 2014-2018 provided under "
    "COPERNICUS by the European Union and ESA. All rights reserved."
)


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("tif", type=Path)
    args.add_argument("--output", type=Path, default=OUT)
    opts = args.parse_args()
    inv = Transformer.from_crs(CRS, "EPSG:4326", always_xy=True)
    xy = np.arange(-3000, 3001, 30)
    lon, lat = inv.transform(*np.meshgrid(xy, xy))
    with Image.open(opts.tif) as im:
        _, _, _, left, top, _ = im.tag_v2[33922]
        dx, dy, _ = im.tag_v2[33550]
        if (left, top) != (104, 29) or im.size != (3600, 3600):
            raise ValueError("Expected N28 E104 1 arcsec COP-DEM, PixelIsPoint.")
        raster = np.asarray(im)
    fx, fy = (lon - left) / dx, (top - lat) / dy
    ix, iy = fx.astype(int), fy.astype(int)
    rx, ry = fx - ix, fy - iy
    heights = (1 - ry) * ((1 - rx) * raster[iy, ix] + rx * raster[iy, ix + 1]) + ry * (
        (1 - rx) * raster[iy + 1, ix] + rx * raster[iy + 1, ix + 1]
    )
    if not np.isfinite(heights).all() or heights.min() < 0:
        raise ValueError("Missing or invalid elevation samples.")
    reference = 322.0
    meta = {
        "attribution": CREDIT,
        "source": "COP-DEM GLO-30 COG N28 E104",
        "source_sha256": hashlib.sha256(opts.tif.read_bytes()).hexdigest(),
        "crs": CRS,
        "vertical_datum": "EGM2008",
        "resampling": "bilinear",
        "units": "metre",
        "indexing": "z_m[j][i], i increases east, j increases north",
        "x0_m": -3000,
        "y0_m": -3000,
        "step_m": 30,
        "nx": len(xy),
        "ny": len(xy),
        "z_ref_m": reference,
    }
    rows = [
        json.dumps(row, separators=(",", ":"))
        for row in (heights - reference).round(2).tolist()
    ]
    opts.output.write_text(
        json.dumps(meta, indent=2, ensure_ascii=False)[:-2]
        + ',\n  "z_m": [\n    '
        + ",\n    ".join(rows)
        + "\n  ]\n}\n"
    )
    print(f"{heights.min():.1f}–{heights.max():.1f} m EGM2008, {heights.size} samples")


if __name__ == "__main__":
    main()

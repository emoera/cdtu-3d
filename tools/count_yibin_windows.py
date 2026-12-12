"""Count openings on the two unobstructed top rows in Y22 at 2.8 seconds.

Use the exact extraction below. Horizontal dimensions are in the enlarged image.
This is an independent cross-check of visual counts, with no target count supplied.
ffmpeg -loglevel error -i sc2023.mp4 -ss 2.80 -frames:v 1 -filter:v 'crop=578:123:0:110,scale=2312:492:flags=lanczos' y22-both.png
python count_yibin_windows.py y22-both.png
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

# Each row is traced along the dark portion, just below its header.
BANDS = {
    "189": [(167, 261, 1063, 214), (172, 317, 1067, 259)],
    "190": [(1325, 195, 2042, 162), (1330, 244, 2046, 204)],
}


def openings(image, band):
    x0, y0, x1, y1 = band
    x = np.arange(x0, x1 + 1)
    y = np.round(np.interp(x, [x0, x1], [y0, y1])).astype(int)
    # Average over eleven scan lines and smooth with a 4 px Gaussian.
    profile = image[y + np.arange(-5, 6)[:, None], x].mean(0)
    kernel = np.exp(-(np.arange(-12, 13) ** 2) / 32)
    kernel /= kernel.sum()
    smooth = np.convolve(np.pad(profile, 12, mode="edge"), kernel, mode="valid")
    lower, upper = np.percentile(smooth, (10, 90))
    for ratio in (0.47, 0.53, 0.60, 0.64):
        mask = smooth < lower + ratio * (upper - lower)
        change = np.diff(np.r_[False, mask, False].astype(int))
        starts = np.flatnonzero(change == 1)
        ends = np.flatnonzero(change == -1)
        yield ratio, [int((a + b) / 2 + x0) for a, b in zip(starts, ends) if b - a >= 8]


if __name__ == "__main__":
    values = np.asarray(Image.open(Path(sys.argv[1])).convert("L"), float)
    if values.shape != (492, 2312):
        raise ValueError("Provide the exact enlarged frame crop specified above")
    for block, bands in BANDS.items():
        for row, band in enumerate(bands, start=1):
            for threshold, centers in openings(values, band):
                print(block, row, threshold, len(centers), centers)

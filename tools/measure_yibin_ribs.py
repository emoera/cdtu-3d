"""Measure the *projected* slant of the gym ribs in three exterior sources.

python tools/measure_yibin_ribs.py [--y22 NEWS.MP4] [--y31 still.jpg] [--y32 still.jpg]
Without the files, show the stored frame measurements. Frame numbers start at zero.
Images may have different compression, compare directions rather than hashes.
"""

import argparse
from io import BytesIO
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import minimize

# Pixel rectangles (left, top, width, height), dominant period, dx/dy down on screen.
MEASUREMENTS = {
    "Y22:37": [
        ((899, 211, 30, 11), 3.996, 0.081),
        ((956, 211, 33, 16), 3.537, 0.063),
    ],
    "Y22:49": [
        ((916, 212, 30, 11), 4.045, 0.083),
        ((973, 212, 33, 16), 3.713, 0.067),
    ],
    "Y22:67": [
        ((930, 213, 30, 11), 4.292, 0.076),
        ((987, 213, 33, 16), 3.847, 0.075),
    ],
    "Y31:18.50s": [
        ((20, 683, 56, 21), 11.011, 0.270),
        ((87, 660, 61, 23), 9.574, 0.225),
        ((155, 638, 48, 19), 8.323, 0.198),
        ((213, 622, 50, 20), 7.236, 0.186),
        ((259, 606, 54, 23), 6.433, 0.155),
    ],
    "Y32:22.50s": [
        ((17, 194, 64, 25), 9.606, 0.218),
        ((74, 200, 52, 35), 9.528, 0.244),
        ((111, 206, 53, 31), 9.680, 0.241),
        ((161, 211, 40, 27), 9.461, 0.231),
        ((191, 214, 50, 28), 9.486, 0.259),
    ],
}

SIZE = {"Y22": (1280, 720), "Y31": (576, 1024), "Y32": (640, 360)}
PERIOD = {"Y22": (2.6, 4.7), "Y31": (6.4, 16.0), "Y32": (6.1, 14.0)}


def fit(image, box, bounds):
    left, top, width, height = box
    a = image[top : top + height, left : left + width]
    # Remove slow illumination changes and suppress specular outliers row by row.
    q = a - gaussian_filter1d(a, 1.7, axis=1)
    scale = np.abs(q).mean(axis=1, keepdims=True)
    q = np.tanh(q / (0.5 + scale * 1.35))
    y, x = np.indices(q.shape)

    def loss(params):
        pitch, slope = params
        # A dark rib has a constant phase x - slope*y, modulo its spacing.
        return -abs(np.mean(q * np.exp(2j * np.pi * (x - y * slope) / pitch)))

    trials = (
        (p, s) for p in np.linspace(*bounds, 22) for s in np.linspace(-0.35, 0.35, 18)
    )
    start = min(trials, key=loss)
    return minimize(loss, start, bounds=(bounds, (-0.55, 0.55))).x


def load(path, source, frame):
    if source == "Y22":
        cmd = [
            "ffmpeg",
            "-loglevel",
            "error",
            "-threads",
            "1",
            "-i",
            str(path),
            "-filter_threads",
            "1",
            "-vf",
            f"select=eq(n\\,{int(frame)})",
            "-frames:v",
            "1",
            "-c:v",
            "png",
            "-f",
            "image2pipe",
            "-",
        ]
        path = BytesIO(subprocess.check_output(cmd))
    with Image.open(path) as photo:
        if photo.size != SIZE[source]:
            raise ValueError(f"{source} needs the uncropped image at {SIZE[source]}")
        return np.asarray(photo.convert("L"), float)


def reference_pole(frame):
    # Nearby floodlight in the same grassy foreground shot, Y32.
    yy = np.arange(58, 199)
    col = frame[yy, 310:335]
    # Use the centroid at half depth to suppress JPEG noise.
    weight = np.maximum(0, 0.5 * (col.max(axis=1) + col.min(axis=1))[:, None] - col)
    u = (weight @ np.arange(310, 335)) / weight.sum(axis=1)
    return np.polyfit(yy, u, 1)[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in SIZE:
        parser.add_argument("--" + key.lower(), type=Path)
    files = {k.upper(): v for k, v in vars(parser.parse_args()).items()}
    for key, records in MEASUREMENTS.items():
        source, frame = key.split(":")
        path = files[source]
        image = load(path, source, frame) if path else None
        print(
            key,
            "recomputed" if path else "stored",
            "period (px), horizontal shift per pixel down",
        )
        for box, period, slope in records:
            if image is not None:
                period, slope = fit(image, box, PERIOD[source])
            print(box, f"{period:.3f}", f"{slope:+.3f}")
        if source == "Y32" and image is not None:
            print(f"Floodlight pole {reference_pole(image):+.4f}")


if __name__ == "__main__":
    main()

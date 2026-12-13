"""Check the stage wall against two views. Use saved pixel picks or supply Y64 and Y57c."""

import argparse
import hashlib
from pathlib import Path

import numpy as np


# Pixel centres, clockwise from upper left. The screen's black outside frame is the reference.
Y64 = np.array([[960.97, 1064.60], [1990.37, 1155.37], [1984.58, 1606.97], [953.38, 1711.44]])
Y57C = np.array([[180.21, 157.51], [447.33, 159.61], [445.95, 277.35], [179.57, 274.70]])
# Three panel seams are independent of the four frame corners. The fourth seam is occluded.
SEAMS64 = np.array([[414, 1185], [2097, 1262], [2200, 1266]])
SEAMS57C = np.array([[94, 183], [489, 187], [535, 187]])
HASH64 = "4320703a396aff4d5ca14fde69ee57793504bda77ef03d11795b57327adbafc3"
HASH57C = "6ef607ba2cfa0f2e23d7e1f3ced1e4cefc3d68e2d85e0ab22913c92686a8fc4e"


def project(source, destination, points):
    """Solve the four-point homography and apply to independent observations."""
    matrix = []
    target = []
    for (x, y), (u, v) in zip(source, destination):
        matrix.extend([[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]])
        target.extend([u, v])
    h = np.r_[np.linalg.solve(matrix, target), 1].reshape(3, 3)
    xyw = np.c_[points, np.ones(len(points))] @ h.T
    return xyw[:, :2] / xyw[:, 2:]


def report(source, destination):
    projected = project(source, destination, SEAMS64)
    rms = np.sqrt(np.mean(np.sum((projected - SEAMS57C) ** 2, axis=1)))
    tl, tr, br, bl = destination
    width = np.linalg.norm((tr - tl) + (br - bl)) / 2
    height = np.linalg.norm((bl - tl) + (br - tr)) / 2
    print("Y64 corners", source.round(2).tolist())
    print("Y57c corners", destination.round(2).tolist())
    print("Y57c projected seams", projected.round(2).tolist())
    print(f"seam RMS {rms:.3f} px, frontal frame aspect {width / height:.4f}")
    # The near-frontal shot also shows a vertical seam at x=139, left of the screen.
    pitches = np.array([139 - 94, 535 - 489]) / width
    # At x=180 and x=345 the dark skirting strip centres are about y=304 and y=306.
    bottom = np.interp([180, 345], [bl[0], br[0]], [bl[1], br[1]])
    gaps = (np.array([304, 306]) - bottom) / height
    print("seam pitch / screen width", pitches.round(3).tolist())
    print("gap to skirting / screen height", gaps.round(3).tolist())


def image(path, expected):
    from PIL import Image

    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Unexpected digest for {path}")
    with Image.open(path) as frame:
        return np.asarray(frame.convert("L"))


def edge(gray, start, end, threshold, reverse=False, vertical=False, bright_before=False):
    """Fit a line to a narrow strip. Reject foreground occlusions along the lower edge."""
    if vertical:
        gray = gray.T
    x = np.arange(start[0], end[0])
    y = np.rint(np.interp(x, [start[0], end[0]], [start[1], end[1]])).astype(int)
    offsets = np.arange(-7, 8)
    strip = gray[y[:, None] + offsets, x[:, None]].astype(float)
    inside = strip < threshold
    transitions = inside[:, :-1] & ~inside[:, 1:] if reverse else ~inside[:, :-1] & inside[:, 1:]
    i, k = np.where(transitions)
    fraction = (threshold - strip[i, k]) / (strip[i, k + 1] - strip[i, k])
    z = y[i] + offsets[k] + fraction
    x = x[i]
    mask = np.abs(z - y[i]) < 4
    if bright_before:
        mask &= gray[np.rint(z - 13).astype(int), x] > 130
    for tolerance in [2.0, 1.5, 1.0, 1.0]:
        slope, intercept = np.polyfit(x[mask], z[mask], 1)
        mask &= np.abs(slope * x + intercept - z) < tolerance
    return [1, -slope, -intercept] if vertical else [-slope, 1, -intercept]


def corners(gray, oblique, delta):
    if oblique:
        lines = [
            edge(gray, (981, 1067), (1970, 1153), 73 + delta),
            edge(gray, (1170, 1990), (1560, 1985), 93 + delta, reverse=True, vertical=True),
            edge(gray, (975, 1708), (1870, 1618), 94 + delta, reverse=True, bright_before=True),
            edge(gray, (1080, 961), (1680, 953), 92 + delta, vertical=True),
        ]
    else:
        lines = [
            edge(gray, (188, 157), (440, 159), 47 + delta),
            edge(gray, (168, 447), (270, 446), 61 + delta, reverse=True, vertical=True),
            edge(gray, (188, 275), (440, 277), 69 + delta, reverse=True),
            edge(gray, (168, 180), (270, 180), 61 + delta, vertical=True),
        ]
    xyw = np.cross(np.roll(lines, 1, axis=0), lines)
    return xyw[:, :2] / xyw[:, 2:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--images", nargs=2, type=Path, metavar=("Y64", "Y57c"))
    args = parser.parse_args()
    if args.images is None:
        report(Y64, Y57C)
        return
    oblique = image(args.images[0], HASH64)
    frontal = image(args.images[1], HASH57C)
    for offset in (-10, 0, 10):
        print("threshold offset", offset)
        report(corners(oblique, True, offset), corners(frontal, False, offset))


if __name__ == "__main__":
    main()

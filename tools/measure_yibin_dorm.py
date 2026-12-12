"""Test matching high-frequency panel detail on the two walls of the Y38 room.

Use the unscaled 1000x1333 aisle view, or opposing crops (columns 100–257 and
742–899 inclusive, rows 580–1059). No reference photograph is required.
"""
import argparse

import numpy as np
from PIL import Image


def patches(left, right=None):
    def read(path):
        with Image.open(path) as image:
            return np.array(image.convert("L"), dtype=np.float64)

    a = read(left)
    b = a if right is None else read(right)
    expected = (1333, 1000) if right is None else (480, 158)
    if any(array.shape != expected for array in (a, b)):
        raise ValueError(f"expected {expected[1]} by {expected[0]} pixels")
    dx, dy = (0, 0) if right is None else (100, 580)
    for x1, x2, y1, y2 in [(150, 212, 620, 811), (153, 214, 845, 1021)]:
        region = np.s_[y1 - dy:y2 + 1 - dy, x1 - dx:x2 + 1 - dx]
        yield y1, np.diff(a[region], axis=0), np.diff(np.fliplr(b)[region], axis=0)


def correlation(a, b):
    if a.std() == 0 or b.std() == 0:
        raise ValueError("flat image patch has no correlation")
    return np.corrcoef(a.flatten(), b.flatten())[0, 1]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", help="aisle image or left crop")
    parser.add_argument("right", nargs="?", help="right crop, if using crops")
    args = parser.parse_args()
    for row, one, two in patches(args.image, args.right):
        print(f"y={row:3d}  mirror {correlation(one, two):+.4f}  "
              f"unaltered {correlation(one, np.fliplr(two)):+.4f}  "
              f"one row off {correlation(one[1:], two[:-1]):+.4f}")

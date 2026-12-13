"""Dark-band limits in the three S01 sources, independent of 3D model widths.

No source images required. Optionally supply one or more originals in any
order to check the SHA-256, monochrome threshold and all the stored spans.
"""

from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
from measure_yibin_gym_ribs import (
    camera32,
    camera50,
    camera58,
    Y32,
    Y50_LEFT,
    Y50_RIGHT,
    Y58,
    HALF,
)

# Read each horizontal line through the sample defined in the corresponding
# trace. Boundaries between bright and dark pixel centres sit at half pixels.
HASHES = [
    "54c1a36d0ef9033bab40d96232368d6fd79a6b1685ac5eb507f053598325b2da",
    "2a59147ba4f3c6dc6db48727551f668936f2c40f98bacb8763b14e98eaf88823",
    "2a59147ba4f3c6dc6db48727551f668936f2c40f98bacb8763b14e98eaf88823",
    "d48e1bac1cd803c39dc7e54ab5944524a26aa0486db67a1cc219c19a420dc68f",
]
LIMITS = [
    [
        (466.5, 475.5),
        (462.5, 471.5),
        (459.5, 467.5),
        (457.5, 464.5),
        (482.5, 495.5),
        (482.5, 492.5),
        (479.5, 488.5),
        (475.5, 485.5),
        (508.5, 518.5),
        (504.5, 519.5),
        (501.5, 511.5),
        (497.5, 508.5),
        (531.5, 541.5),
        (528.5, 541.5),
        (525.5, 537.5),
        (521.5, 534.5),
        (563.5, 577.5),
        (559.5, 575.5),
        (559.5, 572.5),
        (559.5, 571.5),
        (593.5, 609.5),
        (591.5, 607.5),
        (589.5, 604.5),
        (586.5, 601.5),
        (581.5, 597.5),
        (624.5, 638.5),
        (623.5, 638.5),
        (620.5, 638.5),
        (618.5, 636.5),
    ],
    [
        (179.5, 245.5),
        (106.5, 171.5),
        (0.5, 82.5),
        (297.5, 360.5),
        (235.5, 292.5),
        (139.5, 209.5),
    ],
    [
        (3426.5, 3475.5),
        (3500.5, 3550.5),
        (3590.5, 3646.5),
        (3531.5, 3586.5),
        (3610.5, 3668.5),
        (3705.5, 3781.5),
    ],
    [
        (782.5, 796.5),
        (790.5, 804.5),
        (770.5, 815.5),
        (813.5, 828.5),
        (818.5, 834.5),
        (813.5, 827.5),
        (820.5, 835.5),
        (830.5, 845.5),
        (844.5, 860.5),
        (849.5, 865.5),
        (915.5, 933.5),
        (924.5, 941.5),
        (934.5, 952.5),
        (948.5, 968.5),
        (954.5, 974.5),
        (954.5, 974.5),
        (962.5, 982.5),
        (972.5, 993.5),
        (988.5, 1010.5),
        (994.5, 1015.5),
    ],
]


def verify(path):
    from PIL import Image

    digest = sha256(path.read_bytes()).hexdigest()
    data = np.asarray(Image.open(path).convert("L"))
    if digest not in HASHES:
        raise ValueError(f"Unknown reference {path}")
    for h, lines, spans in zip(HASHES, (Y32, Y50_LEFT, Y50_RIGHT, Y58), LIMITS):
        if h != digest:
            continue
        for (u, v), expected in zip(
            [p for line in lines for p in line], spans, strict=True
        ):
            row = data[v]
            left = right = int(u)
            while left > 0 and row[left] < 138:
                left -= 1
            while right < len(row) - 1 and row[right] < 138:
                right += 1
            assert expected == (left + 0.5, right - 0.5), (
                path,
                u,
                v,
                expected,
                left,
                right,
            )


def infer(label, cam, side, lines, limits):
    eye, mat, _ = cam
    widths = []
    for (_, v), (left, right) in zip(
        [p for line in lines for p in line], limits, strict=True
    ):
        # A band touches the left border in Y50. The Y58d sample at y=178
        # spans an intersection with a crossbar. Retain both raw readouts.
        if left <= 0.5 or (label == "Y58d" and v == 178 and right - left > 30):
            continue

        def position(u):
            ray = np.linalg.solve(mat, [u, v, 1])
            p = eye + ray * ((side * HALF - eye[1]) / ray[1])
            return p[0] - 0.275 * p[2]

        widths.append(abs(position(right) - position(left)))
    print(
        label,
        len(widths),
        "median, Q1, Q3 (m)",
        np.percentile(widths, [50, 25, 75]).round(3),
    )
    return widths


if __name__ == "__main__":
    for file in sys.argv[1:]:
        verify(Path(file))
    values = []
    for args, spans in zip(
        [
            ("Y32", camera32(), 1, Y32),
            ("Y50L", camera50(), 1, Y50_LEFT),
            ("Y50R", camera50(), -1, Y50_RIGHT),
            ("Y58d", camera58(), -1, Y58),
        ],
        LIMITS,
        strict=True,
    ):
        values.extend(infer(*args, spans))
    print(
        "combined",
        len(values),
        "median, Q1, Q3 (m)",
        np.percentile(values, [50, 25, 75]).round(3),
    )

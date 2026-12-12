"""Y08 night library photo. Input pixels manually picked, origin is top left.
Uses equally spaced aperture pattern along projected height as relative scale.
The affine vertical approximation neglects mast tilt and lens distortion.
"""

from itertools import product
import numpy as np

picks = {
    326: [72, 80, 88, 97, 105, 113, 122, 130, 137],
    332: [73, 81, 89, 97, 105, 113, 122, 130, 137],
    340: [84, 92, 99, 107, 116, 123, 131, 139, 148, 156],
    404: [140, 147, 153, 160, 166, 173, 179, 186, 193, 199, 207, 213],
    408: [141, 147, 154, 160, 166, 173, 180, 186, 192, 198],
    418: [153, 160, 165, 171, 177, 184, 190, 196, 203, 209],
}


def solve():
    steps = {x: np.polyfit(range(len(p)), p, 1)[0] for x, p in picks.items()}
    slope, bias = np.polyfit(list(steps), list(steps.values()), 1)
    vp = -bias / slope
    return steps, vp


def rectify(v, x0, x1, A, B):
    def unproject(x):
        return (x - x0) / (x1 - x0) * (v - x1) / (v - x)

    return np.array([unproject(A), unproject(B), unproject(B) - unproject(A)])


if __name__ == "__main__":
    steps, v = solve()
    print("Step px", steps, "V estimated x", v)
    print("Coordinates normalized s=0 near; s=1 far; span")
    print("Image", rectify(v, 303, 434, 345, 390))
    print("Model", np.array([29 - 13.5, 29 + 6.1, 13.5 + 6.1]) / 58)
    vals = np.array(
        [
            rectify(*args)
            for args in product(
                [600, 800], [301, 305], [432, 436], [343, 347], [388, 392]
            )
        ]
    )
    print("Bounds per sweep", vals.min(axis=0), vals.max(axis=0))

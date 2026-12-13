"""用 Y58b 双选会 (554×312) 与 Y58a 体育课 (850×566) 检查 S01 窗距。
依赖 NumPy 与 SciPy。图像从左上角起算，楼层相对标高单位为米。
只有窗口和外框的可见中心线作几何控制，侧墙端点独立留作检查。"""

import numpy as np
from scipy.optimize import least_squares

# y z w h 取自 src/yibin_gym.py, 屏幕取黑色外框。其前凸量和径向畸变暂忽略。
dims = [(0, 13.46, 11.32, 1.21), (0, 8.97, 8.32, 4.72), (0, 4.436, 10.81, 2.17)]
for z, h in ((13.41, 1.25), (8.28, 1.58), (4.84, 1.24)):
    for s in (-1, 1):
        dims.append((s * 11.58, z, 4.22, h))
# 左、右、上、下。下长窗被蓝背景遮去下半，v=-1略过。每边取中点。
fair = [
    (240, 331, 68, 79),
    (252.5, 317.5, 91, 128),
    (242, 328, 136, -1),
    (176, 210, 69, 80),
    (361, 395, 68, 79),
    (176.5, 210, 108, 121),
    (360, 394, 108, 121),
    (177.5, 211, 136, 146),
    (359.5, 393, 136, 146),
]
sport = [
    (302, 599, 21, 55),
    (345, 557, 92, 214),
    (310, 595, 241, 300),
    (92, 203, 24, 58),
    (700, 814, 16, 50),
    (92, 205, 151, 192),
    (700, 815, 144, 186),
    (92, 205, 243, 277),
    (701, 816, 238, 271),
]


def fit(observed, scale, cx, cy):
    # Horizontal centre coordinates and heights are in the media wall plane.
    world, pixels = [], []
    for (x, y, w, h), (a, b, c, d) in zip(dims, observed, strict=True):
        if d != -1:
            world.extend([(x - w / 2, y), (x + w / 2, y), (x, y - h / 2)])
            pixels.extend([(a, (c + d) / 2), (b, (c + d) / 2), ((a + b) / 2, d)])
        world.append((x, y + h / 2))
        pixels.append(((a + b) / 2, c))

    homogeneous = np.column_stack([world, np.ones(len(world))])

    def matrix(parameters):
        return np.append(parameters, 1.0).reshape(3, 3)

    def error(parameters):
        points = homogeneous @ matrix(parameters).T
        return (points[:, :2] / points[:, 2:] - pixels).flatten()

    result = least_squares(error, [scale, 0, cx, 0, -scale, cy, 0.0, 0.0])
    if not result.success:
        raise RuntimeError(result.message)
    return matrix(result.x), np.sqrt(np.mean(result.fun**2)), len(pixels)


def unproject(H, u, v):
    row = np.linalg.solve(H, [u, v, 1.0])
    return row[:2] / row[2]


def model_width(height):
    # Historical R54 baseline. The updated curtain wall is deliberately excluded.
    return 2 * (25.5 - 1.48 - 0.126 * (22.6 - (5.10 + height)))


if __name__ == "__main__":
    H, rms, count = fit(fair, 8, 285, 180)
    print(f"Y58b {count} controls, per-coordinate RMS {rms:.2f} px")
    # Independent of the window fit, still conditional on the existing screen size.
    for left, right, v in [(91, 483, 55), (93, 480, 110), (95, 478, 155)]:
        lo, hi = unproject(H, left, v), unproject(H, right, v)
        z = (hi[1] + lo[1]) / 2
        print(
            f"row {v:3d} height {z:5.2f}, inferred width {hi[0] - lo[0]:.2f}, R54 model {model_width(z):.2f} m"
        )
    _, rms, count = fit(sport, 26, 450, 385)
    print(f"Y58a {count} controls, per-coordinate RMS {rms:.2f} px")

"""复核 S01 四层横梃的标高，所有读值相对球场地面。

python tools/measure_yibin_gym_transoms.py
使用斜梃脚本的相机和竖直侧面。照片原点在左上角，均用原尺寸。
"""

import numpy as np

from measure_yibin_gym_ribs import HALF, camera32, camera50, camera58, court

# 从下往上。Y32 是 court.along_x 参与估计灭点的四组端点，
# 可复算在同套机位下的间距，但不能用它们独立检验该机位。
Y32 = [[p[:2], p[2:]] for p in reversed(court.along_x[:4])]
Y50_LEFT = [
    [(175, 2177.5), (240, 2168.5)],
    [(50, 1954), (207, 1955), (314, 1955.5)],
    [(145, 1730.5), (266, 1745.5)],
    [(110, 1500.5), (207, 1524), (314, 1550), (342, 1557)],
]
Y50_RIGHT = [
    [(3540, 2020), (3642, 2023.5), (3762, 2027)],
    [(3540, 1804), (3566, 1799.5), (3668, 1789)],
    [(3566, 1575), (3590, 1568), (3668, 1549)],
    [(3566, 1348.5), (3590, 1337.5)],
]
Y58 = [
    [(780, 280.5), (847, 282), (907, 284), (950, 285), (985, 285.5)],
    [(780, 230), (867, 228), (942, 226), (971, 225)],
    [(787, 179), (820, 176.5), (847, 174), (916, 169), (1004, 161.5)],
    [(780, 128.5), (847, 119.5), (916, 110.5), (950, 106), (985, 101.5)],
]


def levels(name, camera, side, bars):
    eye, matrix, _ = camera
    heights = []
    for bar in bars:
        samples = []
        for u, v in bar:
            ray = np.linalg.solve(matrix, [u, v, 1])
            distance = (side * HALF - eye[1]) / ray[1]
            if distance <= 0:
                raise ValueError("横梃须在镜头前方")
            samples.append(eye[2] + ray[2] * distance)
        heights.append(np.mean(samples))
    print(f"{name} Y sign {side:+d}, levels (m)", " ".join(f"{z:.3f}" for z in heights))
    return np.diff(heights)


if __name__ == "__main__":
    c50 = camera50()
    intervals = [
        levels("Y32", camera32(), 1, Y32),
        levels("Y50 L", c50, 1, Y50_LEFT),
        levels("Y50 R", c50, -1, Y50_RIGHT),
        levels("Y58d R", camera58(), -1, Y58),
    ]
    print(
        f"12 intervals (m), mean {np.mean(intervals):.3f}, median {np.median(intervals):.3f}, range {np.min(intervals):.3f}..{np.max(intervals):.3f}"
    )

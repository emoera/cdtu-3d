"""用三个机位区分 S01 侧窗外倾和沿场边的斜梃。

python tools/measure_yibin_gym_ribs.py
依赖 NumPy、SciPy，无需下载原图。手读值用原图的左上角为原点。
三组相机均独立求解，最后才按同一假设与场边内皮相交。
局部 X 指向媒体墙，Y 指向东北，Z 从球场地面起算。
"""

from contextlib import redirect_stdout
from io import StringIO
from math import atan2, hypot
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

from measure_yibin_wall_edge import CORNERS, dims, fit as window_fit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import yibin_gym as gym  # noqa: E402

# 复用两组球场标线相机。这两个脚本在导入时会输出各自的中间量。
with redirect_stdout(StringIO()), np.printoptions():
    import measure_yibin_gym_court as court
    import measure_yibin_gym_wall as wall

HALF = 24.60  # 由 Y58d 右端、Y58b 两端的木墙接缝估算，只用于试算。
AT_Z = 8.0

# Y32 00:32.5，640×360。面向看台的画面右侧即 +Y。避开立柱和网带。
# 窗梃从远到近。第 5 根的下端被白柱遮挡，Z=8 m 略超出所测区间。
Y32 = [
    [(471, 138), (467, 164), (463.5, 190), (460.5, 218)],
    [(490.5, 138), (487.5, 164), (483.5, 190), (480, 218)],
    [(513, 138), (510.5, 164), (507, 190), (503, 218)],
    [(537, 147), (535, 164), (531.5, 190), (528, 218)],
    [(570.5, 98), (568, 116), (566, 138), (565.5, 147)],
    [(601.5, 98), (599.5, 116), (597, 138), (594, 164), (589.5, 205)],
    [(632, 124), (631.5, 138), (629.5, 164), (627.5, 180)],
]

# Y50 第 1 图，4000×3000。面向媒体墙。每列沿同一根斜梃追踪。
Y50_LEFT = [
    [(214, 1420), (139, 1600), (42, 1820)],
    [(329, 1420), (264, 1600), (175, 1820)],
]
Y50_RIGHT = [
    [(3451, 1420), (3525, 1600), (3618, 1820)],
    [(3559, 1420), (3639, 1600), (3744, 1820)],
]

# 春季双选会 Y58d，1024×682。面向媒体墙右侧，避开白柱，跳过两个轴位。
Y58 = [
    [(789.5, 96), (797.5, 133), (807.5, 178), (821.5, 248), (826.5, 273)],
    [(820.5, 96), (828, 133), (837.5, 178), (852.5, 248), (858, 273)],
    [(924.5, 96), (933.5, 133), (943.5, 178), (959, 248), (965, 273)],
    [(964.5, 96), (973.5, 133), (983, 178), (1000, 248), (1005, 273)],
]


def camera32(fitted=False):
    # court.matrix 的局部轴为 Y, -X, Z
    if fitted:
        q = court.q
        eye = np.array([q[4] - 31, q[5], q[7]])
    else:
        eye = np.array(gym.Y32_EYE)
        x, y, z = np.subtract(gym.Y32_AIM, eye)
        q = (gym.Y32_LENS * 640 / 36, atan2(y, -x), atan2(z, hypot(x, y)), 0)
    axes = np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]])
    return eye, court.matrix(q) @ axes, q[0]


def camera50(fixed=None):
    if fixed is None:
        p = least_squares(wall.errors, wall.initial).x
    else:
        fixed_fit = least_squares(
            lambda v: wall.errors(np.r_[fixed, v]), wall.initial[1:]
        )
        p = np.r_[fixed, fixed_fit.x]
    m, c = wall.camera(p)
    # 同 measure_yibin_gym_wall 的木墙脚六点，读点画布缩放率 0.45。
    feet = []
    for u, v in [
        (120, 1073),
        (457, 1057),
        (693, 1046),
        (967, 1035),
        (1240, 1024),
        (1571, 1008),
    ]:
        ray = np.linalg.solve(m, [u / 0.45, v / 0.45, 1.0])
        feet.append(c - ray * c[2] / ray[2])
    mid = (feet[0][0] + feet[-1][0]) / 2
    end = np.mean(feet, axis=0)[1]
    # wall.camera 的局部轴为 -Y, X, Z
    eye = np.array([gym.WALL + c[1] - end, mid - c[0], c[2]])
    axes = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]])
    return eye, m @ axes, p[0]


def lens(f):
    return np.array([[f, 0, 512], [0, f, 341], [0, 0, 1]])


def pose(p):
    return lens(p[0]) @ Rotation.from_rotvec(p[1:4]).as_matrix(), p[4:]


def camera58():
    # 以窗洞单应矩阵作初值，再按正交相机重拟合。未用大屏或梃位。
    world, pixels = [], []
    for i, ((x, z, w, h), corners) in enumerate(zip(dims, CORNERS, strict=True)):
        if i == 1:
            continue
        for (a, b), pt in zip(
            ((-1, 1), (1, 1), (1, -1), (-1, -1)), corners, strict=True
        ):
            if pt is not None:
                world.append([x + a * w / 2, z + b * h / 2, 0])
                pixels.append(pt)
    f0 = 850.0
    init = np.linalg.solve(lens(f0), window_fit()[0])
    init /= np.linalg.norm(init[:, :2], axis=0).mean()
    a, b, trans = init.T
    rot = Rotation.from_matrix(np.column_stack((a, b, np.cross(a, b))))
    guess = np.r_[f0, rot.as_rotvec(), rot.inv().apply(-trans)]

    def residual(q):
        m, c = pose(q)
        pred = (np.array(world) - c) @ m.T
        return (pred[:, :2] / pred[:, 2:] - pixels).ravel()

    result = least_squares(residual, guess)
    if not result.success:
        raise RuntimeError(result.message)
    print(
        f"Y58d {len(world)} corners, per-coordinate RMS {np.sqrt(np.mean(result.fun**2)):.3f} px"
    )
    m, c = pose(result.x)
    # 窗墙平面坐标向右、向上、朝看台，分别对应 -Y, Z, -X。
    eye = np.array([gym.WALL - c[2], -c[0], c[1]])
    axes = np.array([[0, -1, 0], [0, 0, 1], [-1, 0, 0]])
    return eye, m @ axes, result.x[0]


def estimate(name, camera, side, ribs, *, gaps=None, half=HALF, outward=0):
    eye, matrix, f = camera
    slopes, centres = [], []
    for rib in ribs:
        pts = []
        for u, v in rib:
            ray = np.linalg.solve(matrix, [u, v, 1])
            # 斜梃背后的试算平面 side*Y = half + outward*Z
            dist = (half + outward * eye[2] - side * eye[1]) / (
                side * ray[1] - outward * ray[2]
            )
            if dist <= 0:
                raise ValueError("试算点落在镜头后方")
            pts.append(eye + dist * ray)
        x, _, z = np.array(pts).T
        slope, x0 = np.polyfit(z, x, 1)
        slopes.append(slope)
        centres.append(x0 + slope * AT_Z)
    pitch = np.abs(np.diff(centres)) / (1 if gaps is None else gaps)

    def show(vals):
        return " ".join(f"{v:+.3f}" for v in vals)

    print(f"{name} Y sign {side:+d}, f {f:.2f} px, {sum(map(len, ribs))} points")
    print("dX/dZ", show(slopes), f"mean {np.mean(slopes):+.3f}")
    print("X at 8 m", show(centres))
    print("pitch", show(pitch), f"mean {np.mean(pitch):.3f}")


if __name__ == "__main__":
    print(f"Assumed vertical side faces at |Y|={HALF:.2f} m")
    estimate("Y32", camera32(), 1, Y32)
    c50 = camera50()
    estimate("Y50 L", c50, 1, Y50_LEFT)
    estimate("Y50 R", c50, -1, Y50_RIGHT)
    estimate("Y58d R", camera58(), -1, Y58, gaps=[1, 3, 1])
    print("Camera sensitivity, unchanged side faces")
    estimate("Y32 fitted roll", camera32(True), 1, Y32)
    for focal in (2050, 2180):
        c50 = camera50(focal)
        estimate("Y50 L", c50, 1, Y50_LEFT)
        estimate("Y50 R", c50, -1, Y50_RIGHT)
    print("Separate Y32 check with the R49 splayed face")
    estimate("Y32 old face", camera32(), 1, Y32, half=21.815, outward=0.126)

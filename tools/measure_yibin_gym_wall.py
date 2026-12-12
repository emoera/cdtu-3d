"""以微头条第 1 图的羽毛球线建立地面坐标。只作建模比例测试。
运行 python tools/measure_yibin_gym_wall.py。依赖 numpy、scipy。像素为左上角原点。
"""

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

np.set_printoptions(precision=2, suppress=True)
# 中间第二排球场，假定 13.40 x 6.10 m，向画面右为 x，向木墙为 y，地面 z=0。
# x y z u v。u v 用 4000 x 3000 原图。x=-1.98 短发球线，±5.94 双打后发球线，+6.7 底线。
lines = np.array(
    [
        [-1.98, 3.05, 0, 1603, 2447],
        [5.94, 3.05, 0, 2291, 2419],
        [6.7, 3.05, 0, 2358, 2416],
        [-1.98, -3.05, 0, 1475, 2611],
        [5.94, -3.05, 0, 2385, 2569],
        [6.7, -3.05, 0, 2475, 2565],
        [-5.94, 3.05, 0, 1260, 2460],
    ]
)


def camera(p):
    f = p[0]
    k = np.array([[f, 2000, 0], [0, 1500, -f], [0, 1, 0]])
    return k @ Rotation.from_rotvec(p[4:]).as_matrix(), p[1:4]


def errors(p):
    mat, eye = camera(p)
    data = (lines[:, :3] - eye) @ mat.T
    return (data[:, :2] / data[:, 2:] - lines[:, 3:]).flatten()


initial = np.array([2100.0, 2.8, -22.8, 5.4, -0.21, -0.039, 0.004])


def calc(f):
    if f is None:
        p = least_squares(errors, initial).x
    else:
        p = np.r_[f, least_squares(lambda q: errors(np.r_[f, q]), initial[1:]).x]
    mat, eye = camera(p)
    inverse = np.linalg.inv(mat)

    def hit(uv, i=2, h=0):
        ray = inverse @ np.r_[np.array(uv) / 0.45, 1]
        return eye + ray * ((h - eye[i]) / ray[i])

    # 墙与球场地坪的交线，以下手工读取自等比例 1800×1350 预览图。
    foot = np.array(
        [hit(uv) for uv in ((120, 1073), (457, 1057), (693, 1046), (967, 1035), (1240, 1024), (1571, 1008))]
    )
    y0 = np.mean(foot[:, 1])

    def rectangle(a, b):
        lo, hi = [hit(uv, 1, y0) for uv in (a, b)]
        return np.round([hi[0] - lo[0], lo[2] - hi[2], hi[2]], 2)

    top = np.array([hit(uv, 1, y0) for uv in ((184, 625), (844, 598), (1491, 566))])
    print(
        "相机焦距像素、地面坐标与镜头相对高度、重投影每轴 RMS 像素",
        np.round(p[0], 1),
        eye,
        np.sqrt(np.mean(errors(p) ** 2)).round(1),
    )
    print(
        "木墙脚净宽、木墙顶遮断处距地、镜头至木墙法向距离",
        np.round([foot[-1, 0] - foot[0, 0], np.mean(top[:, 2]), y0 - eye[1]], 2),
    )
    for name, a, b in [
        ("屏", (731, 723), (958, 839)),
        ("屏下长窗", (693, 882), (1004, 934)),
        ("左大门", (457, 988), (523, 1054)),
        ("上中央窗", (687, 650), (994, 669)),
        ("左上窗", (470, 661), (585, 690)),
        ("左中窗", (465, 791), (580, 832)),
        ("左下窗", (456, 894), (578, 925)),
    ]:
        print(name, "宽高底", rectangle(a, b))
    print(
        "相邻两排右双打发球线控制点",
        np.array([hit(np.array(uv) * 0.45) for uv in [(2421, 2634), (2517, 2780)]]),
    )


if __name__ == "__main__":
    # 无锁焦距解与其附近两组重算，均假设主点在图心、正方像素、无额外径向畸变，结果不是置信区间。
    for f in (None, 2050, 2180):
        calc(f)

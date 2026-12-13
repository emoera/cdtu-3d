"""S01 春季双选会图的右侧木墙接缝。原点为左上，单位为像素。

python tools/measure_yibin_wall_edge.py [Y58d.jpg]

无照片时按下列角点和接缝读数复算。可选图片用于核对红蓝通道差。
比例采用 measure_yibin_media_wall 的八个窗洞，不使用屏幕和墙角拟合。
"""

from hashlib import sha256
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

from measure_yibin_media_wall import dims, model_width

DIGEST = "d48e1bac1cd803c39dc7e54ab5944524a26aa0486db67a1cc219c19a420dc68f"
# 顺序与 dims 相同，从左上顺时针。下长窗底部被背景板遮挡，左上短窗顶边出画。
CORNERS = [
    [(328, 17), (541, 62), (541, 88), (328, 48)],
    [(364, 92), (515, 115), (514, 212), (363, 203)],
    [(334, 228), (534, 235), None, None],
    [None, None, (235, 31), (113, 9)],
    [(597, 74), (652, 86), (652, 108), (597, 99)],
    [(116, 116), (237, 129), (237, 171), (116, 162)],
    [(595, 170), (650, 176), (650, 204), (595, 200)],
    [(118, 219), (239, 224), (239, 257), (119, 256)],
    [(593, 238), (648, 240), (648, 263), (593, 262)],
]
EDGE = np.array([(767.5, 132), (767.5, 180), (763.5, 230), (762.5, 282)])
CENTER = np.array([512, 341])


def sample(image):
    from PIL import Image

    if sha256(image.read_bytes()).hexdigest() != DIGEST:
        raise ValueError(
            "图像指纹不匹配，请用 references/yibin-interior-frames.csv 中的 Y58d"
        )
    with Image.open(image) as frame:
        rgb = np.asarray(frame.convert("RGB"), dtype=float)
    # 木板偏暖，窗边接近中性。以红减蓝，寻找向右下降最大的相邻两列。
    chroma = rgb[:, :, 0] - rgb[:, :, 2]
    for u, v in EDGE:
        band = chroma[int(v) - 7 : int(v) + 8, 750:778]
        edge = np.median(np.diff(band, axis=1).argmin(axis=1) + 750.5)
        print(f"row {v:.0f} median edge {edge:.1f} px")
        if edge != u:
            raise ValueError(f"Expected edge {u} at row {v}, found {edge}")


def project(matrix, points):
    projected = np.column_stack((points, np.ones(len(points)))) @ matrix.T
    return projected[:, :2] / projected[:, 2:]


def offset(points, k):
    # 仅用于检查结论对镜头畸变的敏感性，未知的相机主点暂取画布中心。
    r = points - CENTER
    return r * (r * r).sum(axis=1, keepdims=True) / 512**2 * k


def fit(radial=False, omit=None):
    world, photo = [], []
    for index, ((x, z, w, h), corners) in enumerate(zip(dims, CORNERS, strict=True)):
        if index in (1, omit):
            continue
        for (a, b), point in zip(
            ((-1, 1), (1, 1), (1, -1), (-1, -1)), corners, strict=True
        ):
            if point is not None:
                world.append((x + a * w / 2, z + b * h / 2))
                photo.append(point)

    def matrix(params):
        return np.append(params[:8], 1.0).reshape(3, 3)

    def residual(params):
        predicted = project(matrix(params), world)
        if radial:
            predicted += offset(predicted, params[8])
        return (predicted - photo).ravel()

    start = [18.0, 0.0, 440.0, 0.0, -22.0, 335.0, 0.015, 0.0] + (
        [0.0] if radial else []
    )
    result = least_squares(residual, start)
    if not result.success:
        raise RuntimeError(result.message)
    return (
        matrix(result.x),
        (result.x[-1] if radial else 0.0),
        np.sqrt(np.mean(result.fun**2)),
        len(photo),
    )


def recover(matrix, k, points):
    pixels = np.array(points, dtype=float)
    for _ in range(8 if k else 0):
        pixels = points - offset(pixels, k)
    return project(np.linalg.inv(matrix), pixels)


def main():
    if len(sys.argv) > 1:
        sample(Path(sys.argv[1]))
    for radial in (False, True):
        matrix, k, rms, n = fit(radial)
        xz = recover(matrix, k, EDGE)
        print(f"Y58d {n} corners, per-coordinate RMS {rms:.3f} px, k {k:.4f}")
        for (_, v), (x, z) in zip(EDGE, xz, strict=True):
            scale = model_width(z) * 0.5
            print(
                f"row {v:.0f} z {z:.2f} m, right half {x:.2f}, R54 model {scale:.2f}, delta {x - scale:+.2f} m"
            )
        screen = recover(matrix, k, np.array(CORNERS[1]))
        width = screen[[1, 2], 0].mean() - screen[[0, 3], 0].mean()
        height = screen[:2, 1].mean() - screen[2:, 1].mean()
        print(f"Held-out screen {width:.2f} x {height:.2f} m")
    lower = []
    for omitted in range(len(dims)):
        if omitted == 1:
            continue
        matrix, k, _, _ = fit(omit=omitted)
        x, z = recover(matrix, k, EDGE)[-1]
        lower.append(x - model_width(z) * 0.5)
    print(
        f"Leave one window out, row 282, delta {min(lower):+.2f} to {max(lower):+.2f} m"
    )


if __name__ == "__main__":
    main()

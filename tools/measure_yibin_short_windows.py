"""S01 报告屏左右中排短窗可见等距暗线的横向比较。相机朝向屏幕。
原图左上角为原点。复算仅需 Python 3。给定本地图片路径可用 Pillow 复查亮度。
python tools/measure_yibin_short_windows.py
python tools/measure_yibin_short_windows.py Y58a.jpg Y50-1.jpg Y50-4.jpg
"""

from statistics import mean
import sys
from hashlib import sha256
from pathlib import Path

# 图、窗端、暗线、图中水平方向的取样条带 [起始行,终止行)
DATA = [
    ("2023 L", 93, 203, (131, 156, 181), ((154, 166), (170, 182), (180, 190))),
    (
        "2026 L",
        1037,
        1289,
        (1126, 1185, 1244),
        ((1768, 1786), (1786, 1804), (1804, 1822)),
    ),
    ("2026b L", 817, 1196, (953, 1039, 1127), ((1100, 1140), (1140, 1180))),
    (
        "2026b R",
        2991,
        3420,
        (3074, 3157, 3242, 3324),
        ((1050, 1070), (1070, 1090), (1090, 1110)),
    ),
    ("2023 R", 702, 814, (713, 735, 757, 779), ((150, 163),)),
]
SOURCES = {
    "2023": "0f2d99d4f167653f0cec0f1be1283cff3577e765ffc31097eb4d64711cc4f7f1",
    "2026": "2a59147ba4f3c6dc6db48727551f668936f2c40f98bacb8763b14e98eaf88823",
    "2026b": "0945fc9cbec37fcd6c23a5930e1c0bcd6e3e354fd7bc647c98e770343912042f",
}


def norm(left, right, marks):
    return [(x - left) / (right - left) for x in marks]


def spacing(left, right, marks):
    return (marks[-1] - marks[0]) / (len(marks) - 1) / (right - left)


def main():
    images = {}
    for name, fn in zip(SOURCES, sys.argv[1:]):
        from PIL import Image

        if sha256(Path(fn).read_bytes()).hexdigest() != SOURCES[name]:
            raise ValueError(f"Wrong image for {name}")
        images[name] = Image.open(fn).convert("L")
    for tag, left, right, marks, windows in DATA:
        print(
            tag,
            "frame",
            left,
            right,
            "lines",
            marks,
            "ratios",
            [round(ratio, 4) for ratio in norm(left, right, marks)],
        )
        s = spacing(left, right, marks)
        lower = (marks[-1] - marks[0] - 4) / (len(marks) - 1) / (right - left + 4)
        upper = (marks[-1] - marks[0] + 4) / (len(marks) - 1) / (right - left - 4)
        print(" step / width", round(s, 4), "if ±2px", round(lower, 4), round(upper, 4))
        img = images.get(tag.split()[0])
        if img:
            for top, bottom in windows:

                def brightness(x):
                    return mean(img.getpixel((x, y)) for y in range(top, bottom))

                print(
                    " min columns",
                    top,
                    bottom,
                    [min(range(a - 3, a + 4), key=brightness) for a in marks],
                )
    left0 = norm(*DATA[0][1:4])
    left1 = norm(*DATA[1][1:4])
    print("Left mean positions", [round((x + y) / 2, 4) for x, y in zip(left0, left1)])
    print(
        "Left max difference", round(max(abs(x - y) for x, y in zip(left0, left1)), 4)
    )
    print("R42 step / width", 1 / round(4.22 / 1.4))


if __name__ == "__main__":
    main()

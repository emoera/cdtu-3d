"""Generate original, illustrative dining prints from the Y44/5 colour layout.

Run with Pillow and NotoSansCJK-Bold.ttc (OFL, see assets/fonts/OFL.txt).
No photograph pixels, institutional logos, prices, schedules or notices.
The two ancient quotations are examples, not transcriptions.
"""

from functools import lru_cache
from math import cos, pi, sin
from pathlib import Path
from random import Random
import sys

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1] / "assets/stationery/dining-print.png"
S = 2


def make(font_path):
    sheet = Image.new("RGB", (1024 * S, 1536 * S), "#f3f0dc")
    draw = ImageDraw.Draw(sheet)
    rand = Random(44)

    @lru_cache(None)
    def face(size):
        return ImageFont.truetype(font_path, S * size, index=2)

    def rect(x, y, w, h, ink, radius=0):
        draw.rounded_rectangle(
            (x * S, y * S, (x + w) * S, (y + h) * S), radius * S, ink
        )

    def ellipse(x, y, a, b, ink):
        draw.ellipse(((x - a) * S, (y - b) * S, (x + a) * S, (y + b) * S), ink)

    def words(x, y, label, size, ink):
        draw.text((x * S, y * S), label, font=face(size), fill=ink, anchor="mm")

    def grain(x, y, angle, a, b, ink):
        points = []
        for i in range(20):
            t = i * pi / 10
            u, v = a * sin(t), b * cos(t)
            points.append(
                (
                    (x + u * cos(angle) - v * sin(angle)) * S,
                    (y + v * cos(angle) + u * sin(angle)) * S,
                )
            )
        draw.polygon(points, fill=ink)

    # Two vertically set couplets between green bands. Top row, right to left.
    for i, lines in enumerate(
        (("谁知盘中餐", "粒粒皆辛苦"), ("一粥一饭当思来处不易", "半丝半缕恒念物力维艰"))
    ):
        x = 256 + i * 512
        ink = ("#0d775c", "#137065")[i]
        rect(x - 250, 6, 500, 668, "#f3f1df")
        rect(x - 232, 25, 464, 626, ink)
        rect(x - 230, 27, 460, 622, "#f4f7e9")
        for y in (26, 588):
            rect(x - 231, y, 462, 62, ink)
            for k in range(11):
                for s in (-1, 1):
                    grain(x + s * (71 + k * 14), y + 29, -0.68, 7.8, 3.2, "#459475")
        words(x, 55, ("惜  粮", "勤  俭")[i], 27, "#f6f5de")
        words(x, 616, ("悯农", "治家格言")[i], 19, "#d5e6d3")
        for u, line in zip((48, -48), lines):
            for j, c in enumerate(line):
                words(
                    x + u,
                    337 + (j - len(line) * 0.5 + 0.5) * (80 if not i else 44),
                    c,
                    54 if not i else 38,
                    "#203c32",
                )
        rect(x - 130, 464, 26, 54, "#aa4933", 2)
        for j, c in enumerate("节用"):
            words(x - 117, 476 + j * 23, c, 19, "#faeedb")

    # A cream poster and a green one on the other sides of the piers.
    for i, title in enumerate(("光盘行动", "珍惜粮食")):
        x, y = 256 + 512 * i, 680
        page = ("#f5efcd", "#1a7857")[i]
        title_ink = ("#513e2b", "#ffefb8")[i]
        accent = ("#6d8a3c", "#e9b850")[i]
        rect(x - 250, y + 6, 500, 668, page)
        for t in (31, 37, 642, 648):
            rect(x - 222, y + t, 444, 2, accent)
        for k in range(120):
            grain(
                x + rand.uniform(-210, 210),
                y + rand.uniform(50, 630),
                rand.uniform(-2, 2),
                rand.uniform(3, 8),
                2.6,
                ("#eee6be", "#227e59")[i],
            )
        words(x, y + 133, title, 76, title_ink)
        words(
            x,
            y + 208,
            ("谁知盘中餐，粒粒皆辛苦", "一粥一饭，当思来处不易")[i],
            26,
            title_ink,
        )
        # Enamel plate, shadow, brass rim, grain of rice and chopsticks.
        cx, cy = x - 12, y + 385
        ellipse(cx + 9, cy + 8, 142, 142, ("#dacd9e", "#115840")[i])
        for rad, col in (
            (142, "#fffdfa"),
            (133, "#c8a454"),
            (131, "#faf6df"),
            (106, "#ded6c2"),
            (103, "#f4edd9"),
            (97, "#fffdfa"),
        ):
            ellipse(cx, cy, rad, rad, col)
        if i:
            for k in range(54):
                a, r = rand.uniform(0, 2 * pi), rand.uniform(2, 72)
                grain(
                    cx + r * sin(a),
                    cy + r * cos(a),
                    rand.uniform(-1, 1),
                    10,
                    5,
                    ("#c8bb90", "#ecd99f", "#e5cd8e")[k % 3],
                )
        else:
            for j in range(4):
                grain(
                    cx + 55 - j * 27, cy + 38 - 5 * (j % 2), -j * 1.17, 13, 6, "#d6b25d"
                )
        for j in range(2):
            grain(cx + 136 + 16 * j, cy, 0.29, 5, 149, "#794324")
        words(x, y + 588, "按需取餐   ·   拒绝浪费", 30, title_ink)
    # Red corner decals, matching the location and palette in Y44/5.
    for i, label in enumerate(("节约粮食", "光盘行动")):
        x = 256 + i * 512
        rect(x - 250, 1364, 500, 168, ("#a83b28", "#993326")[i])
        rect(x - 232, 1379, 464, 3, "#d8915a")
        rect(x - 232, 1514, 464, 3, "#d8915a")
        words(x, 1428, label, 62, "#ffedcb")
        words(x, 1486, "按需取餐    珍惜每一粒粮食", 22, "#f5cc94")
    return sheet.resize((1024, 1536), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    make(sys.argv[1]).save(OUT, optimize=True)

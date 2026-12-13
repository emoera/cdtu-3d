"""Regenerate the illustrative Y56 seat indices. Needs Pillow, no network.

The photograph shows a dark legend on each plate. These are model positions
for checking sight lines, not transcriptions of campus seat or room numbers.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = ROOT / 'assets/fonts/CampusNotice.otf'
OUT = ROOT / 'assets/stationery/lecture-index.png'


def atlas():
    # 17 columns from left to right as seen from the back of the room.
    # Leave the missing left block on the upper landing blank.
    image = Image.new('L', (192*17, 72*13))
    face = ImageFont.truetype(str(FONT), 42)
    pen = ImageDraw.Draw(image)
    for row in range(13):
        for col in range(17):
            if row >= 6 and col < 3:
                continue
            text = f'{row+1:02d}-{col+1:02d}'
            x, y = (col+.5)*192, (12.5-row)*72
            left, top, right, bottom = pen.textbbox((0, 0), text, font=face)
            assert right-left < 132 and bottom-top < 46
            pen.text((x-(left+right)/2, y-(top+bottom)/2), text, 255, font=face)
    return image


if __name__ == '__main__':
    atlas().save(OUT, optimize=True)

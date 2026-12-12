"""Generate a generic, non-directional door legend for the seven S01 doors.

The Y32 frame resolves the luminous plates but not the lettering.
Use only the project's bundled type subset and an original running glyph.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ASSETS = Path(__file__).resolve().parents[1] / "assets"
FONT = ASSETS / "fonts" / "CampusNotice.otf"


def make():
    ink = "#f6fff7"
    im = Image.new("RGB", (944, 286), "#008954")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((9, 9, 934, 276), radius=14, outline=ink, width=4)
    # Pictogram projecting out of an open jamb.
    d.line(((62, 229), (62, 49), (169, 49), (169, 76)), fill=ink, width=11)
    d.line(((38, 232), (120, 232)), fill=ink, width=8)
    d.ellipse((187, 58, 226, 97), fill=ink)
    d.polygon(((158, 91), (197, 99), (159, 166), (123, 151)), fill=ink)
    for path, width in (
        (((173, 101), (127, 93), (99, 130)), 15),
        (((189, 109), (210, 138), (249, 136)), 15),
        (((133, 152), (107, 188), (63, 169)), 22),
        (((150, 153), (192, 179), (223, 233)), 24),
    ):
        d.line(path, fill=ink, width=width, joint="curve")
    cn = ImageFont.truetype(str(FONT), 131)
    for i, ch in enumerate("安全出"):
        d.text((353+148*i, 106), ch, font=cn, anchor="mm", fill=ink, stroke_width=2)
    # The subset lacks the square final glyph. Draw its four strokes.
    d.rectangle((742, 57, 853, 156), outline=ink, width=14)
    for i, ch in enumerate("EXIT"):
        d.text((440+i*91, 219), ch, font=ImageFont.truetype(str(FONT), 56),
               anchor="mm", fill=ink, stroke_width=1)
    return im


if __name__ == "__main__":
    make().save(ASSETS / "stationery" / "hall-exit.png", optimize=True)

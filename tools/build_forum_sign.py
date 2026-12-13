"""Rebuild the offline Y66b/c wall lettering from Noto Serif CJK SC Bold."""
import argparse
import json
from pathlib import Path
import sys

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
import shapely as geo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from yibin_forum_sign import DATA, LINES

DEFAULT = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'


class Pen(BasePen):
    """Approximate the CFF Béziers before applying the physical stroke widths."""
    def __init__(self, glyphs):
        super().__init__(glyphs)
        self.paths = []

    def _moveTo(self, p):
        self.paths.append([p])

    def _lineTo(self, p):
        self.paths[-1].append(p)

    def _curveToOne(self, p1, p2, p3):
        p0 = self.paths[-1][-1]
        for i in range(1, 13):
            t = i/12
            s = 1-t
            self._lineTo(tuple(s**3*a + 3*s*s*t*b + 3*s*t*t*c + t**3*d
                               for a, b, c, d in zip(p0, p1, p2, p3)))

    def outline(self):
        # Coordinates in tenths of a millimetre. Preserve the common
        # baseline (including the shorter horizontal strokes in 二).
        lines = [geo.LinearRing([((u-500)*3.00, (v-380)*3.67) for u, v in path])
                 for path in self.paths]
        return geo.build_area(geo.MultiLineString(lines))


def loops(shape):
    # Counter-clockwise exteriors and clockwise openings give all side
    # walls the same winding rule.
    result = []
    for polygon in geo.get_parts(geo.orient_polygons(shape)):
        for ring in (polygon.exterior, *polygon.interiors):
            result.append([(int(x), int(y)) for x, y in ring.coords[:-1]])
    return result


def triangles(shape, index):
    result = []
    for tri in geo.get_parts(geo.constrained_delaunay_triangles(shape)):
        assert tri.area > 1.
        coords = geo.orient_polygons(tri).exterior.coords[:-1]
        result.append(tuple(index[p] for p in coords))
    return result


def geometry(glyph, glyphs):
    pen = Pen(glyphs)
    glyph.draw(pen)
    outline = pen.outline()
    # Match the heavy serifs, then offset the outer backing around
    # the complete character so adjacent strokes can share a white rim.
    ink = geo.set_precision(outline.buffer(17, quad_segs=4).simplify(5), 1)
    base = geo.set_precision(ink.buffer(172, quad_segs=5).simplify(7), 1)
    assert base.is_valid and ink.is_valid and base.contains(ink)
    outer, inner = loops(base), loops(ink)
    points = [p for ring in outer+inner for p in ring]
    index = {p: i for i, p in enumerate(points)}
    assert len(index) == len(points)
    return dict(base=outer, ink=inner, back=triangles(base, index),
                rim=triangles(base-ink, index), front=triangles(ink, index))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('font', type=Path, nargs='?', default=DEFAULT)
    args = parser.parse_args()
    letters = {}
    with TTFont(args.font, fontNumber=2) as font:
        assert font['name'].getDebugName(4) == 'Noto Serif CJK SC Bold'
        assert font['head'].unitsPerEm == 1000
        cmap, glyphs = font.getBestCmap(), font.getGlyphSet()
        for char in ''.join(LINES):
            if not char.isspace():
                letters[char] = geometry(glyphs[cmap[ord(char)]], glyphs)
    entries = [f'  "{c}": ' + json.dumps(g, separators=(',', ':')) for c, g in letters.items()]
    DATA.write_text('{\n' + ',\n'.join(entries) + '\n}\n', encoding='utf-8')
    print(f'{len(letters)} characters in {DATA}')


if __name__ == '__main__':
    main()

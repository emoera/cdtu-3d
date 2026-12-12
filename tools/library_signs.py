"""Rebuild entrance signage with Inkscape and Noto Sans CJK SC, offline.

The directory follows the Y30 floor list in docs/yibin/atrium.md. The artwork,
entrance arrows and self-service interface illustrate this model's layout.
"""
import sys
from pathlib import Path

from classroom_print import Sheet

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
import yibin_library_signs as atlas

PAPER, INK = '#fffdf4', '#152d38'
BLUE, CLAY, GREEN = '#184564', '#aa4825', '#205946'


def begin(s, rect, color=PAPER):
    x, y, w, h = rect
    s.parts.append(f'<g transform="translate({x} {y})">')
    s.rect(-9, -9, w+18, h+18, color)


def book(s, x, y, scale, ink):
    """Open pages with a folded fore edge and a separate cover."""
    s.parts.append(f'<g transform="translate({x} {y}) scale({scale})">')
    for sign in (-1, 1):
        s.path([(sign*u, v) for u, v in ((2, 7), (16, 1), (34, 0), (34, 34),
                                          (16, 35), (2, 41))], 'none', fill=ink)
        s.path([(sign*41, 6), (sign*41, 41), (sign*17, 42), (0, 48)], ink, 4)
    s.parts.append('</g>')


def directory(s):
    begin(s, atlas.DIRECTORY)
    s.rect(-9, -9, 562, 121, GREEN)
    book(s, 65, 34, 1, PAPER)
    s.text(126, 36, '成都工业学院宜宾校区', 23, PAPER, 400, 'start')
    s.text(123, 91, '图书馆楼层索引', 48, PAPER, 700, 'start')
    for i, (floor, label) in enumerate((
        ('7F', '自然科学二线书库'), ('6F', '社会科学二线书库'),
        ('5F', '自然科学二线书库'), ('4F', '社会科学书库'), ('3F', '自然科学书库'),
        ('2F', '电子阅览室  期刊阅览室  新书库  办公区'),
        ('1F', '自助借还处   存包处   咨询处'), ('−1F', '书库'),
    )):
        y = 119+59*i
        if floor == '1F':
            s.rect(15, y, 514, 59, '#dfede5')
        if i:
            s.rect(16, y, 512, 1.5, '#98ada8')
        s.text(61, y+42, floor, 38, GREEN, 700)
        s.text(114, y+39, label, 24 if floor == '2F' else 28, INK, 500, 'start')
    s.rect(101, 120, 2, 471, '#98ada8')
    s.parts.append('</g>')


def guides(s):
    for rect, ink, title, subtitle, floor, lines in (
        (atlas.SERVICES, CLAY, '读者服务', 'READER SERVICES', '1F', ('自助借还处', '存包处', '咨询处')),
        (atlas.READING, BLUE, '阅览指南', 'READING ROOMS', '2F', ('期刊阅览室', '电子阅览室', '新书库')),
        (atlas.STACKS, BLUE, '书库分布', 'COLLECTIONS', '', ()),
        (atlas.LOANS, CLAY, '自助借还', 'SELF-SERVICE', '', ()),
    ):
        begin(s, rect)
        s.rect(-9, -9, 282, 102, ink)
        s.text(132, 53, title, 44, PAPER, 700)
        s.text(132, 78, subtitle, 15, PAPER, 500)
        if floor:
            s.text(132, 187, floor, 100, ink, 700)
            for i, label in enumerate(lines):
                s.rect(30, 206+51*i, 204, 1.5, '#c5cbc6')
                s.text(132, 243+51*i, label, 32, INK, 700)
        elif rect == atlas.STACKS:
            for i, (level, label) in enumerate((('2F', '新书库'), ('3F', '自然科学书库'),
                                                ('4F', '社会科学书库'), ('5–7F', '二线书库'))):
                y = 116+60*i
                s.text(46, y+36, level, 26 if i == 3 else 34, ink, 700)
                s.text(84, y+34, label, 26, INK, 700, 'start')
                if i:
                    s.rect(18, y-7, 228, 1.5, '#c5cbc6')
        else:
            book(s, 132, 128, 1.5, ink)
            s.text(132, 263, '借书   还书', 38, INK, 700)
            arrow(s, 132, 314, 0, ink)
        s.rect(18, 364, 228, 2, ink)
        s.text(132, 392, '宜宾校区图书馆', 19, ink, 500)
        s.parts.append('</g>')


def arrow(s, x, y, angle, ink, scale=1):
    s.parts.append(f'<g transform="translate({x} {y}) rotate({angle}) scale({scale})">')
    s.path([(-35, 0), (26, 0)], ink, 13)
    s.path([(3, -26), (29, 0), (3, 26)], ink, 13)
    s.parts.append('</g>')


def screens(s):
    for direction, rect in atlas.ARROWS.items():
        begin(s, rect, '#00955c')
        arrow(s, 47 if direction < 0 else 161, 46, 90*(direction-1), PAPER)
        s.text(143 if direction < 0 else 65, 66, '入口', 55, PAPER, 700)
        s.parts.append('</g>')
    begin(s, atlas.SCREEN, '#e7f7f9')
    s.rect(-9, -9, 450, 83, '#0e526d')
    s.text(20, 50, '自助借还', 39, PAPER, 700, 'start')
    s.text(411, 47, '宜宾校区图书馆', 22, PAPER, 400, 'end')
    for x, color, label, en, angle in ((117, '#006691', '借书', 'BORROW', 0),
                                      (315, '#087a71', '还书', 'RETURN', 180)):
        s.rect(x-89, 95, 178, 182, color)
        book(s, x, 109, .89, PAPER)
        arrow(s, x, 172, angle, PAPER, .5)
        s.text(x, 235, label, 43, PAPER, 700)
        s.text(x, 260, en, 17, PAPER, 500)
    s.text(216, 312, '请选择服务', 21, BLUE)
    s.parts.append('</g>')


if __name__ == '__main__':
    sheet = Sheet(*atlas.SIZE)
    directory(sheet)
    guides(sheet)
    screens(sheet)
    sheet.write('library_signs')

"""Rebuild the two original classroom illustrations with Inkscape + Noto CJK.

All courses, exercises and appliance data are illustrative. No campus timetable,
manufacturer artwork or certification marks are reproduced.
"""
from html import escape
from math import exp, pi, sin
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

OUT = Path(__file__).resolve().parents[1] / 'assets' / 'stationery'
INK, BLUE, PAPER = '#1c3451', '#164c79', '#f9f9f4'


class Sheet:
    def __init__(self, w, h):
        self.parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">']
        self.rect(0, 0, w, h, PAPER)

    def rect(self, x, y, w, h, color):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>')

    def text(self, x, y, label, size, color=INK, weight=400, anchor='middle'):
        self.parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
                          f'fill="{color}" font-weight="{weight}" font-family="Noto Sans CJK SC">'
                          f'{escape(label)}</text>')

    def path(self, points, color, weight=2, dash='none', fill='none'):
        coords = ' '.join(f'{x:.2f},{y:.2f}' for x, y in points)
        self.parts.append(f'<polyline points="{coords}" stroke="{color}" stroke-width="{weight}" '
                          f'stroke-dasharray="{dash}" fill="{fill}"/>')

    def write(self, stem):
        OUT.mkdir(exist_ok=True, parents=True)
        with TemporaryDirectory() as folder:
            svg = Path(folder) / 'sheet.svg'
            svg.write_text(''.join(self.parts) + '</svg>', encoding='utf-8')
            run(['inkscape', str(svg), '--export-filename=' + str(OUT / (stem + '.png'))], check=True)


def coursework():
    """297 × 420 mm clipped sheet with a separate mechanics exercise."""
    s = Sheet(891, 1260)
    s.rect(30, 58, 831, 105, BLUE)
    s.text(65, 129, '工科基础课程表', 53, PAPER, 700, 'start')
    s.rect(694, 83, 133, 55, PAPER)
    s.text(760, 122, '示 例', 34, BLUE, 700)
    s.rect(30, 163, 831, 66, '#d6e4ef')
    s.text(86, 206, '节次', 28, INK, 700)
    for i, day in enumerate('一二三四五'):
        s.text(213 + 144*i, 206, '星期' + day, 28, INK, 700)
    rows = [
        ('高等数学', '', '线性代数', '大学物理', ''),
        ('工程制图', '大学物理', '', '高等数学', '程序设计'),
        ('', '物理实验', '程序设计', '', '工程制图'),
        ('大学英语', '', '体育', '大学英语', ''),
        ('', '自主学习', '', '', ''),
    ]
    for i, courses in enumerate(rows):
        y = 229 + 88*i
        s.rect(30, y, 111, 88, '#e9edf0')
        s.text(86, y+54, f'{2*i+1}–{2*i+2}', 28, INK, 700)
        for j, course in enumerate(courses):
            if course:
                x = 141 + 144*j
                color = {'物理实验': '#f8deab', '自主学习': '#ede7d6',
                         '程序设计': '#cce6e1', '工程制图': '#cce6e1'}.get(course, '#dcebf6')
                s.rect(x, y, 144, 88, color)
                s.text(x+72, y+54, course, 27, INK, 700)
    for x in (30, 141, 285, 429, 573, 717, 861):
        s.rect(x-1, 163, 2, 508, '#67819e')
    for y in range(229, 670, 88):
        s.rect(30, y-1, 831, 3 if y == 405 else 2, '#67819e')

    s.rect(30, 708, 831, 85, BLUE)
    s.text(59, 766, '课后练习', 41, PAPER, 700, 'start')
    s.text(830, 765, '大学物理   /   阻尼振动', 30, PAPER, 400, 'end')
    # Displacement in mm, time in seconds. The envelope is ±10 exp(-0.25 t).
    for j in range(7):
        x = 108 + 116*j
        s.rect(x, 849, 2, 211, '#bcc9d3')
        s.text(x, 1090, str(j), 23)
    for j in (-10, -5, 0, 5, 10):
        y = 954 - 10.5*j
        s.rect(108, y, 697, 2, '#bcc9d3' if j else INK)
        s.text(94, y+8, str(j), 23, INK, 400, 'end')
    s.rect(108, 849, 2, 211, INK)
    s.text(108, 826, 'y / mm', 23)
    s.text(822, 1090, 't / s', 23, INK, 400, 'start')
    times = [i/60 for i in range(361)]
    for sign in (-1, 1):
        s.path([(108+116*t, 954-sign*105*exp(-.25*t)) for t in times], '#ba562f', 4, '10 7')
    s.path([(108+116*t, 954-105*exp(-.25*t)*sin(pi*t)) for t in times], BLUE, 6)
    s.text(445, 1156, '读图估算振动周期。经过两个周期，振幅约为初始值的几分之几？', 26)
    s.rect(30, 1190, 831, 3, BLUE)
    s.text(30, 1230, '教学示例', 23, BLUE, 700, 'start')
    s.text(861, 1230, '实际课程安排以教务系统为准', 23, BLUE, 400, 'end')
    return s


def efficiency():
    """101 × 159 mm appliance label, deliberately unbranded."""
    s = Sheet(404, 636)
    s.rect(0, 0, 404, 636, BLUE)
    s.rect(7, 78, 390, 551, PAPER)
    s.text(21, 54, '空调能效等级', 39, PAPER, 700, 'start')
    s.text(378, 51, '示例', 24, PAPER, 400, 'end')
    s.text(20, 114, '能效高', 23, INK, 700, 'start')
    for j, color in enumerate(('#008052', '#69aa36', '#efd13c', '#ec8b20', '#ce392c')):
        y, end = 125 + j*52, 121 + j*37
        s.path([(20, y), (end, y), (end+21, y+22), (end, y+44), (20, y+44)],
               'none', fill=color)
        s.text(end-12, y+34, str(j+1), 33, INK if j == 2 else PAPER, 700)
    s.path([(199, 199), (235, 155), (382, 155), (382, 243), (235, 243)], 'none', fill=INK)
    s.text(307, 222, '2 级', 60, PAPER, 700)
    s.text(20, 410, '能效低', 23, INK, 700, 'start')
    for i, (item, value) in enumerate((('设备类型', '分体落地式'),
                                       ('额定制冷量', '5 000 W'),
                                       ('全年能源消耗效率', '4.25'))):
        y = 427 + 52*i
        s.rect(20, y, 364, 2, BLUE)
        s.text(24, y+35, item, 24, INK, 400, 'start')
        s.text(379, y+35, value, 24, BLUE, 700, 'end')
    s.rect(20, 583, 364, 2, BLUE)
    s.text(202, 615, '节能提示   ·   制冷时请关好门窗', 21, INK, 700)
    return s


if __name__ == '__main__':
    coursework().write('coursework')
    efficiency().write('efficiency')

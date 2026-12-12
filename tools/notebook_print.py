"""Original lecture exercises and analytic curves for the open book, 4 px/mm.

Use the same Inkscape and Noto Sans CJK setup as classroom_print.py. No scans,
real names, course assignments or third-party illustrations are used.
"""
from math import cos, exp
from random import Random

from classroom_print import Sheet

BLUE = '#30435c'
BALLPOINT = '#343e6b'
RUST = '#994a3a'


def plot(t):
    return exp(-0.58*t)*cos(5*t)


def spread():
    s = Sheet(1424, 1000)
    s.rect(0, 0, 1424, 1000, '#f5f0df')
    for i, section in enumerate(('03    运动响应', '03    实验记录')):
        x = 55 + i * 712
        s.rect(x, 56, 592, 2, BLUE)
        s.text(x, 44, section, 17, BLUE, 600, 'start')
        s.text(x+590, 44, '机械振动基础', 15, BLUE, 400, 'end')
        s.text(x+300, 962, str(46+i), 17)
    s.text(55, 132, '阻尼与自由振动', 38, BLUE, 700, 'start')
    s.rect(55, 154, 186, 6, RUST)
    paragraphs = [
        '将物体从平衡位置移开一段距离，释放后记录位移。',
        '随着能量耗散，峰值随时间逐渐减小。观察连续两个',
        '同向峰值之比，可以估计振动的衰减程度。',
        '', '令 x 表示位移，m、c、k 分别表示质量、阻尼和刚度。',
        '当没有外力作用时，系统运动方程为']
    for j, line in enumerate(paragraphs):
        s.text(55, 215+38*j, line, 22, '#3c4042', 400, 'start')
    s.text(350, 477, 'm ẍ + c ẋ + k x = 0', 30)
    s.text(55, 551, '例  3.2      估算衰减率', 24, RUST, 700, 'start')
    for j, line in enumerate(('右页曲线的时间轴单位为秒，纵轴为归一化位移。',
                              '①  找到波峰和相邻的波谷，分别标记对应时刻。',
                              '②  如果振动幅值降到原来的一半，需要多久？',
                              '③  保持刚度不变，增加质量，再测量一次。')):
        s.text(55, 605+j*42, line, 21, BLUE, 400, 'start')
    s.rect(55, 789, 588, 104, '#d8dcd9')
    s.text(77, 835, '留意单位', 20, BLUE, 600, 'start')
    s.text(77, 869, '时间用秒记录，频率单位为赫兹。', 20, BLUE, 400, 'start')
    s.text(772, 129, '归一化位移与时间', 22, BLUE, 600, 'start')
    for i in range(21):
        s.rect(808+i*26, 168, 1.3, 340, '#b6bdbe')
    for i in range(14):
        s.rect(808, 168+i*26, 520, 1.3, '#b6bdbe')
    s.path([(808, 165), (808, 506)], BLUE, 2)
    s.path([(805, 350), (1341, 350)], BLUE, 2)
    for j in (1,-1):
        s.path([(808+i*2, 350-j*156*exp(-.58*i/65)) for i in range(261)], RUST, 2.6, '7 5')
    s.path([(808+i*2, 350-156*plot(i/65)) for i in range(261)], BALLPOINT, 4)
    for j in range(5):
        s.text(808+j*130, 534, str(j), 18, BLUE)
    s.text(1354, 534, 't / s', 17)
    for j in (-1,0,1):
        s.text(783, 356-j*156, str(j), 18)
    s.text(1064, 585, '图 3.4    衰减振动与包络线', 18)
    for j, t in enumerate((0, .25, .50, .75, 1, 1.25)):
        x = 875+j*83
        s.text(x, 672, f'{t:.2f}', 18)
        s.text(x, 718, f'{plot(t):.2f}', 18)
    for k, label in enumerate(('t / s','x')):
        s.text(791, 672+46*k, label, 19)
    for y in (640,687,734):
        s.rect(766, y, 588, 2, BLUE)
    # A marginal correction and a circled data point in a different ink.
    r = Random(31)
    s.path([(1210, 838), (1225,852), (1261,801)], RUST, 4)
    for i in range(3):
        s.rect(766, 805+44*i, 425, 1.5, '#97a2ad')
    s.path([(777+14*j,796+r.uniform(-17,4)) for j in range(12)], BALLPOINT, 2.1)
    s.path([(781,847), (838,842), (861,837), (975,830)], BALLPOINT, 2.2)
    s.write('vibration')


if __name__ == '__main__':
    spread()

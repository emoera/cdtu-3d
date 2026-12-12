"""Original display jacket illustrations. Rebuild with Inkscape + Noto Sans CJK.

The titles are illustrative subject labels. The covers aren't reproductions
of published books or evidence of individual holdings.
"""
from math import cos, pi, sin
from random import Random

from classroom_print import Sheet

SUBJECTS = (
    '工艺设计', '数学原理', '智能感知', '轻合金', '材料分析', '陶瓷设计', '城市地理', '建筑与人',
    '云与雨', '川南古道', '流体力学', '电磁学', '模拟电路', '微波测量', '数据结构', '有机化学',
    '空间形式', '电路基础', '机床设计', '工业美学', '数值方法', '智能制造', '图论基础', '化学平衡',
    '结构力学', '光与影', '山水画法', '古城遗迹', '线性代数', '工程制图', '摄影笔记', '程序设计',
    '数学物理', '机器视觉', '西南民居', '字体与版面', '设计史', '铜的故事', '统计方法', '建筑力学',
    '沿江而行', '蜀中游记', '测绘基础', '宇宙与星辰', '分析化学', '技术史', '逻辑设计', '城市空间',
    '自动控制', '机械创新', '视觉传达', '几何学', '电子技术', '机械原理', '计算机图形学', '材料力学',
    '基础英语', '高等数学', '现代汉语', '世界文学', '水与城市', '文学概论', '中国建筑', '认识植物',
)
PAPER = ('fffbed f4f2e9 f8efdc e9dfcb f5f0e9 f4eee3 f9f5e9 efe8d9 '
         'a72221 c3322d b83226 af1925 d2aa67 94443f 89a6bc d8c8cb '
         'f2e4bd dbe4e5 b2bdb0 f9f0df 255477 e2a268 2a414d 587f79')
W,H = 192,256


def jackets():
    assert len(SUBJECTS)==64
    s=Sheet(W*8,H*8)
    rng=Random(11002)
    colors=['#'+c for c in PAPER.split()]
    for index,title in enumerate(SUBJECTS):
        a,b=W*(index%8),H*(index//8)
        s.parts.append(f'<g transform="translate({a},{b})">')
        kind=index%11
        bg=rng.choice(colors)
        if kind in (4,5,8):
            bg=rng.choice(colors[:8])
        if kind==6:
            bg=rng.choice(colors[8:12])
        accent=rng.choice(['#aa312b','#b82e35','#946544','#3a6486','#31393a'])
        red,green,blue=(int(bg[i:i+2],16) for i in (1,3,5))
        ink='#273137' if .299*red+.587*green+.114*blue>145 else '#fff4e0'
        s.rect(0,0,W,H,bg)
        s.rect(4,4,17,H-8,bg)
        for j,ch in enumerate(title):
            s.text(13,32+j*14,ch,12,ink,700)
        s.rect(5,198,15,27,'#eae9d8')
        s.rect(6,208,13,3,accent)
        s.text(13,219,str(11+index),6,'#192025')
        s.parts.append('<g transform="translate(24,0)">')
        if kind==0:
            s.rect(0,0,168,104,accent)
            s.rect(13,121,48,2,ink)
            for j in range(14):
                s.path([(12+k*2,162+23*sin(k*.09+j*.17)+2*j) for k in range(72)],ink,.84)
            s.text(82,66,title,min(23,145//len(title)),'#faf5e5',700)
        elif kind==1:
            s.rect(0,12,168,4,accent)
            s.rect(0,190,168,66,accent)
            for j,ch in enumerate(title):
                s.text(124,49+27*j,ch,25,ink,600)
            for j in range(7):
                s.rect(15+j*11,169-j*13,9,21+j*13,ink if j==3 else accent)
        elif kind==2:
            s.text(84,50,title,min(24,141//len(title)),ink,700)
            s.rect(14,64,140,1,ink)
            f=rng.randint(2,7)
            for j in range(12):
                s.path([(82+(51-j*1.6)*sin(f*pi*k/80),140+56*cos((f+1)*pi*k/80+j*.1))
                        for k in range(161)],accent if j<10 else ink,1.2)
        elif kind==3:
            s.rect(0,61,168,137,accent)
            s.text(12,39,title,min(22,142//len(title)),ink,700,'start')
            for k in range(12):
                dy=rng.uniform(-3,3)
                s.path([(4+8*j,110+6*k+dy+18*cos(.18*j+index+.014*k)+11*sin(.51*j+.12*k))
                        for j in range(21)],'#efe7ce',1.)
        elif kind==4:
            # Narrow title block above a full-bleed duotone landscape.
            s.text(21,47,title,20,ink,600,'start')
            s.rect(21,62,43,2,accent)
            for i in range(3):
                s.path([(j*4,132+i*27+21*cos(j*.16+i)+6*sin(j*.49+i))
                        for j in range(43)]+[(168,256),(0,256)],
                       'none',fill=('#ddcab3','#ac7969',accent)[i])
        elif kind==5:
            # Fine linework of the gallery and a narrow vertical title.
            s.rect(122,0,23,167,accent)
            for j,ch in enumerate(title):
                s.text(133,46+20*j,ch,18,'#fff7e6',500)
            for k in range(20):
                a=pi*(1+k/18)
                x,y=62+41*cos(a),174+29*sin(a)
                s.path([(x,y),(x,y-47),(62,78)],ink if k%2 else accent,1.2)
            s.rect(21,188,121,1,ink)
        elif kind==6:
            # Monochrome volumes with a gold foil medallion.
            s.text(84,71,title,min(25,142//len(title)),ink,700)
            for j in range(12):
                a=pi*j/6
                s.path([(84+32*cos(a),161+32*sin(a)),
                        (84+43*cos(a+.24),161+43*sin(a+.24)),
                        (84+19*cos(a+1.12),161+19*sin(a+1.12))],'#ffd582',1)
            for y in (19,209):
                s.rect(16,y,136,1,'#ffd582')
        elif kind==7:
            s.rect(10,18,148,3,ink)
            s.rect(10,24,148,1,ink)
            s.text(84,107,title,min(24,134//len(title)),ink,600)
            s.rect(76,134,16,16,ink)
            s.rect(79,137,10,10,bg)
            s.rect(10,203,148,1,ink)
        elif kind==8:
            s.rect(0,197,168,59,'#b32527')
            s.path([(0,197),(167,135),(167,199),(0,199)],'none',fill='#b32527')
            s.text(84,88,title,min(26,145//len(title)),ink,600)
            s.text(84,111,'研 究 与 实 践',9,ink,400)
        elif kind==9:
            s.rect(16,14,5,180,ink)
            for k in range(11):
                s.rect(26+k*10,171+k%3*5,7,24-k%3*5,accent)
            s.text(31,58,title,min(23,125//len(title)),ink,700,'start')
            s.rect(31,68,77,1.5,ink)
        else:
            for j in range(10):
                s.path([(84+56*sin(2*pi*k/80+j*.08),84+43*cos(4*pi*k/80))
                        for k in range(81)],ink,.9)
            s.rect(10,149,148,41,accent)
            s.text(84,177,title,min(24,136//len(title)),'#fff6e8',600)
        s.text(84,234,'工科文库    '+str(index+1).zfill(2),8,
               ink if kind not in (1,4,8) else '#fff4df',400)
        s.parts.append('</g></g>')
    s.write('library')
    # Rasterize the same original art at a smaller scale for the Web mesh.
    s.parts[0] = ('<svg xmlns="http://www.w3.org/2000/svg" width="576" height="768" '
                  'viewBox="0 0 1536 2048">')
    s.write('library_web')


if __name__=='__main__':
    jackets()

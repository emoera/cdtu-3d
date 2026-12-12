"""Original display jacket illustrations. Rebuild with Inkscape + Noto Sans CJK.

The titles are illustrative subject labels. The covers aren't reproductions
of published books or evidence of individual holdings.
"""
from math import cos, pi, sin
from random import Random
from classroom_print import Sheet

SUBJECTS = (
    '工艺设计 数学原理 智能感知 轻合金 材料分析 陶瓷设计 城市地理 建筑与人 '
    '云与雨 川南古道 流体力学 电磁学 模拟电路 微波测量 数据结构 有机化学 '
    '空间形式 电路基础 机床设计 工业美学 数值方法 智能制造 图论基础 化学平衡 '
    '结构力学 光与影 山水画法 古城遗迹 线性代数 工程制图 摄影笔记 程序设计 '
    '数学物理 机器视觉 西南民居 字体与版面 设计史 铜的故事 统计方法 建筑力学 '
    '沿江而行 蜀中游记 测绘基础 宇宙与星辰 分析化学 技术史 逻辑设计 城市空间 '
    '自动控制 机械创新 视觉传达 几何学 电子技术 机械原理 计算机图形学 材料力学 '
    '基础英语 高等数学 现代汉语 世界文学 水与城市 文学概论 中国建筑 认识植物'
).split()
PAPER = ('f2e9d8 e5dfc6 f3eee0 babab3 eee7d8 b7cad0 526b74 92392a '
         'e0b04e 9c5139 93aaa6 20354b 43766f a59a80 ecd9c1 335791')
W,H = 192,256


def jackets():
    assert len(SUBJECTS)==64
    s=Sheet(W*8,H*8)
    rng=Random(11002)
    colors=['#'+c for c in PAPER.split()]
    for index,title in enumerate(SUBJECTS):
        a,b=W*(index%8),H*(index//8)
        s.parts.append(f'<g transform="translate({a},{b})">')
        bg=rng.choice(colors)
        accent=rng.choice(['#a34729','#2d686f','#b68744','#496990','#202526'])
        ink='#203142' if int(bg[1:3],16)>160 else '#fff4e0'
        s.rect(0,0,W,H,bg)
        s.rect(4,4,17,H-8,bg)
        for j,ch in enumerate(title):
            s.text(13,32+j*14,ch,12,ink,700)
        s.rect(5,198,15,27,'#eae9d8')
        s.rect(6,208,13,3,accent)
        s.text(13,219,str(11+index),6,'#192025')
        s.parts.append('<g transform="translate(24,0)">')
        if index%4==0:
            s.rect(0,0,168,104,accent)
            s.rect(13,121,48,2,ink)
            for j in range(14):
                s.path([(12+k*2,162+23*sin(k*.09+j*.17)+2*j) for k in range(72)],ink,.84)
            s.text(82,66,title,min(23,145//len(title)),'#faf5e5',700)
        elif index%4==1:
            s.rect(0,12,168,4,accent)
            s.rect(0,190,168,66,accent)
            for j,ch in enumerate(title):
                s.text(124,49+27*j,ch,25,ink,600)
            for j in range(7):
                s.rect(15+j*11,169-j*13,9,21+j*13,ink if j==3 else accent)
        elif index%4==2:
            s.text(84,50,title,min(24,141//len(title)),ink,700)
            s.rect(14,64,140,1,ink)
            f=rng.randint(2,7)
            for j in range(12):
                s.path([(82+(51-j*1.6)*sin(f*pi*k/80),140+56*cos((f+1)*pi*k/80+j*.1))
                        for k in range(161)],accent if j<10 else ink,1.2)
        else:
            s.rect(0,61,168,137,accent)
            s.text(12,39,title,min(22,142//len(title)),ink,700,'start')
            for k in range(12):
                dy=rng.uniform(-3,3)
                s.path([(4+8*j,110+6*k+dy+18*cos(.18*j+index+.014*k)+11*sin(.51*j+.12*k))
                        for j in range(21)],'#efe7ce',1.)
        s.text(84,234,'工科文库    '+str(index+1).zfill(2),8,
               ink if index%4!=1 else '#fff4df',400)
        s.parts.append('</g></g>')
    s.write('library')
    # Rasterize the same original art at a smaller scale for the Web mesh.
    s.parts[0] = ('<svg xmlns="http://www.w3.org/2000/svg" width="576" height="768" '
                  'viewBox="0 0 1536 2048">')
    s.write('library_web')


if __name__=='__main__':
    jackets()

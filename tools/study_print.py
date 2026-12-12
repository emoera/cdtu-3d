"""Typeset the original fictional course handbooks in the teaching wing.

Offline optional rebuild with Inkscape and Noto Serif/Sans CJK SC.
No external image, trade dress, publisher logo or instructor information.
"""
from html import escape
from math import cos, sin, pi
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run

OUT=Path(__file__).resolve().parents[1]/'assets'/'stationery'
COURSES=[
    ('jade','高等数学','CALCULUS','上册','14766f','12383b','e4e7bf'),
    ('rust','机械设计基础','MACHINE DESIGN','下册','a6462b','492010','ebaf44'),
    ('textbook','大学物理','PHYSICS','实验手册','205986','102549','a4dcdd'),
    ('ink','计算机导论','COMPUTING','实践篇','344452','23222d','db8962'),
]


def sheet(i):
    ident,title,subtitle,volume,bg,shadow,accent=COURSES[i]
    c=['<svg width="591" height="789" viewBox="0 0 591 789" xmlns="http://www.w3.org/2000/svg">']
    def rect(x,y,w,h,color):
        c.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#{color}"/>')
    def text(x,y,label,size,color='ffffff',face='Sans',weight=400):
        c.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="#{color}" font-weight="{weight}" font-family="Noto {face} CJK SC">{escape(label)}</text>')
    def line(points,color,alpha,w):
        path=' '.join(f'{x:.1f},{y:.1f}' for x,y in points)
        c.append(f'<polyline points="{path}" stroke="#{color}" opacity="{alpha}" stroke-width="{w}" fill="none"/>')
    paper='eceadc'
    rect(0,0,591,789,bg)
    rect(0,0,14,789,shadow)
    rect(19,0,3,789,accent)
    rect(25,0,566,5,accent)
    x=58 if i!=2 else 119
    if i in (1,2):
        rect(25,41,566,257,paper)
    if i==2:
        rect(25,41,53,748,shadow)
    primary=shadow if i in (1,2) else paper
    text(x,90,'工 科 基 础 课 程    /    学 习 参 考',19,primary)
    rect(x,107,446,2,primary)
    text(x,200,title,66 if len(title)>4 else 79,primary,'Serif' if i<2 else 'Sans',700)
    text(x+2,239,subtitle,22,primary,'Sans',700)
    text(448,240,volume,22,primary)
    for j in range(41):
        points=[]
        for t in range(113):
            a=t/112*2*pi
            if i==0:
                xx=335+(82+j*4)*cos(a+.052*j)
                yy=490+(40+j*2.8)*sin(2*a+.073*j)+28*cos(a*4)
            elif i==1:
                r=126+18*(cos(a*14)>.15)+30*sin(j*.138)
                xx=357+r*cos(a)-j*2.45
                yy=432+r*sin(a)*.69+j*2.31
            elif i==2:
                xx=118+t*4.38
                yy=400+4*j+62*cos(2*a+j*.092)*sin(a+.13*j)
            else:
                xx=136+t*3.48+1.04*j
                yy=332+8*j+27*((t//8+j//4)%2)
            points.append((xx,yy))
        line(points,accent if j%5 else paper,.74 if j%3 else .49,1.6 if j%4 else 2.7)
    rect(26,701,565,88,shadow)
    text(57,754,'工 程    ·    理 论 与 应 用',19,paper)
    text(473,757,'0'+str(i+1),39,accent,'Serif',700)
    return ''.join(c)+'</svg>'


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    with TemporaryDirectory() as folder:
        for i,(ident,*_) in enumerate(COURSES):
            path=Path(folder)/'art.svg'
            path.write_text(sheet(i))
            run(['inkscape',str(path),'--export-filename='+str(OUT/(ident+'.png'))],check=True)

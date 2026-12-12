"""Inside the library. Inclined exhibition books and rows of spine-out copies."""
from math import cos, sin
from pathlib import Path
from random import Random


def _jacket(b):
    import bpy
    from lookdev import Graph
    key='lib_jacket_web' if b.lod==2 else 'lib_jacket'
    mat=b.define(key,'#d7c8af',.51)
    if not mat.get('printed'):
        g=Graph(mat.node_tree)
        path=Path(__file__).resolve().parents[1]/'assets'/'stationery'/('library_web.png' if b.lod==2 else 'library.png')
        paper=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        art=g.node('TexImage',-640,300,'环廊展架 · 原创书封与索书贴')
        art.image=bpy.data.images.load(str(path),check_existing=True)
        art.extension='EXTEND'
        g.set(paper.inputs['Base Color'],art.outputs[0])
        g.set(paper.inputs['Coat Weight'],.074)
        mat['printed']=True
    b.define('lib_textblock','#d9cfba',.73)


def _quad(b,points,slot,spine=False):
    # Right-hand edge of the spine meets the left of the front cover.
    x,y=slot%8,slot//8
    l,r=(.023,.108) if spine else (.14,.985)
    b.print_uv[len(b.f)]=[((x+u)/8,1-(y+v)/8)
                         for u,v in ((l,.987),(r,.987),(r,.013),(l,.013))]
    b.face(points,'lib_jacket_web' if b.lod==2 else 'lib_jacket')


def display(b,angle,base,index,width,height):
    _jacket(b)
    rng=Random(index+7391)
    thickness=rng.uniform(.017,.044)
    ca,sa=cos(angle),sin(angle)
    lean=rng.uniform(.034,.225)
    ct,st=cos(lean),sin(lean)
    radius=rng.uniform(13.363,13.473)
    def pt(u,j,v):
        r=radius+j*ct+v*st
        return (ca*r+sa*u,sa*r-ca*u,base+(thickness-j)*st+v*ct)
    # Offset each cover from its page block. The lower rear edge sits on
    # the shelf, and its upper edge rests on a small inclined book stand.
    w=width/2
    # Within any two neighboring bays all 48 positions receive distinct
    # jackets. An odd multiplier permutes the 64-cell atlas bijectively.
    slot=(index*37+3)%64
    front=[pt(u,0,v) for u,v in ((-w,0),(w,0),(w,height),(-w,height))]
    back=[pt(u,thickness,v) for u,v in ((-w,0),(w,0),(w,height),(-w,height))]
    _quad(b,front,slot)
    _quad(b,[back[0],front[0],front[3],back[3]],slot,True)
    for j in ((1,2) if b.lod==2 else (0,1,2)):
        b.face([front[j],back[j],back[j+1],front[j+1]],'lib_textblock')
    b.face(list(reversed(back)),'yb_stacks')
    if not b.lod:
        for u in (-w+.008,w-.008):
            b.rod(pt(u,thickness,.001),pt(u,thickness,height-.001),.0014,'yb_stacks',5)
        # Folded clear display rest hidden behind the pages.
        z=height*.68
        for sign in (-1,1):
            a=pt(sign*.042,thickness+.002,z)
            t=pt(sign*.042,thickness+.094,0)
            b.rod(a,(t[0],t[1],base+.002),.002,'silver',4)


def row(b,x,y,base,seed):
    """Pairs of opposed rows. Each group shares a text block behind the spines."""
    _jacket(b)
    rng=Random(seed)
    for sign in (-1,1):
        for j in range(5):
            center=x+1.029*(j-2)
            length=rng.uniform(.716,1.006)
            size=rng.uniform(.211,.307)
            count=round(length/rng.uniform(.023,.039))
            b.box((center,y+.129*sign,base+(size-.015)*.5),
                  (length,.226,size-.015),'lib_textblock')
            # Join all exposed spines of a group in a strip. Only these
            # reading-side faces need lettering, both sides remain solid.
            for i in range(count):
                w=length/count*.49
                a=center+(i-(count-1)*.5)*length/count
                top=base+size+rng.uniform(-.014,.017)
                thick=.244+rng.uniform(.003,.021)
                left=a+w*sign
                right=a-w*sign
                near=y+sign*thick
                far=y+sign*.019
                p=[(left,near,base),(right,near,base),(right,near,top),(left,near,top)]
                _quad(b,p,rng.randrange(64),True)
                # Close the top and both exposed ends. In the film LOD use
                # a continuous block beneath the strip to avoid internal walls.
                b.face([p[3],p[2],(right,far,top),(left,far,top)],'lib_textblock')
                if i==0 or not b.lod:
                    b.face([(left,far,base),p[0],p[3],(left,far,top)],'yb_stacks')
                if i==count-1:
                    b.face([p[1],(right,far,base),(right,far,top),p[2]],'yb_stacks')

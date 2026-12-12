"""Book blocks, loose leaves and the printed two-page spread in the teaching wing."""
from math import sin, pi
from pathlib import Path


def _paper(kit):
    import bpy
    from lookdev import Graph
    key='room_vibration'
    material=kit.define(key,'#ede9d9',.69)
    if material.get('printed'):
        return key
    graph=Graph(material.node_tree)
    paper=next(n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    art=graph.node('TexImage',-850,360,'阻尼与自由振动 · 第 46、47 页')
    path=Path(__file__).resolve().parents[1]/'assets'/'stationery'/'vibration.png'
    art.image=bpy.data.images.load(str(path),check_existing=True)
    art.extension='EXTEND'
    graph.set(paper.inputs['Base Color'],art.outputs[0])
    pos=graph.node('NewGeometry',-1400,0,'纸纹').outputs['Position']
    grain=graph.noise(pos,574.,2.,-1140,-41)
    graph.set(paper.inputs['Normal'],graph.bump(grain,.16,.00006,-630,-180))
    material['printed']=True
    return key


def opened(item,rng,large):
    """Bind two page fans into one groove, with the printed spread facing the seat."""
    kit=item.f.b
    w,h=(.178,.125) if large else (.148,.105)
    base=.0014
    item.block(0,0,base/2,2*w+.006,2*h+.005,base,'canvas' if large else 'mint')
    split=rng.uniform(.18,.82)
    gutter=.0038 if large else .0021
    cover=_paper(kit) if large and hasattr(kit,'print_uv') else 'room_paper'
    for side,fraction in ((-1,split),(1,1-split)):
        depth=(.013 if large else .007)*fraction
        rise=rng.uniform(.004,.011) if large else rng.uniform(.001,.004)
        curl=rng.uniform(.004,.013) if side<0 else .001
        corner=rng.choice((-1,1))

        # The pages flatten out near the fore-edge under their own weight.
        # Warping accumulates gradually. The outermost sheet alone retains
        # the full lifted corner and the little wrinkle by the sewn binding.
        def surface(x,y,t=1.):
            u=min(1.,abs(x)/w)
            v=y/h
            fold=1-(1-u)**13
            bow=7.35*u*(1-u)**2*(1+.11*v)
            tip=curl*u**6*max(0.,(1+corner*v)*.5)**5
            ripple=.00058*sin(31*u+v)*u**2*(1+.23*v)
            return (base+t*(gutter+(depth-gutter)*fold+ripple)
                    +rise*bow*t**1.45 + t**6*tip)

        # Each signature has a slightly different trim and its own horizontal
        # ledge. Form one continuous perimeter, rather than intersecting solids.
        nx,ny=(38,18) if large else (24,12)
        signatures=max(4,round(depth/.00086))
        def ring(width,height,t):
            pts=[(side*width*j/nx,-height) for j in range(nx)]
            pts.extend((side*width,height*(2*j/ny-1)) for j in range(ny))
            pts.extend((side*width*(1-j/nx),height) for j in range(nx+1))
            if side<0:
                pts.reverse()
            return [item.p(x,y,surface(x,y,t)) for x,y in pts]
        def join(a,b,mat):
            pts=[p for pair in zip(a,b) for p in pair]
            kit.mesh(pts,[(k,k+1,k+3,k+2) for k in range(0,len(pts)-2,2)],mat)
        mats=('cutwarm','page','cutcream','cutwarm','cutcream','cutgrey','cutcream')
        for k in range(signatures):
            t=(k+1)*.895/signatures
            width=w+.00039*sin(5.1*k)-.0017*t*t
            height=h-.00034*k/signatures+.00024*sin(3.64*k)
            low=ring(width,height,k*.895/signatures)
            high=ring(width,height,t)
            if k:
                join(last,low,'room_cutcream')
            join(low,high,'room_'+mats[k%len(mats)])
            last=high
        # Cap the page block, then separate the last three thin leaves. Their
        # common hinge stays bound so the gutter never exposes the tabletop.
        for layer,t in enumerate((.895,.932,.968,1.)):
            if layer:
                width=w+(.00027,-.00034,0.)[layer-1]
                height=h+(.00031,-.00044,0.)[layer-1]
            xs=[width*(i/nx-(side<0)) for i in range(nx+1)]
            ys=[height*(j*2/ny-1) for j in range(ny+1)]
            pts=[]
            for x in xs:
                for y in ys:
                    u=abs(x)/w
                    dz=.00066*layer*u**3*(.52+.37*sin(5*y/h+.52*layer))
                    pts.append(item.p(x,y,surface(x,y,t)+dz))
            n=ny+1
            faces=[]
            for k in range(len(pts)-n):
                if (k+1)%n:
                    face=(k,k+1,k+n+1,k+n)
                    if layer==3 and cover!='room_paper':
                        kit.print_uv[len(kit.f)+len(faces)]=[
                            (.5+.5*xs[j//n]/w,.5-.5*ys[j%n]/h) for j in face]
                    faces.append(face)
            kit.mesh(pts,faces,cover if layer==3 else 'room_paper')
        if not large:
            item._notes(rng,xs,h,lambda x,y: surface(x,y)+.00198*(abs(x)/w)**3*
                        (.52+.37*sin(5*y/h+1.56)))

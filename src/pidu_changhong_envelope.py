"""Changhong Hall, 770603785. Local -Y faces southeast towards the main axis.

Plan and sources in docs/pidu/changhong-survey.md. The southeast audience
entrance and northwest vestibule are separate both in plan and in section.
The rear roof transitions, riser count, storeys and service areas are estimates.
"""
from math import pi

BRICK = 'pd_changhong_orange'
GLASS = 'pd_changhong_glass'
FRAME = 'pd_window_graphite'
TRIM = 'pd_window_aluminium'
PANEL = 'pd_taupe_stone'
GOLD = 'pd_changhong_gold'
METAL = 'pd_changhong_roof'
LIFT = 2.70
FRONT = -48.
LAND = 3.60


def _stairs(b):
    """Wide, 14 m clear divided flight, .75 m overlap with the surveyed paving."""
    b.box((0,-25.5,1.80),(37.64,45.,3.60),'stone')
    # 12 + 12, with a long landing. No sloped surface hidden under the treads.
    flights=[]
    for i in range(24):
        begin = -61+i*.37+(1.4 if i>=12 else 0)
        end = begin+.37+(1.40 if i==11 else 0) if i<23 else FRONT
        z = (i+1)*.15
        b.box((0,(begin+end)*.5,z*.5),(14.,end-begin,z),'stone')
        if b.lod<2:
            b.box((0,begin+.002,z-.017),(13.99,.005,.024),'pd_plinth')
            for offset in (.045,.071):
                b.box((0,begin+offset,z+.001),(13.97,.008,.003),'pd_granite_beige')
            # Water-dark joints follow the staggered stones.
            for col in range(11):
                x=-6.57+col*1.248+i%2*.51
                b.box((x,(begin+end)*.5,z+.0009),(.006,end-begin,.0017),'pd_plinth')
        flights.append((begin,z))
    # Low solid cheeks with a continuous grey coping. Do not obstruct the
    # upper landing or the accessible opening in the centre of the facade.
    cuts=[(-61.,.15),(-56.93,1.8),(-55.16,1.8),(-51.09,3.60),(-48.,3.60)]
    for side in (-1,1):
        x=side*7.225
        for (y0,z0),(y1,z1) in zip(cuts,cuts[1:]):
            for mat,width,cap in (('pd_granite_beige',.45,False), ('pd_plinth',.49,True)):
                points=[(x+width*s,y,t) for u in (0,1) for y,z in ((y0,z0),(y1,z1)) for s in (-.5,.5)
                        for t in ((z+.85 if u and cap else z+.785 if u or cap else 0.),)]
                b.mesh(points,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)],mat)
        if b.lod<2:
            for y,z in flights[1::3]:
                b.box((side*7.0,y,z+.235),(.019,.194,.141),FRAME)
                b.box((side*6.984,y,z+.235),(.013,.16,.097),'pd_ivory')
    # Six much shallower steps at the other entrance. Match the short
    # stair and leave a 1.4 m level landing outside the glazed doors.
    b.box((0,35.25,.45),(30.8,25.5,.9),'stone')
    for i in range(6):
        z=(6-i)*.15
        start=48. if not i else 49.40+(i-1)*.35
        end=start+(1.40 if not i else .35)
        b.box((0,(start+end)*.5,z/2),(20.9,end-start,z),'stone')
        if b.lod<2:
            b.box((0,end+.004,z-.025),(20.94,.015,.038),'pd_plinth')
    for s in (-1,1):
        for i in (0,1,3,5):
            z=(6-i)*.15
            y=49.27+i*.35
            b.rod((s*10.31,y,z-.05),(s*10.31,y,z+.90),.029,'silver',8)
        for z in (.91,.44):
            b.rod((s*10.31,49.27,.90+z),(s*10.31,51.02,.15+z),.034,'silver',8)


def _front(b,f,mark,entry):
    """P24 and 2018 group photo. Piers above the tall, continuous glazed lobby."""
    y=-48.
    glass_width=21.6
    transom,strip,head=6.31,10.12,15.13
    # Five doors, with the two centre leaves parked open and a clear threshold.
    for s in (-1,1):
        f.sheet(s*6.71,.009,(transom+LAND)/2,8.18,transom-LAND,GLASS)
        f.grid(s*6.71,.045,(transom+LAND)/2,8.18,transom-LAND,6,1,FRAME,.058)
        for j in range(3):
            x=s*(3.53+1.385*j)
            for dx in (-.06,.06):
                f.line((x+dx,.134,4.54),(x+dx,.134,5.18),.018,'silver',6)
                if b.lod<2:
                    for z in (4.57,5.15):
                        f.line((x+dx,.035,z),(x+dx,.134,z),.014,'silver',5)
        f.box(s*6.71,.094,4.72,8.18,.016,.075,'pd_window_aluminium')
        f.box(s*6.71,.088,4.85,8.18,.013,.014,'pd_ivory')
    entry(f,0.,.02,5.24,LAND,6.159,transom,GLASS)
    f.box(0,.044,transom+.01,glass_width,.26,.155,FRAME)
    # Thin laminated sheets separated by narrow black rails. The spandrel
    # heights are asymmetric in the frontal group photo.
    for lo,hi in ((transom,6.88),(6.88,8.21),(8.21,9.59),(9.59,strip),
                  (strip,11.13),(11.13,12.47),(12.47,13.73),(13.73,14.56),(14.56,head)):
        for i in range(16):
            centre=(i-7.5)*1.35
            f.sheet(centre,.027+.003*((7*i)%5),(lo+hi)/2,1.35,hi-lo,GLASS)
        f.box(0,.064,hi,glass_width,.097,.046,FRAME)
    for i in range(17):
        f.box((i-8)*1.35,.064,(transom+head)/2,.052,.133,head-transom,FRAME)
    for k in range(10):
        x=(k-4.5)*2.16
        f.box(x,.17,(strip+head)/2,1.126,.351,head-strip,PANEL)
        for s in (-1,1):
            f.box(x+s*.562,.335,(strip+head)/2,.025,.043,head-strip,'pd_plinth')
        if b.lod<2:
            for j in range(1,5):
                f.box(x,.347,strip+(head-strip)*j/5,1.112,.016,.013,'pd_plinth')
    f.box(0,.228,strip,glass_width,.504,.146,'pd_window_aluminium')
    # Deep Tuscan-orange returns with high vertical strip windows. Both
    # corners have a splayed inner arris. The top rail shadows the upper glass.
    for side in (-1,1):
        x=side*14.7
        f.box(side*12.38,.148,9.83,3.16,1.01,12.46,BRICK)
        f.box(side*17.34,.148,9.83,2.70,1.01,12.46,BRICK)
        f.box(side*14.975,.153,5.16,2.03,1.03,3.12,BRICK)
        f.box(side*14.975,.153,14.64,2.03,1.03,2.84,BRICK)
        f.sheet(side*14.975,.102,9.97,2.03,6.5,GLASS)
        f.grid(side*14.975,.151,9.97,2.03,6.5,2,5,FRAME,.065)
        f.box(side*14.975,.30,6.72,2.15,.734,.11,TRIM)
        for s in (-1,1):
            f.box(side*14.975+s*1.017,.351,9.97,.065,.642,6.5,TRIM)
        # Fold a deep orange fin toward the glazing.
        aa,bb=(side*10.75,y-.103,3.60),(side*12.25,y-1.18,3.6)
        cc,dd=(side*12.25,y-1.18,16.02),(side*10.75,y-.103,16.02)
        b.face([aa,bb,cc,dd][::side],BRICK)
        b.face([bb,(side*12.29,y-.56,3.6),(side*12.29,y-.56,16.02),cc][::side],BRICK)
        b.face([aa,bb,(side*12.29,y-.56,3.6)],BRICK)
        f.box(x,.09,1.8,7.94,.249,3.60,'pd_plinth')
        if b.lod<2:
            for x0,width in ((12.98,1.34),(17.26,2.66)):
                for i in range(1,8):
                    f.box(side*x0,.663,3.6+1.55*i,width,.017,.014,'pd_terracotta')
    f.box(0,.53,15.74,22.32,1.32,1.22,FRAME)
    if b.lod<2:
        for i in range(44):
            f.box((i-21.5)*.502,.879,15.61,.071,.868,.833,'pd_metal')
    # The crest sits at the left of, and shares a baseline with, four
    # individually spaced gold letters. Rings and stems have real depth.
    for dz in (-.36,.36):
        f.box(-.66,.386,11.14+dz,9.10,.068,.038,'pd_bronze')
    mark(b,-4.43,y-.466,11.14,radius=.728)
    sign=b.text('长虹会堂',(0.,y-.497,11.14),1.68,GOLD,depth=.113)
    sign.name='长虹会堂 · 门头字'
    sign.data.space_character=1.19
    if b.lod<2:
        sign.data.bevel_depth=.009
        sign.data.bevel_resolution=2


def _rear(b, wall, entry):
    """Lower entrance provisionally placed by the parking court (2024 film)."""
    f=wall(b,30.8,48.,pi)
    # A recessed two-leaf central lobby, translucent spandrels and glazed
    # upper storeys. The event banner is temporary and intentionally absent.
    entry(f,0,.02,5.24,.9,3.61,4.07,GLASS)
    for side in (-1,1):
        f.sheet(side*6.61,.025,2.485,7.98,3.17,GLASS)
        f.grid(side*6.61,.06,2.485,7.98,3.17,5,2,FRAME,.052)
        f.box(side*6.61,.13,1.98,7.98,.013,.095,'pd_metal')
        f.box(side*12.93,-.15,6.01,4.66,.54,10.22,BRICK)
        f.box(side*10.81,.18,6.79,.23,.33,12.10,'pd_soffit')
        if b.lod<2:
            f.line((side*13.27,.24,.39),(side*13.27,.24,11.9),.079,'pd_cream',10)
            f.line((side*13.27,.24,.39),(side*13.27,.47,.12),.079,'pd_cream',10)
            for z in (1.,3.5,6.,8.5,11.):
                f.box(side*13.27,.21,z,.197,.208,.034,TRIM)
            # Louvered covers and a shallow curb at the corners.
            f.box(side*12.53,.86,.99,2.98,1.46,1.98,FRAME)
            for j in range(23):
                f.box(side*12.53,1.61,.14+j*.081,3.03,.107,.053,'pd_bronze')
    for i in range(14):
        width=21.2/14
        mid=(i-6.5)*width
        for j in range(5):
            z=4.07+(j+.5)*1.41
            f.sheet(mid,.022,z,width,1.41,GLASS if (2*i+j)%9 else 'pd_window_teal')
    f.grid(0,.047,7.595,21.2,7.05,14,5,FRAME,.047)
    f.box(0,1.36,4.684,12.60,2.866,.765,'pd_bronze')
    f.box(0,2.768,4.684,12.54,.09,.56,'pd_ch_rear_sign')
    f.box(0,1.16,4.29,12.54,2.26,.035,'pd_soffit')
    sign=b.text('长虹会堂',(0.,48.136,7.44),1.07,GOLD,rot=pi,depth=.087)
    sign.name='长虹会堂 · 停车场方向门楣（推定）'
    sign.data.space_character=1.29
    # Stop the walk at the back of the second vestibule. A made-up
    # connection through technical rooms would join two different levels.
    b.box((0.,41.73,6.),(30.20,.28,11.20),'pd_plaster')
    for z in (4.26,7.22,10.49):
        b.box((0.,44.82,z),(29.96,6.12,.21),'pd_soffit')
        for x in (-9.,-3.,3.,9.):
            b.box((x,44.85,z-.127),(1.823,.244,.055),'pd_ivory')
            b.box((x,42.08,z-1.61),(2.14,.378,2.88),'pd_plinth')
    for side in (-1,1):
        b.box((side*15.12,36.13,5.75),(.42,23.74,11.5),BRICK)
    b.box((0.,47.85,11.26),(30.5,.29,.38),FRAME)


def _stage_back(b):
    """The satellite roof resolves into a main span, loft, link and west wing."""
    # Auxiliary rooms behind the stage and the north-west wing remain closed.
    b.box((0.,5.13,9.10),(37.4,16.26,18.20),'pd_plaster')
    b.box((0.,18.78,5.31),(33.24,11.04,10.62),'pd_plinth')
    b.box((0.,32.82,5.20),(29.89,16.98,10.4),'pd_soffit')
    # The back of the stage is solid. The top perimeter closes under the
    # shallow shell without blocking the rear aisle on either side.
    b.box((0.,-5.,8.12),(37.40,.28,16.24),'pd_terracotta')
    b.box((0.,-4.,1.8),(37.42,2.00,3.6),'pd_plinth')
    for s in (-1,1):
        b.box((s*18.45,-4.,9.55),(.50,2.08,12.0),BRICK)
    # Equipment, slots and louvres on the smaller, darker connecting roof.
    b.box((0.,18.82,10.88),(34.12,11.17,.32),'pd_plinth')
    for xsign in (-1,1):
        b.box((xsign*16.92,18.82,11.16),(.26,11.17,.62),'pd_soffit')
    if b.lod<2:
        for i in range(6):
            x=(i-2.5)*5.30
            b.box((x,18.87,11.39),(4.92,7.49,.65),'pd_metal')
            b.box((x,18.87,11.76),(4.63,7.21,.12),'pd_plinth')
            for j in range(19):
                b.box((x,18.87+(j-9)*.37,11.88),(4.46,.18,.141),'steel')


def _side(b,wall,side):
    # A solid sill and head support a shaded wall of shallow projected bays.
    # No solid wall behind the glass overlooking the side gallery.
    a=side*pi/2
    f=wall(b,43.,18.70,a)
    s=-26.5*side
    f.box(s,-.285,4.45,43.,.57,1.70,BRICK)
    f.box(s,-.285,14.05,43.,.57,3.23,BRICK)
    for j in range(10):
        x=s+(j-4.5)*4.3
        for k in (-1,1):
            f.box(x+k*1.83,-.277,8.87,.64,.554,7.14,BRICK)
        f.sheet(x,-.16,8.87,3.02,7.14,GLASS)
        f.grid(x,-.121,8.87,3.02,7.14,3,4,FRAME,.067)
        f.box(x,.091,5.3,3.23,.41,.118,'pd_champagne_stone')
        if b.lod<2:
            f.box(x,.109,12.289,3.28,.52,.216,'pd_soffit')
            f.line((x-1.813,.096,3.73),(x-1.813,.096,15.5),.065,'pd_soffit')
            for k in range(5):
                f.box(x,.189,12.36-k*.257,3.074,.197,.051,'pd_window_aluminium')
            for k in (-1,1):
                f.box(x+k*1.45,.163,11.77,.054,.196,1.31,FRAME)
    for centre,depth,width,height,base in ((5.13,16.26,18.7,18.2,'pd_plaster'),
                                          (18.78,11.04,16.62,10.62,'pd_plinth'),
                                          (36.15,23.7,15.32,11.24,BRICK)):
        f=wall(b,depth,width,a)
        n=round(depth/4.)
        step=depth/n
        u=centre*side
        f.box(u,.022,.46,depth,.16,.92,'pd_plinth')
        for j in range(n):
            x=u+step*(j+.5-n*.5)
            if base=='pd_plaster':
                f.box(x,.051,9.44,step*.702,.20,4.66,FRAME)
                if b.lod<2:
                    for k in range(20):
                        f.box(x,.173,7.38+k*.219,step*.699,.154,.074,'pd_soffit')
            elif base==BRICK:
                for z in (2.75,6.,9.03):
                    f.sheet(x,.11,z,step*.643,1.89,'pd_glass_dark')
                    f.grid(x,.16,z,step*.643,1.89,2,2,FRAME,.069)
                    f.box(x,.152,z-.941,step*.671,.433,.099,TRIM)
            f.box(x-step*.5,.04,height*.5,.218,.263,height,base)
        f.box(u,.113,height-.38,depth+.16,.497,.53,'pd_soffit')


def _roof(b,end0,end1,edge,z0,z1,rise,ribs):
    """Ribbed shallow metal shell. All four edges have a closed soffit."""
    segments=(34,22,10)[b.lod]
    def at(t):
        return end0+(end1-end0)*t,z0*(1-t)+z1*t+4*rise*t*(1-t)
    arc=[at(i/segments) for i in range(segments+1)]
    b.mat(METAL)['soft_fabric']=True
    top=[(x,y,z) for y,z in arc for x in (-edge,edge)]
    quads=[(i,i+1,i+3,i+2) for i in range(0,len(top)-2,2)]
    bottom=[(x,y,z-.45) for x,y,z in top]
    b.mesh(top,quads,METAL)
    b.mesh(bottom,[q[::-1] for q in quads],'pd_soffit')
    for i,j in ((0,1),(-1,-2)):
        b.face([bottom[i],bottom[j],top[j],top[i]],TRIM)
    for side in (-1,1):
        x=side*edge
        for (y,z),(v,t) in zip(arc,arc[1:]):
            b.face([(x,y,z-.45),(x,v,t-.45),(x,v,t),(x,y,z)][::side],TRIM)
    if b.lod<2:
        # The fine rolled seams follow the curvature all the way to the gutter.
        count=round(2*edge/ribs)
        for j in range(1,count):
            x=edge*(2*j/count-1)
            b.mesh([(x+dx,y,z+dz) for y,z in arc for dx,dz in
                    ((-.023,.004),(0.,.063),(.023,.004))],
                   [(i,i+1,i+4,i+3) for j0 in range(segments) for i in (j0*3,j0*3+1)],'pd_metal')
    return at


def _closure(b,at,low,high,half,sill,mat):
    """Opaque return between each step in the elevation and the vaulted roof."""
    for side in (-1,1):
        x=side*half
        for j in range(24):
            a=low+(high-low)*j/24
            c=low+(high-low)*(j+1)/24
            z=at(a)[1]-.36
            t=at(c)[1]-.36
            y,v=at(a)[0],at(c)[0]
            b.face([(x,y,sill),(x,v,sill),(x,v,t),(x,y,z)][::side],mat)
    for sign,k in ((-1,low),(1,high)):
        y,z=at(k)
        b.face([(-half,y,sill),(half,y,sill),(half,y,z-.36),(-half,y,z-.36)][::-sign],mat)


def build(b,w,d,h,floors,wall,mark,entry):
    import pidu_interiors
    if abs(w-38.)>.01 or abs(d-96.)>.01:
        raise ValueError('Rebuild the site plan for Changhong southeast entrance (38 x 96 m)')
    b.define('pd_ch_rear_sign','#572e2b',.47,.17)
    _stairs(b)
    _front(b,wall(b,w,-FRONT,0.),mark,entry)
    _rear(b,wall,entry)
    _stage_back(b)
    _side(b,wall,-1)
    _side(b,wall,1)
    main=_roof(b,-51.36,-2.75,19.85,16.47,16.87,1.03,.703)
    _closure(b,main,3.36/48.61,46.36/48.61,18.65,15.62,'pd_metal')
    fly=_roof(b,-3.,13.79,19.36,18.72,18.72,.48,.785)
    _closure(b,fly,0.,16.26/16.79,18.65,18.17,'pd_plaster')
    west=_roof(b,24.,50.60,16.11,11.75,11.84,.77,.739)
    _closure(b,west,.30/26.6,24./26.6,15.18,11.08,'pd_plinth')
    # Each gallery opening is shaded by a panel-lined suspended ceiling.
    b.box((0.,-26.45,15.69),(36.28,42.63,.162),'pd_soffit')
    # Preserve the aisle-centred furniture layout, parent and material groups.
    # Vertex data and linked rows receive precisely the same translation.
    v0,o0=len(b.v),len(b.objects)
    pidu_interiors.build_changhong_interior(b,w,38.,h,floors)
    b.v[v0:]=[(x,y-29,z+LIFT) for x,y,z in b.v[v0:]]
    for obj in b.objects[o0:]:
        obj.location.y-=29.
        obj.location.z+=LIFT

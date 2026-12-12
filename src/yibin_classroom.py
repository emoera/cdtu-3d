"""Y23 and Y24 classroom appliances. Room coordinates follow the teaching wall."""
from math import cos, sin, tau
from pathlib import Path


# Approximate offsets in board widths on the same teaching wall in Y23.
SPEAKER_OFFSET=.695


def _print(f,u,v,z,w,h,stem,curl=0.):
    """UVs follow the ink across the paper, including its turned lower corner."""
    kit=f.b
    if not hasattr(kit,'print_uv'):
        f.sheet(u,v,z,w,h,'room_paper')
        return
    import bpy
    from lookdev import Graph
    key='room_print_'+stem
    mat=kit.define(key,'#eeeee7',.62 if curl else .37)
    if not mat.get('printed'):
        g=Graph(mat.node_tree)
        bsdf=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        image=g.node('TexImage',-720,460,'原创教学示例' if curl else '能效贴纸示例')
        path=Path(__file__).resolve().parents[1]/'assets'/'stationery'/(stem+'.png')
        image.image=bpy.data.images.load(str(path),check_existing=True)
        image.extension='EXTEND'
        g.set(bsdf.inputs['Base Color'],image.outputs['Color'])
        if curl:
            pos=g.node('NewGeometry',-1460,-170,'纸纹').outputs['Position']
            grain=g.noise(pos,410.,2.,-1160,-170)
            g.set(bsdf.inputs['Normal'],g.bump(grain,.17,.00017,-570,-150))
        else:
            g.set(bsdf.inputs['Coat Weight'],.18)
        mat['printed']=True
    n=8 if curl else 1
    uv=[(i/n,j/n) for j in range(n+1) for i in range(n+1)]
    pts=[f.pt(u+w*(s-.5),v+curl*(1-t)**4*s**6,z+h*(t-.5)) for s,t in uv]
    faces=[]
    for j in range(n):
        for i in range(n):
            k=i+(n+1)*j
            q=(k,k+1,k+n+2,k+n+1)
            kit.print_uv[len(kit.f)+len(faces)]=[uv[index] for index in q]
            faces.append(q)
    kit.mesh(pts,faces,key)


def notice(f,u,v,z):
    """A3 sample lesson plan. Neither class assignments nor room ID are known."""
    f.box(u,v+.087,z+.005,.324,.025,.447,'room_latch')
    f.box(u,v+.101,z+.005,.317,.004,.441,'room_chalk_rim')
    _print(f,u+.002,v+.1036,z,.297,.42,'coursework',.009)
    # Two rivets, hinge, folded jaw and grip of the spring clip.
    f.box(u,v+.107,z+.216,.082,.007,.026,'room_steel')
    f.line((u-.039,v+.114,z+.216),(u+.039,v+.114,z+.216),.005,'silver',12)
    f.box(u,v+.111,z+.204,.072,.008,.016,'room_rail')
    f.box(u,v+.114,z+.225,.042,.013,.015,'room_gasket')
    for sign in (-1,1):
        x=u+sign*.033
        f.line((x,v+.11,z+.224),(x,v+.113,z+.224),.0026,'room_latch',10)
    # Painted raceway seen above the notice in the teaching wall photograph.
    f.box(u-.075,v+.083,z+1.334,.018,.018,2.216,'room_ceiling')
    for h in (.353,1.189,2.087):
        f.box(u-.075,v+.093,z+h,.024,.008,.016,'room_latch')


def _digit(f,x,y,z,segments,mat,scale=1.):
    """Six vertices per light bar, with small dark joints between them."""
    layout=dict(a=(0,2,1),b=(1,1,0),c=(1,-1,0),d=(0,-2,1),
                e=(-1,-1,0),f=(-1,1,0),g=(0,0,1))
    for letter in segments:
        a,b,horizontal=layout[letter]
        half=.028 if horizontal else .023
        r=.0044
        outline=[(-half,0),(-half+r,-r),(half-r,-r),(half,0),(half-r,r),(-half+r,r)]
        if not horizontal:
            outline=[(-v,u) for u,v in outline]
        f.b.face([f.pt(x+scale*(a*.031+u),y,z+scale*(b*.026+v)) for u,v in outline],mat)


def _segment(f, states):
    """One shared light for segments that switch together between takes."""
    name='room_clock_' + ''.join('1' if lit else '0' for lit in states)
    mat=f.b.define(name,'#342222',.33)
    if getattr(mat,'node_tree',None) and not mat.get('timed_segment'):
        p=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        p.inputs['Emission Color'].default_value=(.93,.009,.004,1.)
        strength=p.inputs['Emission Strength']
        if len(set(states))==1:
            strength.default_value=.82 if states[0] else 0.
        else:
            for i,lit in enumerate(states):
                strength.default_value=.82 if lit else 0.
                for t in (180*i+1,180*i+180):
                    strength.keyframe_insert('default_value',frame=t)
        mat['timed_segment']=True
    return name


def _clock_frame(f,u,back,z):
    """Mitred aluminium extrusion. Pairs are (inset, depth) in mm."""
    f.b.define('room_clock_alloy','#3a393b',.31,.82)
    # Rear flange, side groove, screw channel, lens rebate and board seat.
    profile=((1.5,0),(0,2),(0,48),(1.2,49),(1.2,51),(0,52),(0,67),
             (1.5,69),(5.5,69),(6.5,67.5),(14,67.5),(15,69),(19,69),
             (21,67),(21,65.5),(16,65.5),(16,61.5),(20,61.5),(20,59.5),
             (12,59.5),(12,53.5),(20,53.5),(20,50.5),(4,50.5),
             (4,3),(10,3),(10,0))
    verts=[f.pt(u+sx*(.258-.001*i),back+.001*d,z+sz*(.0965-.001*i))
           for i,d in profile for sx,sz in ((-1,-1),(1,-1),(1,1),(-1,1))]
    faces=[]
    for j in range(0,len(verts),4):
        for k in range(4):
            a,b=j+k,j+(k+1)%4
            faces.append((a,b,(b+4)%len(verts),(a+4)%len(verts)))
    f.b.mesh(verts,faces,'room_clock_alloy')
    for dx in (-.248,.248):
        for dz in (-.0865,.0865):
            f.line((u+dx,back+.0675,z+dz),(u+dx,back+.0689,z+dz),.003,'room_steel',12)


def _display(f,u,v,z):
    """Y23 location and red readout. Y46 is a later construction reference."""
    from yibin_hours import HOURS,digits
    back=v+.1195
    _clock_frame(f,u,back,z)
    f.box(u,back+.004,z,.502,.002,.179,'room_steel')
    for dx in (-.188,.188):
        f.box(u+dx,v+.09825,z,.041,.0485,.133,'room_steel')
    f.box(u,v+.135,z+.152,.021,.032,.111,'room_shade0')
    f.box(u,v+.108,z+.229,.044,.068,.043,'room_latch')
    f.box(u,v+.153,z+.125,.026,.007,.013,'room_steel')

    # The 4 mm plate seats under the lip. Both surfaces filter the light.
    lens=f.b.define('room_clock_lens','#e9cba6',.053)
    if getattr(lens,'node_tree',None):
        p=next(n for n in lens.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        p.inputs['IOR'].default_value=1.49
        p.inputs['Transmission Weight'].default_value=1.
        lens.use_raytrace_refraction=True
    f.box(u,back+.0635,z,.483,.004,.16,'room_clock_lens')
    f.b.define('room_clock_mask','#161518',.47)
    f.box(u,back+.0555,z,.485,.004,.162,'room_clock_mask')
    emit=back+.05775
    face=_segment(f,[True]*len(HOURS))
    glyphs=('abcdef','bc','abdeg','abcdg','bcfg','acdfg','acdefg','abc','abcdefg','abcdfg')
    for k in (-1,1):
        f.b.face([f.pt(u+.005*cos(tau*i/12),emit,z+.024*k+.005*sin(tau*i/12))
                  for i in range(12)],face)
    for j,dx in enumerate((-.166,-.065,.065,.166)):
        strokes=[glyphs[int(digits(h)[j])] for h in HOURS]
        for bar in 'abcdefg':
            mat=_segment(f,[bar in chars for chars in strokes])
            _digit(f,u+dx,emit,z,bar,mat)


def _unit(f,u,v,z):
    """Freestanding cabinet in the left corner of Y23. Louver sizes inferred."""
    f.box(u,v,z+.029,.51,.342,.058,'room_rail')
    f.box(u,v,z+.946,.513,.341,1.81,'room_ceiling')
    f.box(u,v+.167,z+.979,.463,.011,1.689,'white')
    f.box(u,v+.173,z+1.576,.424,.009,.345,'room_gasket')
    for j in range(11):
        f.box(u,v+.181,z+1.419+j*.031,.413,.019,.013,'room_shade0')
    for j in (-1,0,1):
        f.box(u+j*.112,v+.177,z+1.576,.006,.007,.337,'room_chair')
    f.box(u,v+.175,z+1.343,.427,.015,.047,'room_latch')
    f.box(u+.109,v+.184,z+1.343,.121,.006,.04,'room_gasket')
    f.sheet(u+.109,v+.1875,z+1.343,.114,.035,'room_mint')
    for dx,segments in ((.094,'abdeg'),(.114,'acdefg')):
        _digit(f,u+dx,v+.188,z+1.343,segments,'room_gasket',.21)
    f.line((u+.128,v+.188,z+1.351),(u+.128,v+.189,z+1.351),.0023,'room_gasket',10)
    f.line((u+.128,v+.189,z+1.351),(u+.128,v+.1892,z+1.351),.0011,'room_mint',10)
    _digit(f,u+.14,v+.188,z+1.342,'adef','room_gasket',.14)
    for dx in (-.14,-.095,-.05,-.005):
        f.line((u+dx,v+.182,z+1.343),(u+dx,v+.186,z+1.343),.012,'room_gasket',16)
        f.line((u+dx,v+.186,z+1.343),(u+dx,v+.188,z+1.343),.01,'room_ceiling',16)
    # Screen-printed power, mode, minus and plus marks on the four key caps.
    def symbol(dx,points):
        f.b.face([f.pt(u+dx+.001*x,v+.18825,z+1.343+.001*h) for x,h in points],'room_rail')
    for i in range(14):
        a,b=(i+1)*tau/16,(i+2)*tau/16
        symbol(-.14,[(r*sin(t),r*cos(t)) for t,r in ((a,4),(b,4),(b,5.6),(a,5.6))])
    f.sheet(u-.14,v+.18825,z+1.346,.0017,.007,'room_rail')
    for h in (1.34,1.343,1.346):
        f.sheet(u-.095,v+.18825,h,.01,.0016,'room_rail')
    for dx in (-.05,-.005):
        f.sheet(u+dx,v+.18825,z+1.343,.011,.0019,'room_rail')
    f.sheet(u-.005,v+.1883,z+1.343,.0019,.011,'room_rail')
    for j in range(28):
        f.box(u,v+.179,z+.197+j*.023,.401,.013,.006,'room_shade0')
    _print(f,u-.113,v+.1731,z+1.198,.101,.159,'efficiency')
    for dx in (-.23,.23):
        f.box(u+dx,v+.175,z+.899,.004,.008,1.452,'room_shade0')


def front(f,c,y,z,depth,bw):
    clock=c-.585*bw
    _display(f,clock,y,z+2.785)
    _unit(f,c-depth*.5+.463,y+.412,z)
    # Spare magnetic buttons left on the two stationary whiteboard leaves.
    for dx,h,color in ((-.5*bw+.083,2.233,'room_ink'),(-.5*bw+.131,2.224,'room_red'),
                       (.5*bw-.094,2.173,'room_jade')):
        x=c+dx
        f.line((x,y+.16,z+h),(x,y+.162,z+h),.014,'room_steel',16)
        f.line((x,y+.162,z+h),(x,y+.168,z+h),.016,color,20)
        f.line((x,y+.168,z+h),(x,y+.17,z+h),.0135,color,20)
    # Rubber grips and exposed screw heads at each end of the sliding handles.
    for dx in (-.039,.039):
        f.box(c+dx,y+.249,z+1.381,.018,.012,.136,'room_gasket')
        for dz in (-.082,.082):
            f.line((c+dx,y+.251,z+1.381+dz),(c+dx,y+.253,z+1.381+dz),
                   .004,'room_latch',10)
    # Branch the overhead raceway at the clock and both speaker boxes.
    for s in (1,-1):
        u=c+s*bw*SPEAKER_OFFSET
        end=c+s*(.5*bw+.176)
        box=u-s*.0395
        runs=((end,box),) if s>0 else ((box,clock-.022),(clock+.022,end))
        for a,b in runs:
            f.box((a+b)/2,y+.087,z+3.017,b-a,.026,.026,'room_ceiling')
        f.box(u,y+.16,z+2.94975,.032,.051,.0475,'room_latch')
        f.line((u-.115,y+.18,z+2.914),(u+.114,y+.18,z+2.914),.012,'room_chair',8)
        for j in (-1,1):
            f.line((u+.098*j,y+.18,z+2.914),(u+.098*j,y+.18,z+2.8995),
                   .009,'room_chair',6)


def windows(f,x,w,start,z,top):
    # Extend the existing external profiles inwards to the roller blind,
    # including the top-opening transom rebate. Bay pitch from _glazed_front.
    bay=f.length*(1.-.17-.011)/18.
    bar=-f.length*(.5-.011)
    for j in range(19):
        u=bar+j*bay
        if not x-.5*w< u <x+.5*w:
            continue
        f.box(u,-.344,(top+z)*.5,.051,.113,top-z,'room_rail')
        for dx in (-.026,.026):
            f.box(u+dx,-.333,(top+z)*.5,.007,.039,top-z,'room_gasket')
        for h in (.127,.737,2.887):
            f.line((u,-.399,z+h),(u,-.409,z+h),.0046,'room_latch',6)
        f.box(u,-.399,z+1.014,.087,.078,.094,'room_rail')
        f.line((u,-.416,z+.969),(u,-.571,z+.969),.023,'room_steel',9)
        f.line((u,-.571,z+.969),(u,-.571,z+1.081),.023,'room_steel',9)
    f.box(x,-.351,z+.408,w-.148,.103,.118,'room_gasket')
    f.box(x,-.419,z+.482,w-.148,.236,.038,'room_ceiling')
    f.line((x-w*.5+.064,-.571,z+1.095),(x+w*.5-.064,-.571,z+1.095),
           .024,'room_steel',16)
    f.box(x,-.349,z+2.997,w-.148,.096,.045,'room_rail')
    # Suspended ceiling fans and rods, as in the window-side classroom.
    for j,u in enumerate((x-w*.236,x+w*.253)):
        v=start-3.20
        h=top-.939
        f.b.cylinder(f.pt(u,v,top-.227),.048,.081,'room_ceiling',n=48,r2=.082)
        f.line((u,v,h+.024),(u,v,top-.213),.013,'room_latch',24)
        for dz,r,d,mat in [(.079,.074,.077,'room_shade0'),(.022,.126,.045,'room_ceiling'),
                           (-.008,.121,.022,'room_base'),(-.025,.119,.013,'room_ceiling'),
                           (-.048,.061,.039,'room_flash')]:
            # Rolled seams catch a narrow highlight under the rim.
            rim=min(.003,d*.21)
            f.b.cylinder(f.pt(u,v,h+dz),r,d-2*rim,mat,n=64)
            for sign in (-1,1):
                lo,hi=(r,r-rim) if sign>0 else (r-rim,r)
                f.b.cylinder(f.pt(u,v,h+dz+sign*(d-rim)*.5),lo,rim,mat,n=64,r2=hi)
        for k in range(21):
            a=k*tau/21
            f.line((u+.084*cos(a),v+.084*sin(a),h-.031),
                   (u+.107*cos(a),v+.107*sin(a),h-.031),.0021,'room_base',8)
        f.b.cylinder(f.pt(u,v,h-.069),.027,.003,'room_base',n=40)
        for k in range(3):
            a=.326+j*1.29+k*tau/3
            ring=((.101,-.023),(.173,-.051),(.668,-.054),(.686,-.037),
                  (.686,.062),(.661,.079),(.181,.043),(.101,.021))
            def point(s,t,dz=0.):
                # pt already maps out of wall coordinates. The arm must not
                # be transformed a second time by Wall.line.
                return f.pt(u+s*cos(a)-t*sin(a),v+s*sin(a)+t*cos(a),h+t*.172+dz)
            n=len(ring)
            verts=[point(s,t,dz) for dz in (-.0012,.0012) for s,t in ring]
            faces=[tuple(range(n)),tuple(reversed(range(n,2*n)))]
            faces.extend((i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n))
            f.b.mesh(verts,faces,'room_ceiling')
            f.b.rod(point(.104,0),point(.198,0),.011,'room_latch',20)
            for d in (-.021,.021):
                f.b.cylinder(point(.17,d,-.002),.004,.003,'room_steel',n=12)

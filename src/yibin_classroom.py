"""Y23 and Y24 classroom appliances. Room coordinates follow the teaching wall."""
from math import cos, sin, tau


def _display(f,u,v,z):
    # Static time for the 08:39 light setting of the interior inspection.
    # Form the segments in metal and red resin so the display can be
    # inspected edge-on. Wire conduit and cable are on the wall behind it.
    face='room_display'
    m=f.b.define(face,'#e12118',.33)
    if getattr(m,'node_tree',None):
        p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        p.inputs['Emission Color'].default_value=(.93,.009,.004,1.)
        p.inputs['Emission Strength'].default_value=.82
    f.box(u,v+.134,z,.655,.069,.193,'room_rail')
    f.box(u,v+.169,z,.628,.009,.163,'room_gasket')
    f.box(u,v+.175,z,.615,.004,.15,'room_marker')
    f.box(u,v+.099,z+.147,.021,.032,.18,'room_shade0')
    for dx in (-.231,.231):
        f.box(u+dx,v+.103,z,.041,.083,.133,'room_steel')
        f.line((u+dx,v+.167,z-.084),(u+dx,v+.171,z-.084),.004,'room_latch',7)
    for j,sign in enumerate(('abcdef','abcdefg',':','abcdg','abcdfg')):
        x=u+(j-2)*.106
        if sign==':':
            for k in (-1,1):
                f.sheet(x,v+.179,z+.024*k,.008,.011,face)
            continue
        for letter in sign:
            a,b,r=dict(a=(0,2,1),b=(1,1,0),c=(1,-1,0),d=(0,-2,1),
                       e=(-1,-1,0),f=(-1,1,0),g=(0,0,1))[letter]
            f.sheet(x+a*.031,v+.179,z+b*.026,.055 if r else .009,.009 if r else .044,face)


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
    f.sheet(u+.109,v+.184,z+1.343,.119,.037,'room_guide')
    for j in range(28):
        f.box(u,v+.179,z+.197+j*.023,.401,.013,.006,'room_shade0')
    f.sheet(u-.113,v+.178,z+1.198,.101,.159,'room_page')
    for j in range(4):
        f.sheet(u-.133+j*.007,v+.181,z+1.241-.022*j,.052+.014*j,.015,
                ('room_jade','room_mint','room_edge','room_rust')[j])
    for dx in (-.23,.23):
        f.box(u+dx,v+.175,z+.899,.004,.008,1.452,'room_shade0')


def front(f,c,y,z,depth):
    _display(f,c-1.792,y,z+2.785)
    _unit(f,c-depth*.5+.463,y+.412,z)
    # Fixings and a service box on the side of the whiteboard.
    for s in (1,-1):
        u=c+s*depth*.385
        f.box(u,y+.128,z+2.964,.053,.063,.152,'room_latch')
        f.line((u-.115,y+.18,z+2.914),(u+.114,y+.18,z+2.914),.012,'room_chair',8)
        for j in (-1,1):
            f.line((u+.098*j,y+.18,z+2.914),(u+.098*j,y+.18,z+2.834),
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

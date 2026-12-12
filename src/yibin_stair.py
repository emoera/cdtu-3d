"""Y03 stair soffits and glazed guards. Assumed fabrication details, in metres.

The existing slab in yibin_rooms and the outer flight in yibin_facades
set the datums. The folds below use the same local facade coordinates.
"""
from itertools import pairwise
from math import ceil, hypot
from random import Random


def finishes(b):
    """Powder coated sheet with slight waviness, runoff and rolled edges."""
    b.define('room_lobby_reveal', '#68645e', .69)
    b.define('room_lobby_laminate', '#598380', .21, .16)
    for name, colour in (('soffit','#dedbd1'), ('fascia','#d6d3cb')):
        m = b.define('room_lobby_'+name, colour, .484, .076)
        if not getattr(m,'node_tree',None) or m.get('lobby_finish'):
            continue
        from lookdev import Graph
        m['lobby_finish'] = True
        g = Graph(m.node_tree)
        p = next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        xyz = g.node('TexCoord',-2120,330,'折板坐标').outputs['Object']
        island = g.node('NewGeometry',-2120,920).outputs['Random Per Island']
        batch = g.remap(island,0.,1.,.89,1.055,-1850,950,'烤漆批次')
        patch = g.noise(xyz,2.74,3.1,-1800,432,'粉末涂层色差')
        tone = g.remap(patch,.24,.72,.86,1.057,-1520,413)
        coat = g.op('MULTIPLY',tone,batch,-1220,666)
        base = g.mix(m.diffuse_color,coat,1.,-968,608,'MULTIPLY')
        # Vertical streaks on the upstands and shorter streaks on the
        # underside. The same rain shadow crosses neighbouring sheets.
        scale = (4.,4.,.31) if name=='fascia' else (1.8,.68,1.)
        drag = g.vec('MULTIPLY',xyz,scale,-1855,-87)
        dirt = g.noise(drag,9.21,2.4,-1600,-138,'水渍')
        film = g.remap(dirt,.555,.733,0.,.185,-1310,-95)
        pool = g.remap(patch,.36,.685,1.,.07,-1310,192)
        soil = g.op('MULTIPLY',film,pool,-1014,72)
        g.set(p.inputs['Base Color'],g.mix(base,(.136,.107,.077,1.),soil,-635,547))
        satin = g.remap(patch,.24,.75,.328,.58,-925,-132)
        g.set(p.inputs['Roughness'],g.op('ADD',satin,soil,-600,-37))
        bow = g.noise(xyz,2.14,1.,-1449,-569,'板面起伏')
        stipple = g.noise(xyz,183.,2.,-1429,-940,'喷涂颗粒')
        tooth = g.bump(stipple,.23,.000103,-774,-518,'漆膜')
        g.set(tooth.node.inputs['Normal'],g.bump(bow,.58,.0028,-1066,-662,'冷弯'))
        g.set(p.inputs['Normal'],tooth)


def _panel(f, point, u0, u1, v0, v1, depth, mat, inward=False, bevel=.0024):
    """Closed tray with a narrow chamfer. point(u,v,d) follows the flight.

    In left handed facade coordinates the first ring winds towards the
    observer for a soffit. Reverse the faces on the other side of a return.
    """
    vertices = []
    # A coplanar support loop keeps the bevel normals from smoothing
    # across a metre-wide planar sheet in the close interior mesh.
    for d,cut in ((-.001,0.),(depth-bevel,0.),(depth,bevel),(depth,2*bevel)):
        for u,v in ((u0+cut,v0+cut),(u1-cut,v0+cut),
                    (u1-cut,v1-cut),(u0+cut,v1-cut)):
            vertices.append(f.pt(*point(u,v,d)))
    faces = [(3,2,1,0),(12,13,14,15)]
    for k in (0,4,8):
        for i in range(4):
            j = (i+1)%4
            faces.append((k+i,k+j,k+4+j,k+4+i))
    if inward:
        faces = [face[::-1] for face in faces]
    f.b.mesh(vertices,faces,mat)


def _clad(f, soffit, width, run, rise, name, sides=(), trim=.045):
    """Break the run at folded sheet stock lengths. Cut the two end pieces
    equally, leaving the longer intermediate pieces at full width.
    """
    from yibin_lobby import _button
    rng = Random('Y03 folded returns '+name)
    length = hypot(run,rise)
    count = max(2,ceil(length/1.23))
    pitch = min(1.20,length/(count-.42))
    cut = (length-(count-2)*pitch)*.5
    bounds = [0.]+[(cut+j*pitch)*run/length for j in range(count-1)]+[run]
    # The face of the recessed substrate remains visible through the
    # joints. A narrow folded hem leaves a drip channel along either edge.
    for i,(a,c) in enumerate(pairwise(bounds)):
        a += rng.uniform(.002,.0035)
        c -= rng.uniform(.002,.0035)
        depth = rng.uniform(.0066,.0083)
        _panel(f,soffit,a,c,trim+.014,width-trim-.014,depth,'room_lobby_soffit')
        for v in (0.,width-trim):
            _panel(f,soffit,a,c,v,v+trim,.0104,'room_lobby_soffit')
        for side,reverse,bottom,top in sides:
            face = rng.uniform(.007,.009)
            _panel(f,side,a,c,bottom,top,face,'room_lobby_fascia',reverse)
            # Return the lower fold around the face, leaving room for a
            # replaceable seal and a separate stainless nosing above it.
            _panel(f,side,a+.001,c-.001,bottom-.001,bottom+.039,.013,'room_lobby_fascia',reverse)
            _panel(f,side,a+.001,c-.001,top-.029,top+.001,.014,'room_lobby_alloy',reverse,.0013)
            if i:
                joint = bounds[i]
                _panel(f,side,joint-.008,joint+.008,bottom+.002,top-.002,
                       .0018,'room_lobby_reveal',reverse,.0006)
                for v in (top-.091,bottom+.093):
                    x,y,z = side(a+.032,v,face)
                    ex,ey,_ = side(a+.032,v,face+1.)
                    _button(f,x,y,z,ex-x,ey-y,.0084)


def cladding(f, left, start, end, low, deck, floor):
    """Folded lips and recesses below the two flights and the shared landing."""
    west = left-.916
    finishes(f.b)
    run = end-start
    rise = deck-low
    def z(u):
        return low+rise*u/run
    def under(u,v,d):
        return start+u,-.113+v,z(u)-.765-d
    def inside(u,v,d):
        return start+u,-.184-d,z(u)+v
    def outside(u,v,d):
        return start+u,1.919+d,z(u)+v
    _clad(f,under,2.025,run,rise,'lake',
          ((inside,True,-.762,.175),(outside,False,-.766,.078)))
    # One continuous underside replaces two abutting strips on the landing.
    # A second edge panel closes the short cheek towards the return flight.
    def landing(u,v,d):
        return west+v,1.912-u,low-.765-d
    def inner(u,v,d):
        return west-d,1.912-u,low+v
    _clad(f,landing,start-west,4.472,0.,'turn',((inner,True,-.760,.143),))
    def cheek(u,v,d):
        return start+.166+d,-.055-u,low+v
    for a,b in ((.003,1.201),(1.208,2.502)):
        _panel(f,cheek,a,b,-.753,.147,.008,'room_lobby_fascia')
        _panel(f,cheek,a+.001,b-.001,-.754,-.711,.012,'room_lobby_fascia')
        _panel(f,cheek,a+.001,b-.001,.122,.148,.013,'room_lobby_alloy')
    _panel(f,cheek,1.197,1.212,-.751,.145,.0018,'room_lobby_reveal',bevel=.0006)
    def gallery(u,v,d):
        return end+u,-.05+v,deck-.728-d
    from yibin_lake_section import GALLERY_END
    _clad(f,gallery,1.92,GALLERY_END-end,0.,'gallery')
    # The returning flight is narrower than the outer landing. Its underside
    # meets the existing side cheeks at +/-955 mm. Carry the joints around.
    def back(u,v,d):
        return left-.955+v,-2.407-u,low+(floor-low)*u/3.983-.464-d
    def east(u,v,d):
        return left+.955+d,-2.407-u,low+(floor-low)*u/3.983+v
    def west_side(u,v,d):
        return left-.955-d,-2.407-u,low+(floor-low)*u/3.983+v
    _clad(f,back,1.91,3.983,floor-low,'hall',
          ((east,False,-.464,.074),(west_side,True,-.464,.074)))


def guard(f,x0,y0,z0,x1,y1,z1,terminal):
    """Inboard glass supported at both ends by rubber-lined steel clamps."""
    from yibin_lobby import _button
    length = hypot(x1-x0,y1-y0)
    count = max(1,round(length/1.02))
    dx,dy = (x1-x0)/length,(y1-y0)/length
    alloy = 'room_lobby_alloy'
    def at(u,z,offset=0.):
        return x0+dx*u+dy*offset,y0+dy*u-dx*offset,z0+(z1-z0)*u/length+z
    def block(u,z,offset,w,d,h,m):
        # All rails run along one of the facade axes.
        width,depth = (w,d) if dx else (d,w)
        f.box(*at(u,z,offset),width,depth,h,m)
    f.line(at(0.,1.061),at(length,1.061),.035,alloy,24)
    f.line(at(0.,.209),at(length,.209),.012,'steel',12)
    for i in range(count+int(terminal)):
        u = i*length/count
        # A through-bolted anchor on the outside of the folded upstand.
        side = -1 if x0==x1 and terminal else 1
        f.line(at(u,.101),at(u,1.049),.024,'silver',18)
        f.line(at(u,.99),at(u,1.026),.029,alloy,20)
        f.line(at(u,1.018),at(u,1.03),.030,'room_gasket',16)
        f.line(at(u,.164),at(u,.241),.036,alloy,18)
        if dx and z0==z1:
            # The gallery fascia is set back from the sloping fascia.
            # A projecting cleat takes the base of this post to the slab.
            block(u,.046,-.021,.089,.119,.149,'steel')
            block(u,.121,-.021,.094,.125,.012,alloy)
        block(u,.116,side*.039,.085,.037,.215,'room_gasket')
        block(u,.116,side*.061,.078,.012,.209,alloy)
        for z in (.058,.173):
            _button(f,*at(u,z,side*.067),side*dy,-side*dx,.012)
    for i in range(count):
        a,b = i*length/count+.030,(i+1)*length/count-.030
        f.b.face([f.pt(*at(u,z)) for u,z in ((a,.22),(b,.22),(b,1.018),(a,1.018))],
                 'glass_room0')
        for v in (.22,1.018):
            f.b.face([f.pt(*at(u,v,d)) for u,d in ((a,-.005),(b,-.005),(b,.005),(a,.005))],
                     'room_lobby_laminate')
        for u,sgn in ((a,1),(b,-1)):
            block(u,.619,0.,.0028,.010,.798,'glass_room0')
            for v in (.319,.899):
                block(u-sgn*.013,v,0.,.031,.029,.044,'steel')
                block(u+sgn*.009,v,0.,.047,.015,.056,'room_gasket')
                for side in (-1,1):
                    block(u+sgn*.009,v,.012*side,.054,.009,.049,alloy)
                    _button(f,*at(u+sgn*.012,v,.0165*side),side*dy,-side*dx,.0082)


def return_glass(f,u,low,floor):
    """Clear both edges of the square posts and hold each pane on four pads.

    The first short bay is between the upper landing post and the first
    tread. At the foot, a terminal post catches the short last pane.
    """
    from yibin_lobby import _button
    alloy = 'room_lobby_alloy'
    def pt(s,h,side=0.):
        return u+side,-2.407-s,low-(low-floor)*s/3.983+h
    end = 3.958
    f.box(*pt(end,.554),.044,.044,1.094,'steel')
    f.box(*pt(end,.028),.088,.054,.054,alloy)
    f.box(*pt(end,1.049),.057,.048,.049,alloy)
    stations = [3.982*(j+.5)/16 for j in range(0,16,2)]+[end]
    for a,b in pairwise(stations):
        start,stop = a+.028,b-.028
        f.b.face([f.pt(*pt(s,h)) for s,h in (
            (start,.107),(stop,.107),(stop,1.05),(start,1.05))],'glass_room0')
        for s,sign in ((start,1),(stop,-1)):
            f.box(*pt(s,.5785),.011,.0027,.943,'glass_room0')
            for h in (.261,.822):
                p = pt(s+.016*sign,h)
                f.box(*p,.019,.057,.053,'room_gasket')
                for side in (-1,1):
                    f.box(p[0]+side*.013,p[1],p[2],.009,.056,.047,alloy)
                    _button(f,p[0]+side*.0175,p[1],p[2],side,0.,.0078)

"""Everyday objects for CDTU. Each build adds one local mesh to the campus kit.
Metres. +Z is up, -Y is forward. No placement or scene edits here.
"""
from math import cos, sin, pi
from random import Random

TAU = 2*pi
KINDS = ['bike', 'scooter', 'car', 'lamp', 'bench', 'bin', 'notice',
         'hoop', 'goal', 'bollard', 'rack', 'shelter', 'hydrant', 'yibin_bin']

# All paint is modelled opaque, including the reflective laminate on vehicles.
# This keeps the mesh predictable when shared between Cycles and glTF clients.
def _paint(b, color, rough=.32, metal=.33):
    return b.define("prp_"+color, '#'+color, rough, metal)


def _rodline(b, points, r, material, n=6):
    for p,q in zip(points, points[1:]):
        b.rod(p, q, r, material, n=n)


def _loft(b, rings, mat):
    """Sweep clockwise XZ outlines from nose to tail (+Y)."""
    n = len(rings[0])
    # Each ring starts at the lower left corner and visits upper left next.
    faces = [tuple(reversed(range(n))), tuple(range((len(rings)-1)*n, len(rings)*n))]
    for j in range(len(rings)-1):
        for i in range(n):
            a, c = j*n+i, j*n+(i+1)%n
            faces.append((a, c, c+n, a+n))
    b.mesh([point for ring in rings for point in ring], faces, mat)


def _shell(b, sections, color):
    # y, lower width/2, upper width/2, underside, top
    rings = []
    for y, w, u, z, top in sections:
        h = top-z
        a = [(-w*.88, y, z), (-w, y, z+.14*h), (-u, y, top-.17*h),
             (-u*.88, y, top-.025*h), (-u*.53, y, top)]
        rings.append(a+[(-x,y,k) for x,y,k in reversed(a)])
    _loft(b, rings, color)


def _ring(b, ctr, r, tube, mat, n, sides=6, horizontal=False, thickness=None):
    """Indexed torus. Axle along X for tyres, or along Z for the rim of a hoop."""
    x,y,z = ctr
    v, f = [], []
    for i in range(n):
        t = TAU*i/n
        for j in range(sides):
            u = TAU*j/sides
            d = r+tube*cos(u)
            h = (tube if thickness is None else thickness)*sin(u)
            a, c = d*cos(t), d*sin(t)
            v.append((x+a,y+c,z+h) if horizontal else (x+h,y+a,z+c))
            k, k2 = i*sides+j, ((i+1)%n)*sides+j
            nxt = (j+1)%sides-j
            f.append((k, k2, k2+nxt, k+nxt))
    b.mesh(v, f, mat)


def _car(b, seed):
    color = _paint(b, ['e2e3e1','39414b','c5c9ce','245268','f2ede0',
                        '781f24','1b1f26','929592'][seed%8], .235,.47)
    glass = _paint(b, '233744', .14, .45)
    n = (28,18,12)[min(2,b.lod)]
    # Wheel wells cut into the outer silhouette by lifting the lower edge.
    section = [(-2.31,.78,.72,.245,.61),(-2.22,.866,.824,.19,.723)]
    for yc in [-1.395, 1.375]:
        for dy, z in [(-.416,.184),(-.359,.411),(-.257,.583),
                      (-.14,.654),(0,.682),(.14,.654),(.257,.583),(.359,.411),(.416,.184)]:
            y = yc+dy
            section.append((y,.913,.899,z,.88 + min(0,y+.91)*.117 + .035*y))
    section.extend([(2.18,.884,.859,.21,.931),(2.31,.806,.78,.29,.85)])
    _shell(b,section,color)
    _shell(b,[(-2.24,.63,.66,.235,.52),(-1.8,.663,.672,.15,.725),
              (1.83,.663,.672,.15,.825),(2.219,.69,.70,.26,.74)],'rubber')
    # Curved side glass, front and rear windscreen share one closed cabin.
    _shell(b,[(-1.23,.824,.785,.781,.861),(-1.05,.843,.785,.824,.965),
              (-.49,.862,.699,.855,1.342),(-.25,.866,.681,.862,1.407),
              (.33,.869,.677,.88,1.439),(.892,.853,.689,.893,1.38),
              (1.543,.816,.774,.919,.991),(1.658,.797,.781,.916,.951)],glass)
    _shell(b,[(-.525,.656,.609,1.312,1.358),(-.281,.695,.597,1.355,1.442),
              (.338,.692,.608,1.391,1.464),(.88,.698,.605,1.339,1.418),
              (1.02,.68,.633,1.282,1.342)],color)
    for s in [-1,1]:
        for yc in [-1.395,1.375]:
            _ring(b,(s*.79,yc,.325),.26,.065,'rubber',n,8 if not b.lod else 6,thickness=.117)
            b.rod((s*.678,yc,.325),(s*.891,yc,.325),.22,'frame',n=n)
            if b.lod < 2:
                _ring(b,(s*.895,yc,.325),.207,.011,'silver',n,4)
                for i in range(7):
                    t = i*TAU/7
                    b.rod((s*.902,yc,.325),(s*.898,yc+.205*cos(t),.325+.205*sin(t)),
                          .037,'silver',n=4,r2=.016)
                b.rod((s*.9,yc,.325),(s*.924,yc,.325),.053,'steel',n=10)
            else:
                b.rod((s*.891,yc,.325),(s*.90,yc,.325),.192,'silver',n=10)
        _rodline(b,[(s*.80,-1.198,.854),(s*.698,-.47,1.319),
                    (s*.676,-.235,1.39),(s*.687,.886,1.365),
                    (s*.8,1.58,.953)],.042,color)
        b.rod((s*.862,.146,.865),(s*.69,.211,1.38),.042,'black',n=5)
        b.rod((s*.86,.925,.903),(s*.703,.839,1.346),.037,'frame',n=5)
        b.rod((s*.861,-1.148,.84),(s*.857,1.543,.938),.012,'silver',n=4)
        b.box((s*.901,0,.206),(.032,1.91,.045),'frame')
        b.box((s*.875,-.837,.955),(.177,.055,.045),'black')
        b.sphere((s*.97,-.824,1.003),(.108,.093,.066),color,n=10,rings=5)
        b.sphere((s*.97,-.755,1.003),(.087,.029,.051),'silver',n=8,rings=4)
        b.box((s*.638,-2.267,.612),(.43,.094,.109),'light',rot=s*.21)
        b.box((s*.627,2.281,.758),(.474,.092,.143),'red',rot=-s*.149)
        if b.lod < 2:
            b.box((s*.625,2.333,.752),(.31,.012,.023),'light',rot=-s*.149)
            b.box((s*.635,-2.298,.572),(.37,.055,.024),'silver',rot=s*.21)
            b.box((s*.646,-2.301,.339),(.198,.041,.041),'black')
            for y in [-.043,.763]:
                b.box((s*.908,y,.759+y*.044),(.029,.149,.032),color)
                b.box((s*.915,y,.74+y*.044),(.01,.124,.008),'frame')
            for y in [-.872,.121,.907]:
                b.rod((s*.914,y,.21),(s*.901,y+.039,.809),.004,'frame',n=4)
    b.box((0,-2.31,.481),(.866,.036,.204),'black')
    for i in range(3 if b.lod < 2 else 1):
        b.box((0,-2.332,.553-i*.06),(.819,.012,.009),'silver')
    b.box((0,-2.293,.31),(1.093,.043,.062),'frame')
    for s,z in [(-1,.407),(1,.606)]:
        b.box((0,2.345*s,z),(.456,.024,.148),'silver')
        b.box((0,2.359*s,z),(.441,.015,.135), _paint(b, '1f4b94' if seed%3 else '67b893'))


def _basket(b, y, z, w, d, h):
    mat = 'frame'
    b.box((0,y,z),(w*.81,d*.78,.014),mat)
    for k in ([.45,1.] if b.lod == 0 else [1.]):
        a,c = w*(.4+.1*k),d*(.4+.1*k)
        p = [(a*i,y+c*j,z+h*k) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1),(-1,-1)]]
        _rodline(b,p,.009,mat,5)
    for s in (-1,1):
        for t in ([-1,-.5,0,.5,1] if not b.lod else [-1,0,1]):
            b.rod((.4*w*s,y+.39*d*t,z),(.5*w*s,y+.5*d*t,z+h),.004,mat,n=4)
            if -1<t<1:
                b.rod((.4*w*t,y+.39*d*s,z),(.5*w*t,y+.5*d*s,z+h),.004,mat,n=4)


def _two_wheeler(b, seed, ebike):
    color = _paint(b, (['e8e3cb','688486','ae4640','252d30','a7bbae','cca283']
                       if ebike else ['e4aa31','368fa4','222933','b24836','a0a7ae','298683'])[seed%6])
    tire = .046 if ebike else .025
    radius = .228 if ebike else .345
    y0 = -.596 if ebike else -.54
    y1 = .591 if ebike else .527
    n = (28,18,12)[min(2,b.lod)]
    for y in (y0,y1):
        _ring(b,(0,y,radius),radius-tire,tire,'rubber',n,6 if b.lod==0 else 4)
        r = radius-2*tire
        if b.lod != 2:
            _ring(b,(0,y,radius),r,.012,'silver',n,4)
        b.rod((-.082,y,radius),(.082,y,radius),.103 if ebike else .032,'steel',n=10)
        count = (6 if ebike else [16,8,4][min(2,b.lod)])
        for i in range(count):
            t = i*pi/count
            dy,dz = r*cos(t),r*sin(t)
            b.rod((0,y-dy,radius-dz),(0,y+dy,radius+dz),.021 if ebike else .00245,
                  'silver',n=4)
        if b.lod < 2:
            points = [(0,y+(radius+.024)*cos(t*.23+.34), radius+(radius+.024)*sin(t*.23+.34))
                      for t in range(11)]
            _rodline(b,points,.034 if ebike else .014,color if ebike else 'steel',5)
    if ebike:
        _shell(b,[(-.588,.08,.088,.57,.731),(-.45,.159,.18,.25,.837),
                  (-.368,.176,.173,.143,.737),(-.219,.188,.163,.128,.253),
                  (.209,.189,.188,.127,.263),(.39,.173,.163,.243,.333)],color)
        _shell(b,[(.039,.134,.131,.214,.494),(.153,.212,.186,.21,.656),
                  (.45,.198,.193,.442,.657),(.812,.154,.144,.537,.669)],color)
        b.box((0,-.073,.251),(.324,.329,.038),'rubber')
        b.sphere((0,.393,.684),(.196,.372,.084),'rubber')
        b.box((0,.808,.611),(.217,.047,.073),'red')
        b.sphere((0,-.486,.94),(.153,.115,.112),color)
        b.sphere((0,-.57,.94),(.104,.046,.084),'light')
        _basket(b,-.679,.545,.341,.289,.229)
        for s in (-1,1):
            b.rod((s*.093,.169,.283),(s*.073,.602,.222),.034,'frame')
            b.rod((s*.102,.589,.225),(s*.153,.694,.552),.023,'steel')
            b.rod((s*.167,-.393,.961),(s*.32,-.461,1.151),.009,'frame')
            b.sphere((s*.32,-.461,1.151),(.061,.03,.041),'frame',n=8,rings=4)
        handle_z, handle_y = .962, -.452
    else:
        crank = (0,.072,.316)
        seat = (0,.208,.798)
        head = (0,-.435,.764)
        for s in (-1,1):
            rear = (s*.054,y1,radius)
            _rodline(b,[crank,rear,seat],.013,color)
            if b.lod < 2:
                b.rod((s*.052,.441,.721),rear,.008,'frame')
                b.rod((s*.079,.072,.316),(s*.079,.072+.144*s,.292),.011,'silver')
                b.box((s*.126,.072+.144*s,.292),(.093,.086,.024),'rubber')
        _rodline(b,[seat,crank,(0,-.456,.596),head],.024,color)
        b.rod(seat,head if seed%2 else (0,-.451,.608),.018,color)
        if not seed%2:
            b.rod((0,.153,.589),(0,-.461,.553),.017,color)
        b.rod((0,.176,.696),(0,.235,.901),.017,'silver')
        b.sphere((0,.218,.897),(.104,.151,.043),'rubber',n=10,rings=4)
        if b.lod<2:
            b.box((0,.54,.722),(.154,.392,.022),'frame')
            b.box((0,.73,.708),(.066,.027,.037),'red')
            _ring(b,(-.054,.072,.316),.087,.01,'steel',14,4)
            for z in (-1,1):
                b.rod((-.054,.072,.316+.083*z),(-.054,y1,radius+.039*z),.007,'frame',n=4)
            if not seed%2:
                b.rod((0,-.447,.708),(0,-.665,.708),.016,'frame')
                _basket(b,-.665,.719,.345,.287,.209)
        handle_z,handle_y = 1.037,-.371
    for s in (-1,1):
        b.rod((s*.066,y0,radius),(s*.032,-.454,.611),.024 if ebike else .014,color)
        b.rod((0,handle_y,handle_z),(s*.231,handle_y+.045,handle_z+.023),.015,'silver')
        b.rod((s*.195,handle_y+.041,handle_z+.023),(s*.315,handle_y+.069,handle_z+.026),.021,'rubber')
    b.rod((0,-.46,.591),(0,handle_y,handle_z),.024,'steel')
    b.rod((-.069,.22,.243),(-.209,.338,.006),.012,'frame')


def _lamp(b, seed):
    metal = _paint(b,'566269',.39,.6)
    for z,r,h,top in [(.062,.224,.124,.207),(.197,.147,.171,.127),(.522,.125,.51,.109),
                      (3.511,.089,5.51,.052),(6.274,.068,.083,.061)]:
        b.cylinder((0,0,z),r,h,metal,n=12,r2=top)
    _rodline(b,[(0,0,6.11),(0,-.117,6.305),(0,-.346,6.443),(0,-1.127,6.59)],.047,'steel',8)
    b.rod((0,0,5.891),(0,-.868,6.547),.023,metal)
    b.sphere((0,-1.239,6.593),(.227,.411,.094),metal)
    b.sphere((0,-1.258,6.542),(.197,.371,.064),'light')
    if not b.lod:
        for s in [-1,1]:
            for t in [-1,1]:
                b.cylinder((s*.12,t*.12,.139),.018,.033,'silver',n=6)


def _bench(b, seed):
    for x in (-.704,.704):
        b.box((x,0,.036),(.119,.517,.072),'frame')
        for s in (-1,1):
            b.rod((x,s*.193,.039),(x,s*.159,.421),.042,'frame')
        _rodline(b,[(x,-.291,.398),(x,.208,.398),(x,.35,.866)],.034,'frame')
        _rodline(b,[(x,-.157,.41),(x,-.195,.598),(x,.266,.598)],.023,'steel')
    woods = [_paint(b,col,.57,.02) for col in ('935d3a','865032','9b6640')]
    for i in range(9):
        y,z = (-.234+i*.097,.448) if i<5 else (.204+(i-5)*.029,.539+(i-5)*.093)
        b.box((0,y,z),(1.86,.086,.041) if i<5 else (1.86,.044,.081),woods[(i+seed)%3])
        if b.lod==0:
            for x in [-.704,.704]:
                if i<5:
                    b.cylinder((x,y,.47),.008,.005,'silver',n=6)
                else:
                    b.rod((x,y-.026,z),(x,y,z),.008,'silver',n=6)


def _bin(b, seed):
    b.box((0,0,.058),(.981,.492,.116),'stone')
    b.box((0,0,.558),(.924,.433,.884),'frame')
    b.box((0,0,1.013),(.976,.493,.065),'silver')
    for s, col in [(-1,'2c6789'),(1,'42685c')]:
        b.box((s*.225,0,.422),(.415,.453,.601), _paint(b,col))
        for side in [-1,1]:
            b.box((s*.225,side*.218,.856),(.37,.016,.169),'black')
            b.box((s*.225,side*.239,.746),(.408,.067,.028),'silver')
            b.box((s*.225,side*.228,.523),(.147,.009,.019),'white')


# Yibin print layouts. Seeds 0 and 1 keep the loose sheets used at Pidu.
# Backing, masthead, poster ink, paper stock, lower and upper rows.
# 'P' spans both rows, '+' is a single sheet and '.' leaves the felt exposed.
NOTICE_LAYOUTS = {
    2: ('75807e','80251f','355e7b',('e5e5dc','b9cfdb','ede2cb'),'PPP+++.+', 'PPP+++++'),
    3: ('806957','315663','c18c42',('e4c5aa','f1e8cc','ebede0'),'+.+..+PP', '+++.++PP'),
    4: ('56716f','80251f','7e4140',('ece5d7','e5c9b9','dadbd0'),'++.PP+++', '.++PP++.'),
    5: ('555f69','3e536e','428077',('cbd8d0','e9e3d3','dbdeea'),'++PPPP.+', '++PPPP++'),
}


def _poster(b, row, ink):
    """A two-row print with a graphic, title and short blocks of small type."""
    span = row.count('P')
    x = (row.index('P') + span/2 - 4)*.334
    w = span*.334 - .076
    stock = _paint(b,ink,.76,0)
    b.box((x,-.092,1.344),(w,.012,.816),stock)
    if b.lod >= 2:
        return
    left = x - .44*w
    for z, width, h in ((1.662,.57,.042),(1.606,.34,.012)):
        b.box((left+width*w/2,-.1,z),(width*w,.003,h),'white')
    if span == 2:
        # Portrait chart.
        for k,h in enumerate((.12,.24,.18,.32,.27,.38)):
            b.box((left+(.07+.145*k)*w,-.1,1.136+h/2),(.09*w,.003,h),'white')
    elif span == 4:
        # A wide architectural print with ribbon windows.
        for offset,width,floors in ((.01,.24,3),(.27,.18,7),(.47,.4,4)):
            cx = left + (offset+width/2)*w
            h = .046*(floors+1)
            b.box((cx,-.1,1.136+h/2),(width*w,.003,h),'white')
            for k in range(floors):
                b.box((cx,-.103,1.182+.046*k),((width-.035)*w,.002,.019),stock)
    else:
        # A two-colour landscape print, drawn in the local XZ plane.
        b.rod((x+.23*w,-.099,1.449),(x+.23*w,-.101,1.449),.076,'white',n=24)
        heights = (1.22,1.331,1.26,1.45,1.323,1.265,1.36,1.257)
        for k,(a,c) in enumerate(zip(heights,heights[1:])):
            u = left + k*.88*w/7
            v = u + .88*w/7
            b.face([(u,-.103,1.142),(v,-.103,1.142),(v,-.103,c),(u,-.103,a)],'white')
    for k,fraction in enumerate((.43,.78,.85,.83,.66,.87)):
        width = fraction*w
        b.box((left+width/2,-.1,.987+.016*k),(width,.003,.006),'white')


def _notice(b, seed):
    rng = Random(seed)
    layout = NOTICE_LAYOUTS.get(seed)
    backing, header = 'paving','sign'
    paper_colors = ('d2e1eb','f9efde','edd8cd','f7f7f0')
    if layout:
        felt, title, ink, paper_colors, bottom, top = layout
        backing = _paint(b,felt,.88,0)
        header = _paint(b,title,.48,.08)
    for x in (-1.324,1.324):
        b.cylinder((x,0,.081),.111,.162,'stone')
        b.cylinder((x,0,1.107),.063,2.22,'steel')
    b.box((0,0,1.467),(2.896,.142,1.31),'frame')
    b.box((0,-.074,1.467),(2.772,.024,1.21),backing)
    b.box((0,-.096,1.939),(2.759,.031,.242),header)
    b.box((0,0,2.173),(3.108,.624,.082),'steel')
    # Geometric notices sit in front of the backing and do not depend on UVs.
    if layout:
        _poster(b,bottom,ink)
    colors = [_paint(b,k,.72,0) for k in paper_colors]
    for i in range(8):
        for j in range(2):
            x = (i-3.5)*.334+rng.uniform(-.018,.018)
            z = 1.129+j*.441+rng.uniform(-.024,.024)
            if layout:
                if (bottom,top)[j][i] != '+':
                    continue
            elif rng.random() < .12:
                continue
            b.box((x,-.092,z),(.249,.012,.364), rng.choice(colors))
            b.box((x,-.1,z+.117),(.194,.007,.034),rng.choice(['sign','glass_dark','frame']))
            if b.lod < 2:
                # Small ink marks and monochrome graphic blocks. These do not
                # represent actual event dates, contact details or announcements.
                paper=Random(seed*100+13*i+j)
                ink=_paint(b,'64635c',.86,0)
                tone=_paint(b,paper.choice(['305866','ba744f','996047','638f90']),.78,0)
                if (i+j)%3==1:
                    b.box((x,-.101,z+.024),(.202,.003,.125),tone)
                    for k in range(6):
                        h=paper.uniform(.014,.082)
                        b.box((x-.071+k*.028,-.104,z-.019+h/2),(.012,.002,h),'white')
                for k in range(8 if (i+j)%3==1 else 17):
                    w=paper.uniform(.104,.179) if k%6==0 else paper.uniform(.18,.208)
                    b.box((x-.102+w*.5,-.103,z-.140+k*.013),(w,.003,.0038),ink)
                if i%3==0:
                    b.rod((x+.075,-.106,z-.115),(x+.075,-.110,z-.115),.013,'sign',n=12)
    if b.lod < 2:
        b.text('公  告  栏',(0,-.118,1.937),.233,'white',depth=.003)
        b.text('手脑并用  学做合一',(.862,-.118,1.93),.101,'white',depth=.002)
        b.text('CDTU   /   1913',(-.89,-.118,1.93),.104,'white',depth=.002)


def _hoop(b, seed):
    green = _paint(b,'418f44' if seed%2 else '23675d')
    board = 'plaster'
    if seed%2:
        board = b.define('prp_hoop_glass','#b3d2d1',.24,.15)
        board.diffuse_color=(*board.diffuse_color[:3],.26)
        board.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value=.26
    b.box((0,.105,.251),(.894,1.629,.502),green)
    b.box((0,-.539,.965),(.449,.32,1.929),green)
    for x in [-.166,.166]:
        _rodline(b,[(x,.625,.422),(x,-.531,1.823),(x,-1.22,3.324),(x,-1.773,3.324)],.081,green)
        b.rod((x,-.495,1.185),(x,-1.732,3.246),.054,'steel')
        b.rod((x,-1.124,3.24),(x*4,-1.772,3.677),.034,green)
    b.box((0,-1.8,3.425),(1.8,.063,1.05),board)
    for w,h,z,mat in [(1.785,1.04,3.425,green),(.588,.443,3.252,'red')]:
        for s in [-1,1]:
            b.box((w*.5*s,-1.846,z),(.035,.034,h),mat)
            b.box((0,-1.846,z+h*.5*s),(w,.034,.035),mat)
    b.box((0,-1.913,3.026),(.124,.2,.052),'red')
    _ring(b,(0,-2.218,3.041),.235,.01,'red',24,6,True)
    if b.lod < 2:
        for i in range(12):
            t = TAU*i/12
            for s in [-1,1]:
                p = [(r*cos(t+s*q),-2.218+r*sin(t+s*q),z)
                      for r,z,q in [(.225,3.035,0),(.136,2.864,.381),(.108,2.658,.91)]]
                _rodline(b,p,.0038,'white',4)


def _goal(b, seed):
    _rodline(b,[(-3.72,0,0),(-3.72,0,2.5),(3.72,0,2.5),(3.72,0,0)],.06,'white',10)
    for x in [-3.72,3.72]:
        _rodline(b,[(x,0,2.49),(x,.982,2.435),(x,1.65,.043),(x,0,.043)],.035,'steel')
    b.rod((-3.72,1.65,.043),(3.72,1.65,.043),.032,'white')
    if b.lod < 2:
        n = 54 if b.lod==0 else 32
        for i in range(1,n):
            x = (i/n-.5)*7.44
            _rodline(b,[(x,0,2.48),(x,.982,2.435),(x,1.65,.043)],.005,'white',4)
        for j in range(18):
            y,z = .982+.668*j/18,2.435-2.392*j/18
            _rodline(b,[(-3.72,0,z),(-3.72,y,z),(3.72,y,z),(3.72,0,z)],.005,'white',4)
        for j in range(1,8):
            y = .982*j/8
            z = 2.48-.045*j/8
            _rodline(b,[(-3.72,y,.043),(-3.72,y,z),(3.72,y,z),(3.72,y,.043)],.005,'white',4)


def _bollard(b, seed):
    b.cylinder((0,0,.044),.105,.088,'steel')
    b.cylinder((0,0,.319),.079,.638,'silver')
    b.cylinder((0,0,.524),.081,.061,'red')
    b.sphere((0,0,.636),(.08,.08,.044),'steel',n=12,rings=4)


def _rack(b, seed):
    for s in [-1,1]:
        b.box((0,.207*s,.027),(3.6,.045,.054),'steel')
    for i in range(5):
        for s in [-1,1]:
            x = (i-2)*.72+s*.067
            _rodline(b,[(x,-.206,.033),(x,-.155,.306),(x,.114,.38),(x,.206,.033)],.012,'silver')


def _shelter(b, seed):
    roof = _paint(b,'526f80',.36,.23)
    for x in [-2.817,0,2.817]:
        b.box((x,1.052,.093),(.218,.279,.186),'concrete')
        b.box((x,1.052,1.281),(.091,.112,2.551),'steel')
        b.rod((x,1.052,1.854),(x,-.69,2.553),.048,'steel')
        b.box((x,0,2.591),(.076,2.697,.092),'frame')
    for s in [-1,1]:
        b.box((0,s*1.287,2.662),(5.984,.081,.081),'steel')
    b.box((0,0,2.731),(6,2.722,.069),roof)
    if b.lod < 2:
        for i in range(24):
            b.box(((i-11.5)*.25,0,2.773),(.035,2.715,.021),'steel')


def _hydrant(b, seed):
    """Above-ground street fire hydrant, as beside the road in front of the
    Yibin gymnasium (reference 02). Proportions follow the common Chinese
    SS100/65 pattern; every size here is an estimate, not a measurement.
    Two 65 mm side outlets, one 100 mm outlet facing -Y."""
    red = _paint(b, 'b3261e', .38, .12)
    cap = _paint(b, 'c9c6bd', .42, .55)
    n = 16 if b.lod < 2 else 8
    b.cylinder((0, 0, .02), .16, .04, 'concrete', n=n)        # cast plinth
    b.cylinder((0, 0, .055), .125, .03, red, n=n)             # base flange
    b.cylinder((0, 0, .41), .085, .71, red, n=n, r2=.078)     # barrel
    b.cylinder((0, 0, .655), .112, .045, red, n=n)            # outlet collar
    b.cylinder((0, 0, .79), .092, .19, red, n=n, r2=.082)     # bonnet
    b.sphere((0, 0, .885), (.082, .082, .05), red, n=n, rings=4)
    b.cylinder((0, 0, .945), .026, .07, red, n=8)             # operating nut
    for sx in (-1, 1):
        b.rod((sx*.07, 0, .58), (sx*.16, 0, .58), .036, red, n=n//2)
        b.rod((sx*.16, 0, .58), (sx*.19, 0, .58), .046, cap, n=n//2)
    b.rod((0, -.07, .5), (0, -.17, .5), .055, red, n=n//2)
    b.rod((0, -.17, .5), (0, -.205, .5), .066, cap, n=n//2)
    if b.lod < 2:
        for sx in (-1, 1):  # cap chains
            b.rod((sx*.19, 0, .55), (sx*.08, -.04, .64), .004, 'steel', n=4)
        for k in range(6):  # flange bolts
            a = k*TAU/6
            b.cylinder((.108*cos(a), .108*sin(a), .075), .009, .012, 'steel', n=6)


def _yibin_bin(b, seed):
    """Stainless two-way sorting bin with a cigarette tray, after the bin by
    the library (reference 06). Overall about 1.0 x 0.42 x 0.95 m, estimated
    from the photo; not measured. Front faces -Y."""
    w, d, h = 1.0, .42, .95
    steel = _paint(b, 'b9bcbc', .27, .82)
    label = _paint(b, 'e9eaea', .55, 0)
    inner = 'black'
    # Four square corner posts and a lid that overhangs front and back.
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box((sx*(w/2-.02), sy*(d/2-.02), (h-.04)/2), (.035, .035, h-.04), steel)
    b.box((0, 0, h-.02), (w+.03, d+.07, .04), steel)
    if b.lod < 2:  # rolled front and back edges of the lid
        for sy in (-1, 1):
            b.rod((-(w+.03)/2, sy*(d+.07)/2, h-.02), ((w+.03)/2, sy*(d+.07)/2, h-.02), .02, steel, n=8)
    for sx in (-1, 1):  # closed side panels
        b.box((sx*(w/2-.008), 0, .49), (.012, d-.04, .8), steel)
    b.box((0, 0, .09), (w-.04, d-.04, .02), steel)              # floor tray
    b.box((0, 0, .7), (w-.04, d-.04, .02), steel)               # mid rail deck
    b.box((0, 0, h-.07), (w-.04, d-.06, .03), inner)            # shadow below lid
    for s in (-1, 1):
        x = s*(w/4)
        # Lower doors with a white printed panel and a small keyhole.
        for sy in (-1, 1):
            y = sy*(d/2-.006)
            b.box((x, y, .395), (w/2-.05, .012, .58), steel)
            b.box((x, y+sy*.004, .36), (w/2-.13, .006, .36), label)
            if b.lod < 2:
                b.cylinder((x - s*.17, y+sy*.008, .6), .01, .008, 'black', n=8)
        # Upper throw openings: a dark slot behind a bevelled steel frame.
        if s > 0:
            b.box((x, -d/2+.01, .815), (w/2-.07, .02, .17), steel)
            b.box((x, -d/2+.004, .815), (w/2-.13, .012, .11), inner)
    # Cigarette tray box at the upper left, with three louvre slots.
    tx = -w/4
    b.box((tx, -d/2+.03, .815), (.2, .09, .2), steel)
    if b.lod < 2:
        for k in range(3):
            b.box((tx, -d/2-.018, .86-.035*k), (.12, .012, .014), inner)
    b.box((tx+.15, -d/2+.004, .815), (.08, .012, .17), steel)


def build(b,kind,seed=0):
    """Construct one origin-centred prop. Place linked instances in the caller."""
    if kind in ('bike','scooter'):
        return _two_wheeler(b,seed,kind=='scooter')
    generators = {'car':_car,'lamp':_lamp,'bench':_bench,'bin':_bin,'notice':_notice,
                  'hoop':_hoop,'goal':_goal,'bollard':_bollard,'rack':_rack,'shelter':_shelter,
                  'hydrant':_hydrant,'yibin_bin':_yibin_bin}
    generators[kind](b,seed)

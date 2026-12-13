"""Parked two-wheelers for Yibin stills and film. One linked mesh per model.

Illustrative commuter vehicles, in metres with local -Y forward. The manifest
sets every position, heading and scale. Never switch models between frames.
"""

from itertools import cycle
from math import cos, radians, sin, tau
from random import Random

from props import NOTICE_LAYOUTS, _ring, _rodline, _shell

# Four body styles, each supplied with four paint and accessory combinations.
PAINT = {
    'scooter': ('e4d9b9', '455b6b', '962d33', '718687',
                '899f95', '2a2e36', 'dcded8', '9d6a59',
                '732c32', 'b8c1bc', '283643', 'd1b088',
                '373d41', '437576', '557183', 'deded1'),
    'bike': ('d39b35', '2f444f', '884738', '317787',
             '697c75', '263134', 'd4c8ac', '604543',
             '357487', 'a8a8a6', '367665', 'c99d49',
             '712c33', '344360', '6a817d', '363839'),
}


def fleet(items):
    """Assign shared models and board layouts in entrance order."""
    rng = Random(427)
    previous = {k: [] for k in PAINT}
    layouts = cycle(NOTICE_LAYOUTS)
    scooters = []
    seeds = {}
    for i, (kind, *_) in enumerate(items):
        if kind == 'notice':
            seeds[i] = next(layouts)
        if kind in PAINT:
            recent = previous[kind]
            options = [v for v in range(len(PAINT[kind]))
                       if v not in recent[-8:] and (not recent or v % 4 != recent[-1] % 4)]
            seeds[i] = rng.choice(options)
            recent.append(seeds[i])
            if kind == 'scooter':
                scooters.append(i)

    # Repeated red bodywork stands out even across separate entrances. Space
    # these models by at least two five-slot racks where the stock permits.
    # A second pass keeps the other draws and the clearance poses unchanged.
    red = (2,8)
    models = previous['scooter']
    for j, row in enumerate(scooters):
        if models[j] not in red or models[j] not in models[max(0,j-10):j]:
            continue
        near = models[max(0,j-8):j+9]
        adjacent = {v % 4 for v in models[j-1:j+2]}
        options = [v for v in range(len(PAINT['scooter']))
                   if v not in red and v not in near and v % 4 not in adjacent]
        if options:
            models[j] = seeds[row] = rng.choice(options)
    return seeds


def _finish(b, name, colour, roughness, metal=0., coat=0.):
    mat = b.define('yb_cycle_' + name, '#' + colour, roughness, metal)
    if coat:
        shader = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        shader.inputs['Coat Weight'].default_value = coat
        shader.inputs['Coat Roughness'].default_value = .16
    return mat


def _palette(b):
    # Opaque smoked lenses backed by metal. All parked lamps are unpowered.
    _finish(b, 'lens', '849297', .205, .54, .38)
    _finish(b, 'tail', '842027', .21, .22, .47)
    _finish(b, 'amber', 'b76c27', .31, .21, .24)
    _finish(b, 'trim', '292b2e', .45, .08)
    _finish(b, 'alloy', 'a6a8a9', .28, .8)
    _finish(b, 'wheel', '494d51', .34, .64)
    _finish(b, 'tyre', '252527', .78)
    _finish(b, 'vinyl', '262327', .56)
    _finish(b, 'saddle', '664435', .47)
    _finish(b, 'visor', '28343b', .175, .31, .5)


def _wheel(b, y, r, electric, rear, seed):
    # Multiples of four give both tyres an exact contact sample at z=0.
    n = 24 if b.lod else 36
    tyre = (.041 if seed % 4 != 3 else .034) if electric else .022
    rim = r - 2 * tyre
    _ring(b, (0, y, r), r-tyre, tyre, 'yb_cycle_tyre', n, 6 if b.lod else 10)
    _ring(b, (0, y, r), rim, .012, 'yb_cycle_alloy', n, 4,
          thickness=tyre * .86)
    hub = (.098 if rear else .054) if electric else .026
    b.rod((-.057,y,r),(.057,y,r),hub,'yb_cycle_wheel', n=16)
    b.rod((-.079,y,r),(.079,y,r),.012,'yb_cycle_alloy', n=6)
    count = (5 + seed % 3) if electric else (16 if b.lod else 28)
    for j in range(count):
        t = tau * (j + .23) / count
        x = 0 if electric else (.035 if j % 2 else -.035)
        start = (x, y + .92*hub*cos(t-.41), r + .92*hub*sin(t-.41))
        end = (0, y + rim*cos(t), r + rim*sin(t))
        b.rod(start, end, .019 if electric else .0018, 'yb_cycle_alloy', n=4,
              r2=.011 if electric else .0018)
    if electric and not rear:
        b.rod((-.049,y,r),(-.043,y,r),.083,'yb_cycle_alloy',n=16)
        b.box((-.051,y+.056,r+.047),(.032,.035,.074),'yb_cycle_trim')
    if not electric and not b.lod:
        b.box((0,y+r*.68,r),(.009,.068,.019),'yb_cycle_amber')


def _mudguard(b, y, r, electric, rear, paint):
    """Convex section swept around the tyre. Short leading lip, longer tail."""
    half = .058 if electric else .031
    n = 9 if b.lod else 15
    verts, faces = [], []
    for j in range(n+1):
        angle = (0.09 if rear else .39) + (2.19 if rear else 1.89) * j / n
        for k in (-1., -.67, 0., .67, 1.):
            d = r + .026 - .017*k*k
            verts.append((half*k,y+d*cos(angle),r+d*sin(angle)))
        if j:
            for a in range(j*5-5,j*5-1):
                faces.append((a,a+5,a+6,a+1))
    b.mesh(verts,faces,paint)


def _basket(b, y, z, h=.215):
    # The base rests on a cantilever from the steering column.
    b.rod((0,-.432,z-.012),(0,y-.056,z-.012),.015,'yb_cycle_trim')
    b.box((0,y,z),(.266,.187,.014),'yb_cycle_trim')
    for f in (.48,1.):
        a,d = .132+.037*f, .093+.032*f
        path = [(s*a,y+t*d,z+f*h) for s,t in ((-1,-1),(1,-1),(1,1),(-1,1),(-1,-1))]
        _rodline(b,path,.006,'yb_cycle_trim',5)
    steps = 4 if b.lod else 8
    for side in (-1,1):
        for i in range(steps+1):
            t = -1 + 2*i/steps
            b.rod((t*.132,y+side*.093,z),(t*.169,y+side*.125,z+h),.0035,'yb_cycle_trim',n=4)
            if abs(t)<1:
                b.rod((side*.132,y+t*.093,z),(side*.169,y+t*.125,z+h),.0035,'yb_cycle_trim',n=4)


def _steer(b, start, pivot, seed):
    # Incline only the fork, wheel and handlebar assembly in plan. Small lock
    # angles respect the rack pitch and the narrow clearances at the axle.
    angle = radians((-9, 4, 1, -4, 6, -2, 8, -7)[seed % 8])
    c, s = cos(angle), sin(angle)
    b.v[start:] = [(c*x-s*(y-pivot), pivot+s*x+c*(y-pivot), z)
                   for x,y,z in b.v[start:]]


def _bars(b, y, z, seed, electric):
    swept = .074 if seed % 4 in (0,3) else .027
    trim = 'yb_cycle_trim'
    metal = trim if seed % 3 else 'yb_cycle_alloy'
    for side in (-1,1):
        x = side*.168
        elbow, end = (x,y+.018,z+.027), (side*.267,y+swept,z+.033)
        b.rod((0,y,z), elbow,.015,metal)
        b.rod(elbow,end,.019,trim)
        b.rod(elbow,(side*.242,y+swept-.058,z+.012),.006,'yb_cycle_alloy',n=5)
        if electric and (seed % 4 != 3 or side == -1):
            top = (side*(.202+.012*(seed%3)),y-.058,z+.145+.013*(seed%4))
            _rodline(b, [elbow,(side*.164,y-.042,z+.095),top],.0065,metal)
            a,d,h = top
            b.sphere(top,(.051,.025,.035),trim,n=10,rings=5)
            b.sphere((a,d+.012,h),(.045,.017,.03),'yb_cycle_lens',n=8,rings=4)
        if not b.lod:
            _rodline(b,[elbow,(side*.131,y-.058,z-.073),
                        (side*.054,y-.087,z-.14),(0,-.441,.64)],.003,trim,4)


def _helmet(b, y, z, colour):
    """An open-face helmet resting on the pillion pad."""
    n = 12 if b.lod else 20
    b.cylinder((0,y,z+.012),.112,.035,'yb_cycle_trim',n=n)
    b.sphere((0,y,z+.096),(.127,.149,.128),colour,n=n,rings=10)
    # Dark curved polycarbonate follows the shell with a small air gap.
    panel, faces = [], []
    for i in range(n+1):
        a = radians(76)*(2*i/n-1)
        for f in (-.46,0,.39):
            panel.append((.134*cos(f)*sin(a),y-.163*cos(f)*cos(a),z+.113+.132*sin(f)))
        if i:
            for j in (3*i-3,3*i-2):
                faces.append((j,j+3,j+4,j+1))
    b.mesh(panel,faces,'yb_cycle_visor')
    b.rod((-.136,y-.036,z+.126),(.136,y-.036,z+.126),.012,'yb_cycle_trim')


def _topcase(b, paint):
    trim = 'yb_cycle_trim'
    for s in (-1,1):
        b.rod((s*.084,.462,.593),(s*.097,.701,.757),.019,trim)
    _shell(b,[(.463,.126,.141,.763,.904),(.529,.156,.184,.738,.91),
              (.74,.158,.177,.742,.904),(.799,.133,.146,.787,.902)], trim)
    _shell(b,[(.459,.143,.121,.892,.943),(.548,.186,.161,.892,.992),
              (.748,.178,.147,.889,.986),(.802,.144,.12,.888,.946)],paint)
    b.box((0,.8,.879),(.245,.017,.032),'yb_cycle_tail')
    b.box((0,.813,.846),(.053,.011,.029),trim)


def _scooter_front(b, seed, paint):
    """Vintage nacelle, integrated bar light, twin low beams or delivery basket."""
    style = seed % 4
    trim = 'yb_cycle_trim'
    lens = 'yb_cycle_lens'
    y, z = -.441, (.963,.925,.911,1.01)[style]
    b.rod((0,-.46,.514),(0,y,z),.033,trim)
    _bars(b, y, z, seed, True)
    if style == 0:
        b.sphere((0,y,z),(.129,.101,.09),paint,n=16,rings=8)
        b.rod((0,y-.067,z),(0,y-.105,z),.078,'yb_cycle_alloy',n=20)
        b.rod((0,y-.101,z),(0,y-.114,z),.064,lens,n=20,r2=.06)
        b.box((0,y-.116,z),(.114,.006,.008),trim)
        if seed in (0,8):
            _basket(b,-.664,.555)
    elif style == 1:
        _shell(b, [(-.55,.103,.119,z-.026,z+.055),(-.468,.155,.166,z-.068,z+.082),
                   (-.366,.102,.143,z-.041,z+.059)],paint)
        _shell(b, [(-.56,.088,.109,z-.019,z+.041),(-.514,.115,.137,z-.029,z+.052)],trim)
        b.box((0,-.563,z+.014),(.177,.012,.033),lens)
        b.box((0,-.366,z+.032),(.132,.018,.052),'yb_cycle_visor')
    elif style == 2:
        b.box((0,y,z+.027),(.151,.093,.064),trim)
        b.box((0,y,z+.062),(.123,.063,.013),'yb_cycle_visor')
        for side in (-1,1):
            b.box((side*.061,-.546,.671),(.116,.055,.077),trim,rot=side*.24)
            b.box((side*.061,-.567,.674),(.089,.026,.047),lens,rot=side*.24)
    else:
        _basket(b,-.642,.549,.221)
        b.rod((0,y,.85),(0,-.521,.84),.054,trim,n=12)
        b.rod((0,-.519,.84),(0,-.534,.839),.044,lens,n=12)
        if seed in (3,15):
            # A folded rain cape inside the wire basket.
            b.sphere((0,-.647,.616),(.132,.086,.072),'yb_cycle_visor')
            b.sphere((-.013,-.632,.681),(.129,.083,.056),'yb_cycle_visor')


def _scooter(b, seed, paint):
    style = seed % 4
    light = style == 3
    trim = 'yb_cycle_trim'
    vinyl = 'yb_cycle_saddle' if seed in (0,4,7,12,15) else 'yb_cycle_vinyl'
    r = (.226,.217,.236,.223)[style]
    front, rear = -.556, (.563,.525,.562,.511)[style]

    # Raised underside around the rear axle. Keep the step-through deck low.
    half = .142 if light else .178
    _shell(b,[(-.312,half*.76,half*.82,.16,.263),(-.224,half*.91,half,.121,.218),
              (.174,half*.92,half,.121,.22),(.269,half*.78,half*.84,.192,.281)],paint)
    b.box((0,-.068,.224),(half*1.63,.306,.022),trim)
    if not b.lod:
        for i in range(-3,4):
            b.box((i*.034,-.068,.236),(.014,.274,.004),'yb_cycle_tyre')
    if light:
        _rodline(b, [(0,-.222,.173),(0,-.416,.555),(0,-.439,.742)],.053,paint)
        _shell(b,[(.069,.081,.083,.22,.523),(.091,.118,.119,.185,.558),
                  (.293,.118,.119,.188,.557),(.321,.087,.083,.266,.524)],trim)
        _shell(b,[(.072,.103,.1,.518,.564),(.114,.126,.116,.534,.581),
                  (.282,.124,.115,.533,.582),(.318,.106,.096,.519,.557)],paint)
        b.cylinder((0,.224,.61),.03,.134,'yb_cycle_alloy')
        b.sphere((0,.196,.682),(.155,.191,.063),vinyl,n=16,rings=8)
        for s in (-1,1):
            _rodline(b,[(s*.107,.237,.496),(s*.118,.427,.569),(s*.123,.627,.566),
                        (s*.115,.726,.622)],.019,trim)
            b.rod((s*.106,.104,.197),(s*.116,-.212,.183),.012,'yb_cycle_alloy')
        b.rod((-.115,.726,.622),(.115,.726,.622),.019,trim)
        b.box((0,.554,.599),(.253,.342,.033),trim)
        _shell(b,[(.392,.096,.094,.607,.669),(.436,.123,.116,.605,.694),
                  (.661,.124,.116,.602,.699),(.708,.106,.098,.611,.681)],vinyl)
    else:
        # Distinct leg shields on the three enclosed frames.
        w = (.169,.139,.183)[style]
        h = (.801,.861,.769)[style]
        _shell(b,[(-.555,.105,.113,.537,h-.089),(-.478,w,w*.95,.481,h),
                  (-.383,w*.93,w,.414,h-.029),(-.303,w*.92,w*.91,.177,.469),
                  (-.226,.147,.142,.139,.24)], paint)
        _shell(b,[(-.427,w*.78,w*.82,.502,h-.089),(-.368,w*.86,w*.9,.457,h-.045),
                  (-.287,.138,.152,.222,.459),(-.234,.116,.12,.185,.26)],trim)
        if style != 2:
            b.box((0,-.558,.679),(.03,.01,.059),'yb_cycle_alloy')
            for s in (-1,1):
                b.box((s*.119,-.523,.612),(.031,.033,.072),'yb_cycle_amber',rot=s*.43)
        end = .574 if style == 1 else .718
        _shell(b,[(.028,.096,.096,.212,.473),(.124,.153,.167,.16,.622),
                  (.256,.169,.192,.218,.627),(.397,.166,.181,.448,.639),
                  (.562,.161,.171,.508,.654),(.741,.103,.124,.558,.65)],paint)
        _shell(b,[(.046,.089,.095,.531,.62),(.119,.148,.131,.584,.692),
                  (.301,.17,.158,.613,.702),(.456,.166,.158,.622,.732),
                  (end,.116,.115,.638,.719)],vinyl)
        for s in (-1,1):
            _rodline(b,[(s*.144,.479,.603),(s*.169,.631,.692),
                        (s*.107,.738,.692)], .014,trim)
            b.rod((s*.176,.323,.499),(s*.171,.531,.55),.01,
                  'yb_cycle_alloy' if style == 0 else trim,n=5)
        b.rod((-.107,.738,.692),(.107,.738,.692),.014,trim)
    b.box((0,.737,.601),(.19,.033,.051),'yb_cycle_tail')
    b.box((0,.744,.512),(.168,.015,.087),'yb_cycle_trim')
    b.box((0,.754,.512),(.15,.01,.072),'yb_cycle_lens')
    if seed in (1,5,7,14):
        _topcase(b,paint)
    elif seed in (2,4,9,11):
        _helmet(b,.494,.69 if light else .722,'yb_cycle_trim' if seed % 2 else 'white')

    for s in (-1,1):
        b.rod((s*.08,.179,.226),(s*.071,rear,r),.027,'yb_cycle_wheel')
        b.rod((s*.071,rear,r),(s*.125,.564,.56),.016,'yb_cycle_alloy')
        b.rod((s*.092,.552,.343),(s*.125,.564,.56),.025,trim)
        if not b.lod:
            for j in range(7):
                b.cylinder((s*(.092+j*.004),.557,.359+.021*j),.027,.009,'yb_cycle_wheel',n=8)
    _wheel(b,rear,r,True,True,seed)
    _mudguard(b,rear,r,True,True,trim)
    start = len(b.v)
    _wheel(b,front,r,True,False,seed)
    _mudguard(b,front,r,True,False,paint)
    for s in (-1,1):
        b.rod((s*.068,front,r),(s*.057,-.461,.553),.019,'yb_cycle_alloy')
        b.rod((s*.068,front,r),(s*.062,-.509,.399),.027,trim)
    b.rod((-.058,-.461,.553),(.058,-.461,.553),.029,trim)
    _scooter_front(b,seed,paint)
    _steer(b,start,front,seed)


def _transmission(b, rear, r, seed):
    metal = 'yb_cycle_alloy'
    trim = 'yb_cycle_trim'
    _ring(b,(-.066,.055,.305),.085,.009,'yb_cycle_wheel',18,4)
    b.rod((-.091,.055,.305),(.091,.055,.305),.023,metal)
    b.rod((-.068,rear,r),(-.044,rear,r),.042,'yb_cycle_wheel',n=14)
    for i in range(5):
        t = tau*i/5
        b.rod((-.066,.055,.305),(-.066,.055+.085*cos(t),.305+.085*sin(t)),.008,metal,n=4)
    theta = seed*1.71
    for s in (-1,1):
        b.rod((-.066,.055,.305+.086*s),(-.066,rear,r+.042*s),.006,trim,n=4)
        y, z = .055+.157*s*cos(theta), .305+.157*s*sin(theta)
        b.rod((s*.085,.055,.305),(s*.085,y,z),.013,metal,n=6)
        b.box((s*.129,y,z),(.098,.075,.021),trim)
        if not b.lod:
            b.box((s*.129,y-.038,z),(.06,.006,.011),'yb_cycle_amber')


def _bike(b, seed, paint):
    style = seed % 4
    city = style in (0,2)
    r = (.331,.353,.301,.345)[style]
    front, rear = -.525, (.532,.519,.497,.517)[style]
    z = (1.023,.937,.958,1.068)[style]
    trim = 'yb_cycle_trim'
    metal = 'yb_cycle_alloy'
    saddle = 'yb_cycle_saddle' if seed % 3 == 0 else 'yb_cycle_vinyl'
    crank = (0,.055,.305)
    seat = (0,.199,(.696,.727,.63,.775)[style])
    # Keep the crown above the tyre and mudguard even on a low flat-bar frame.
    head = (0,-.414,z-.119)
    fork = (0,-.457,2*r+.055)
    _wheel(b,rear,r,False,True,seed)
    for s in (-1,1):
        axle = (s*.055,rear,r)
        _rodline(b, [seat,axle,crank],.012,paint)
    if city:
        _rodline(b,[crank,(0,-.081,.318),(0,-.217,.381),fork],.025,paint)
        _rodline(b,[(0,.138,.511),(0,-.153,.468),(0,-.289,.503),head],.017,paint)
    else:
        b.rod(crank,fork,.029 if style == 1 else .019,paint)
        b.rod(seat,head,.022 if style == 1 else .016,paint)
        b.rod((0,-.392,head[2]-.012),(0,-.321,head[2]-.02),.023,trim)
    b.rod(fork,head,.028,paint)
    b.rod(crank,seat,.023,paint)
    top = seat[2]+.116+.026*(seed//4)
    b.rod(seat,(0,.239,top),.016,metal)
    b.rod((0,.148,top),(0,.312,top),.01,trim)
    _shell(b,[(.087,.023,.022,top,top+.025),(.196,.036,.035,top,top+.038),
              (.274,.086,.079,top-.012,top+.048),(.351,.063,.06,top,top+.045)],saddle)
    _transmission(b,rear,r,seed)
    if city or style == 3:
        _mudguard(b,rear,r,False,True,trim)
        h = 2*r+.067
        for s in (-1,1):
            _rodline(b,[(s*.061,.335,h),(s*.062,.703,h),(s*.057,rear,r),
                        (s*.061,.378,h),(0,.199,seat[2])], .007,trim,5)
            b.rod((s*.057,rear,r),(s*.026,rear+r-.012,r+.146),.004,metal,n=4)
        for y in (.383,.541,.692):
            b.rod((-.062,y,h),(.062,y,h),.008,trim,n=5)
        b.box((0,.701,h-.014),(.064,.019,.036),'yb_cycle_tail')
        if seed in (2,10):
            b.box((0,.538,h+.036),(.159,.325,.064),saddle)
    start = len(b.v)
    _wheel(b,front,r,False,False,seed)
    if city or style == 3:
        _mudguard(b,front,r,False,False,trim)
    for s in (-1,1):
        axle = (s*.056,front,r)
        b.rod(axle,(s*.047,fork[1],fork[2]),.016,metal if style == 1 else paint)
        if style == 1:
            b.rod(axle,(s*.051,-.488,.526),.024,trim)
        else:
            b.rod(axle,(s*.027,front+r-.012,r+.145),.004,metal,n=4)
    b.rod((-.051,fork[1],fork[2]),(.051,fork[1],fork[2]),.022,paint)
    stem = -.379 if city else -.458
    _rodline(b,[head,(0,-.38,z-.046),(0,stem,z)],.018,metal if city else trim)
    _bars(b,stem,z,seed,False)
    if city:
        _basket(b,-.656,2*r+.061,.202)
    elif seed in (3,5,13):
        b.rod((0,stem,z),(0,stem-.054,z-.022),.028,trim)
        b.rod((0,stem-.052,z-.022),(0,stem-.06,z-.022),.022,'yb_cycle_lens')
    _steer(b,start,front,seed)


def prototype(b, kind, seed):
    """Bake a parked pose into a single reusable mesh with smooth curved parts."""
    _palette(b)
    colour = PAINT[kind][seed]
    paint = _finish(b,colour,colour,.26+.031*(seed//4),.24,.46)
    if kind == 'scooter':
        _scooter(b,seed,paint)
        foot = (-.116,.17,.185)
    else:
        _bike(b,seed,paint)
        foot = (-.028,.246,.32)
    # A small left lean on the side stand. Rotate about the ground contact
    # line so tyre contact and the parent object's placement stay unchanged.
    lean = radians((1.73,.31,1.09,2.05,.62,1.26,1.87,.82)[seed%8])
    c, s = cos(lean), sin(lean)
    b.v[:] = [(x*c-z*s,y,x*s+z*c) for x,y,z in b.v]
    b.rod(foot,(-.195,.348,.009),.009,'yb_cycle_trim',n=6)
    b.box((-.195,.348,.006),(.04,.033,.012),'yb_cycle_trim')
    obj = b.flush()
    obj.data.shade_smooth()
    obj.data.set_sharp_from_angle(angle=radians(46))
    obj.data.update()
    return obj

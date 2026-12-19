"""Exterior wings for the Yibin campus. Metric local coordinates, entry on -Y.

No external geometry or camera dependency. The assembler supplies each wing's
reference envelope, estimated storey count, level of detail and placement.
See docs/yibin/facades.md for evidence and limitations.
"""
from math import pi, sin, cos
from random import Random

import yibin_rooms as rooms
import yibin_court
import yibin_hall_detail
import yibin_infills
import yibin_refectory
import yibin_buildings_detail as detail
import yibin_interiors_ext as interiors_ext

KINDS = ('tongbo','pengbo','teaching','waterside','lab','office','dorm',
         'apartment','canteen','gym','bridge','service','activity','rotunda')

# Material names are isolated from the project-wide palette. Exterior
# stone, plaster, glazing, metalwork and paving use the shared PBR set.
_COLOURS = {
    'bronze': '#82543d', 'copper': '#b97646', 'louver': '#b5654d',
    'sunshade': '#d2d2cc', 'panel': '#e3dfd6', 'shadow': '#333940',
    'ceiling': '#dedcd3', 'drain': '#c5c2b8', 'gasket': '#242f36',
    'curtain': '#82908e', 'pipe': '#bfbdb5', 'soffit': '#b6b5aa',
    'screen': '#9b563d', 'zinc': '#b1b5b5', 'roof': '#999895',
    'denim': '#4d596d', 'cloth': '#d0c1a8',
}


def _palette(b):
    rooms.palette(b)
    for name, colour in _COLOURS.items():
        metal = .48 if name in ('copper', 'screen', 'zinc', 'bronze') else 0.
        b.define('cdtuf_' + name, colour, .43 if metal else .76, metal)


def _centers(length, n):
    for i in range(n):
        yield length * ((i + .5) / n - .5)


class _Wall:
    """Right and out coordinates viewed from the street. Out=0 is the wall."""
    def __init__(self, b, length, half_depth, angle=0.):
        self.b, self.length, self.r, self.a = b, length, half_depth, angle
        self.lod = b.lod
        self.x, self.y = cos(angle), sin(angle)

    def pt(self, u, out, z):
        return (self.x*u + self.y*(out+self.r),
                self.y*u - self.x*(out+self.r), z)

    def box(self, u, out, z, w, d, h, m):
        if min(w, d, h) > .001:
            self.b.box(self.pt(u, out, z), (w, d, h), m, self.a)

    def sheet(self, u, out, z, w, h, m, lean=0.):
        # Positive lean pulls the bottom edge out. Single-sheet glazing.
        a, b, c, d = u-w/2, u+w/2, z-h/2, z+h/2
        self.b.face([self.pt(a, out+lean, c), self.pt(b, out+lean, c),
                     self.pt(b, out, d), self.pt(a, out, d)], m)

    def line(self, start, end, r=.025, m='steel', sides=6):
        self.b.rod(self.pt(*start), self.pt(*end), r, m, n=sides)

    def grid(self, u, out, z, w, h, cols, rows, m='silver', rim=.06):
        """Curtain-wall structure, reserved for entrances and stair towers."""
        for i in range(cols+1):
            self.box(u+w*(i/cols-.5), out, z, rim, .086, h+rim, m)
        for i in range(rows+1):
            self.box(u, out+.01, z+h*(i/rows-.5), w, .075, rim, m)


def _sides(b, w, d):
    return [_Wall(b, length, depth*.5, k*pi/2)
            for k, (length, depth) in enumerate(((w,d),(d,w),(w,d),(d,w)))]


def _frame(f, u, z, width, height, depth, glass, rng, dark=False):
    # Recessed light. The surrounding wall and sill close all four returns.
    # All LODs retain the same bay openings, sill heights and backing.
    f.sheet(u, depth, z, width, height, glass)
    if f.lod == 2:
        return
    m = 'frame' if dark else 'cdtuf_ceiling'
    n = max(2, round(width / (.91 if dark else .82)))
    transom = z + .23 * height
    if f.lod == 1:
        for i in range(1, n):
            f.sheet(u+width*(i/n-.5), depth+.022, z, .057, height, m)
        f.sheet(u, depth+.028, transom, width, .061, m)
        f.box(u, depth+.062, z-height/2, width+.055, .19, .055, m)
        return
    step = width/n
    for i in range(n+1):
        f.box(u+width*(i/n-.5), depth+.023, z, .058, .063, height, m)
    for zz in (z+height*.5, transom, z-height*.5):
        f.box(u, depth+.031, zz, width+.03, .057, .062, m)
    f.box(u, depth+.086, z-height*.5-.026, width+.094, .232, .06, 'stone')
    if width > 2.6 and not dark:
        f.box(u, depth+.031, z-height*.145, width, .061, .047, m)
    # A curtain partly drawn across one pane, or a top-hung light left ajar.
    chance = rng.random()
    ux = u + step*(rng.randrange(n)+.5-n/2)
    if chance < .16:
        low, high = transom+.03, z+height*.5-.03
        lean = min(.24, (high-low)*.46)
        f.sheet(ux, depth+.028, (low+high)/2, step-.055, high-low,
                'glass_dark', lean)
        for s in (-1, 1):
            x = ux+s*(step-.045)*.5
            f.line((x,depth+.03,high), (x,depth+.032+lean,low), .025, m)
        f.box(ux, depth+.031+lean, low, step, .049, .047, m)
    elif chance < .38:
        detail.dorm_drape(f, ux, depth + .018, z - .005, step - .04, height - .04, rng, allow_rack=False)


def _compressor(f, u, z, depth):
    """Air-conditioner, offset fan, support cradle and line to the facade."""
    f.box(u, depth, z, .83, .31, .55, 'cdtuf_ceiling')
    if f.lod == 0:
        f.line((u-.12,depth+.15,z), (u-.12,depth+.165,z), .226, 'frame', 16)
        f.line((u-.12,depth+.165,z), (u-.12,depth+.184,z), .055, 'silver', 10)
        for j in range(-4, 5):
            f.box(u-.12, depth+.178, z+.047*j, .48, .012, .012, 'cdtuf_drain')
        for s in (-1, 1):
            f.box(u+s*.30, depth-.025, z-.299, .044, .43, .04, 'steel')
        f.line((u+.39,depth,z-.12), (u+.53,depth-.21,z-.35), .035, 'cdtuf_pipe')
    else:
        f.sheet(u-.11, depth+.159, z, .44, .44, 'steel')
    f.box(u, depth-.025, z-.35, .99, .43, .077, 'concrete')


def _doors(f, u, out, floor, width, height, clear=False):
    if clear and f.lod<2:
        f.sheet(u,out,floor+height/2,width,height,'glass_room1')
    else:
        f.box(u, out-.01, floor+height/2, width, .06, height, 'glass_dark')
    n = max(2, round(width/2.2)*2)
    f.grid(u, out+.052, floor+height/2, width, height, n, 1, 'frame')
    f.box(u, out+.066, floor+min(height*.86,2.25), width, .065, .067, 'silver')
    if f.lod < 2:
        for i in range(1, n, 2):
            x = u + width*(i/n-.5)
            for s in (-1,1):
                f.box(x+s*.105, out+.124, floor+1.08, .028, .05, .48, 'silver')
        f.box(u, out+.099, floor+1.42, width, .019, .08, 'cdtuf_ceiling')


def _porch(f, u, span, height):
    canopy = min(3.25, height*.89)
    width = min(span+.91, f.length-.3)
    _doors(f, u, -.062, .21, span-.1, canopy-.2)
    f.box(u, .86, canopy, width, 2.09, .196, 'stone')
    f.box(u, .86, canopy+.102, width+.071, 2.16, .068, 'frame')
    f.box(u, .76, .103, width, 1.81, .206, 'stone')
    f.box(u, 1.83, .054, width, .34, .108, 'concrete')
    if f.lod < 2:
        for s in (-1,1):
            f.box(u+s*(width/2-.26), 1.41, canopy*.5, .15, .15, canopy, 'steel')
            f.box(u+s*(width/2-.27), .098, 1.66, .31, .055, .7, 'cdtuf_gasket')
            f.box(u+s*.27*span, .8, canopy-.112, .54, .12, .041, 'light')


def _span(passage):
    """A passage is a width centred on the -y wing, or (centre, width)."""
    if not passage:
        return None
    return tuple(passage) if isinstance(passage, tuple) else (0., passage)


def _ring(b, w, d, hole, bottom, top, material, passage=0.):
    """An open court has load-bearing perimeter wings on all four sides."""
    if not hole:
        cut = _span(passage)
        z, h = (bottom+top)*.5, top-bottom
        if not cut or cut[2:3]!=(True,):
            b.box((0,0,z),(w,d,h),material)
            return
        # A through-passage across a solid wing (Zhonghong lake wing).
        c, width = cut[:2]
        for lo, hi in ((-w/2, c-width/2), (c+width/2, w/2)):
            lo, hi = max(lo,-w/2), min(hi,w/2)
            if hi-lo > .001:
                b.box(((lo+hi)/2,0,z),(hi-lo,d,h),material)
        return
    ix, iy = hole
    z, h = (bottom+top)*.5, top-bottom
    cut = _span(passage)
    for sign in (-1,1):
        b.box((sign*(ix+w)/4,0,z),((w-ix)/2,d,h),material)
        y = sign*(iy+d)/4
        if cut and (sign<0 or cut[2:3]==(True,)):
            c, width = cut[:2]
            for lo, hi in ((-ix/2, c-width/2), (c+width/2, ix/2)):
                if hi-lo > .001:
                    b.box(((lo+hi)/2,y,z), (hi-lo,(d-iy)/2,h),material)
        else:
            b.box((0,y,z),(ix,(d-iy)/2,h),material)


def _zhonghong_lights(f, z, level):
    """Top gallery of the north wing, looking into the open light well.

    Y22 at 2.50–3.15 s shows eleven narrow dark lights and pale piers
    on the +X wall. The reverse shot at 1.95 s suggests a similar rhythm
    opposite. The sill, reveal and precise transom heights are estimates.
    """
    bays = 11
    pitch = f.length/bays
    width = pitch*.39
    sill, head = z+.94, z+level-.39
    mid, height = (sill+head)/2, head-sill
    # The perpendicular corner posts project .41/2 - .17 into the well.
    end = f.length/2-.035
    f.box(0,-.11,z+.47,2*end,.23,.94,'cdtuf_panel')
    f.box(0,-.11,head+.09,2*end,.23,.18,'cdtuf_panel')
    left = -end
    for u in _centers(f.length,bays):
        right = u-width/2
        f.box((left+right)/2,-.11,mid,right-left,.23,height,'cdtuf_panel')
        left = u+width/2
        f.sheet(u,-.103,mid,width,height,'glass_dark' if f.lod==2 else rooms.glass(4))
        clear = width-.084 if f.lod<2 else width
        f.box(u,-.073,head-.44,clear,.078,.054,'room_flash')
        if f.lod<2:
            for s in (-1,1):
                f.box(u+s*(width-.042)/2,-.073,mid,.042,.084,height,'room_gasket')
                f.box(u,-.073,mid+s*(height-.052)/2,clear,.084,.052,'room_gasket')
            f.box(u,-.059,sill,width+.038,.219,.034,'room_flash')
    f.box((left+end)/2,-.11,mid,end-left,.23,height,'cdtuf_panel')


def _gallery(b, hole, level, floors, gallery, gap, *, north_court=False, cut=None):
    """Inner walkways project from the backing. Their railings face inward."""
    ix, iy = hole
    b.box((0,0,.026),(ix+2*gallery,iy+2*gallery,.052),'paving')
    for i in range(1,floors+1):
        _ring(b, ix+2*gallery, iy+2*gallery, hole, i*level-.21, i*level,
              'cdtuf_ceiling')
    for k,f in enumerate(_sides(b,ix,iy)):
        # Turn each court face inward about the origin.
        f.r = -f.r
        span = f.length
        enclosed = north_court and k in (1,3)
        post_height = level*(floors-1 if enclosed else floors)
        segments = max(2, round(span/4.3))
        if gap and k==2 and not segments%2:
            segments += 1
        for j in range(segments+1):
            u = (j/segments-.5)*span
            if k%2 and j in (0,segments):
                continue
            f.box(u,-.17,post_height/2,.38,.41,post_height,'plaster')
        for i in range(floors):
            z = i*level
            if enclosed and i==floors-1:
                _zhonghong_lights(f,z,level)
            elif i:
                f.box(0,-.021,z+1.06,span,.076,.064,'frame')
                f.box(0,-.024,z+.16,span,.098,.16,'concrete')
                if f.lod<2:
                    for u in _centers(span,round(span/(.155 if f.lod==0 else .65))):
                        f.box(u,-.024,z+.64,.026,.029,.85,'silver')
            for j,u in enumerate(_centers(span,segments)):
                if gap and k==2 and not i and abs(u)<gap*.54:
                    continue
                # The -y court face runs right to left, so its u is -x.
                if cut and k==2 and not i and abs(u+cut[0])<cut[1]*.5:
                    continue
                if (cut and cut[2:3]==(True,) and k==0 and not i
                        and abs(u-cut[0])<cut[1]*.5):
                    continue
                width = span/segments-.47
                if j%3==0:
                    f.box(u,-gallery+.056,z+1.22,1.33,.122,2.42,'frame')
                    f.sheet(u,-gallery+.122,z+1.68,.85,.90,'glass_dark')
                else:
                    f.sheet(u,-gallery+.019,z+level*.52,width*.8,level*.45,'glass')
                    if f.lod<2:
                        f.box(u,-gallery+.06,z+level*.52,.06,.08,level*.46,'frame')
                if f.lod==0:
                    f.box(u,-gallery*.5,z+level-.226,.54,.18,.048,'light')
        f.box(0,-.101,level*floors+.38,span,.205,.76,'white')
        f.box(0,-.101,level*floors+.77,span+.05,.263,.044,'frame')


# Exposed spans along joined wings, in metres along each outside wall.
# Computed from data/yibin/site.json by cutting each parapet centreline
# against the adjoining oriented envelope inset 105 mm. Keys are the
# two matched Zhixing dorm pairs and the three waterside wings only.
# Empty spans suppress the short end walls buried inside another wing.
_SHARED_ROOF = {
    ('dorm',77.,26.5): {0: ((-38.5,12.924),(37.714,38.5))},
    ('dorm',22.,25.): {0: ((-11.,10.2),), 1: (), 2: ((-10.2,11.),)},
    ('dorm',76.,25.8): {0: ((-38.,17.671),(37.461,38.))},
    ('dorm',15.5,20.): {0: ((-4.76,7.75),), 2: ((-7.75,4.76),), 3: ()},
    # New wing poses from 1280204331. Intersect wall centre lines 104 mm
    # behind the face with adjacent wings inflated by half a coping width.
    ('waterside',44.8,14.5): {
        0: ((-19.496,21.815),), 1: (), 2: ((-21.847,22.4),), 3: ((-7.055,4.13),)},
    ('waterside',36.,15.4): {2: ((-18.,9.894),(14.195,18.))},
    ('waterside',42.4,36.5): {0: ((-21.2,6.746),), 1: ((-17.647,18.055),)},
}


# One-storey through-passages at ground level, as (centre, width) along
# the -y face, then True where the passage runs right through the wing.
# Zhonghong lake wing: the issue #4 photos (December 2026) show it on the
# plaza face between the corner with the north wing and the name wall, a
# little over half the wall's width, with a view out the far side. The
# centre and width are estimates scaled from the name wall.
_PASSAGES = {
    ('waterside',44.8,14.5,None): (19.25,5.5,True),
}

# The white two-storey wall and the glazing beside it on the plaza face
# of the Zhonghong lake wing, in that face's u (= -x). The issue #4 photos
# put them straight after the through-passage at the corner with the north
# wing: the passage, then the name wall (yibin_zhonghong builds its face and
# letters at x 5.3-16.5), then the A glazing. Estimated from the photos.
_LAKE_STREET = {(44.8,14.5,2): (-16.5,-5.3,8.77)}


def _room_gap(cut, side, w):
    """The ground-floor rooms leave the passage open."""
    fc = _face_cut(cut, side, w)
    return tuple(fc[:2]) if fc else 0.


def _face_cut(cut, side, w=None):
    """The passage in a face's own u, for the -y face and a through +y face.

    A through-passage that reaches the +x end of a wing also opens that
    end's ground floor; there only the glazing goes, the columns stay.
    """
    if not cut:
        return None
    if side==0:
        return cut[:2]
    if side==2 and cut[2:3]==(True,):
        return (-cut[0],cut[1])
    if side==1 and w and cut[2:3]==(True,) and cut[0]+cut[1]/2>w/2-7.:
        return (0.,999.,'glass')
    return None


def _roof(b,w,d,h,hole,seed,kind):
    """Parapets with a drip cap, access hatch, roof plant and pipe supports."""
    gym = kind=='gym'
    parapet = 1.24 if kind=='dorm' else .78
    _ring(b,w,d,hole,h-.04,h+.04,'cdtuf_roof' if not gym else 'cdtuf_ceiling')
    for i,f in enumerate(_sides(b,w,d)):
        length = f.length-(.39 if i%2 else 0)
        spans = _SHARED_ROOF.get((kind,w,d),{}).get(i,((-length/2,length/2),))
        for lo,hi in spans:
            center, width = (lo+hi)*.5, hi-lo
            f.box(center,-.104,h+parapet*.5,width,.218,parapet,'cdtuf_panel')
            f.box(center,-.104,h+parapet,width+.037,.285,.063,'frame')
            if not b.lod:
                for x in _centers(width, max(1,round(width/4.2))):
                    f.sheet(center+x,.009,h+parapet*.5,.014,parapet,'stone')
    if gym:
        divisions = max(2, round(w/(1.55 if not b.lod else 3.5)))
        for x in _centers(w, divisions):
            b.box((x,0,h+.088),(.055,d-.53,.1),'silver')
        return
    margin = min((w-hole[0])/2,(d-hole[1])/2) if hole else min(w,d)*.47
    if margin<3.25 or min(w,d)<10:
        return
    rng = Random(seed)
    width, depth = min(6.3,w*.3), min(4.2,margin-.84)
    x,y = -.25*w,d*.5-(margin*.49 if hole else d*.26)
    hh = 1.86
    b.box((x,y,h+hh*.5),(width,depth,hh),'plaster')
    b.box((x,y,h+hh),(width+.22,depth+.22,.15),'stone')
    b.box((x,y-depth*.5-.029,h+hh*.46),(1.3,.08,min(2.26,hh*.88)),'frame')
    facade = _Wall(b,w,d*.5,pi)
    n = min(9 if kind=='canteen' else 6,max(1,int(.14*w)))
    if b.lod==2:
        n = min(3,n)
    x0 = -.20*w
    for i,t in enumerate(_centers(n*1.33,n)):
        u, out = x0+t, -margin*.53
        if abs(u) > w*.5-1:
            continue
        dh = rng.uniform(.77,1.25)
        facade.box(u,out,h+.19,1.08,1.22,.32,'concrete')
        facade.box(u,out,h+.33+dh*.5,.99,1.08,dh,'cdtuf_ceiling')
        facade.sheet(u,out+.55,h+.29+dh*.5,.76,dh*.82,'silver')
        if b.lod<2:
            b.cylinder(facade.pt(u,out,h+.34+dh),.392,.039,'frame',n=10)
            if not b.lod:
                for s in range(5):
                    facade.box(u,out+.56,h+.35+dh*(.15+s*.15),.78,.036,.033,'frame')
    if b.lod<2:
        facade.box(x0,-margin*.5-1,h+.279,n*1.34,.41,.285,'cdtuf_zinc')
        for t in _centers(n*1.33,n):
            facade.box(x0+t,-margin*.5-.61,h+.279,.25,1.05,.21,'silver')
        facade.line((.31*w,-.45,h),(.31*w,-.45,h+2.68),.032,'silver')


def _portal(f, u, w, h, recess):
    """Glazed lobby between free-standing cylindrical or square columns."""
    f.box(u,-recess-.006,h*.5,w,.108,h,'glass_dark')
    f.grid(u,-recess+.072,h*.5,w,h,max(2,round(w/1.52)),2,'frame')
    _doors(f,u,-recess+.124,.12,min(6.4,w*.7),min(3.25,h-.22))
    f.box(u,-recess*.5,.077,w,recess+.28,.154,'stone')
    if f.lod<2:
        for s in (-1,1):
            f.box(u+s*.46*w,-recess+.116,1.57,.58,.15,1.02,'cdtuf_gasket')
            for a in range(4):
                f.box(u+s*.46*w,-recess+.202,1.85-.138*a,.44,.033,.023,'silver')


def _walk_portal(f, u, span, level, recess, *, vestibule=False):
    """Leave a real 2.3 m passage between the retracted glazed doors."""
    opening = 2.30
    top = 2.82
    sill = .12 if vestibule else 0.
    for sign in (-1, 1):
        x = u+sign*(span+opening)/4
        w = (span-opening)/2
        z = (top+sill)/2
        f.sheet(x, -recess, z, w, top-sill, 'ybi_vitrine_glass')
        f.grid(x, -recess+.04, z, w, top-sill, max(1, round(w/1.3)) if vestibule else 1, 1, 'frame')
        if vestibule:
            # Park the two moving leaves over their respective fixed panels.
            leaf = u + sign*opening*.75
            f.sheet(leaf, -recess+.115, z, opening/2, top-sill-.07, 'ybi_vitrine_glass')
            f.grid(leaf, -recess+.135, z, opening/2, top-sill-.09, 1, 1, 'frame', .048)
            f.box(leaf, -recess+.133, 1.39, opening/2, .018, .06, 'silver')
        else:
            f.box(u+sign*(opening/2+.14), -recess+.115, 1.24, .034, .046, .61, 'silver')
    f.sheet(u, -recess, (top+level)/2, span, level-top, 'ybi_vitrine_glass')
    f.grid(u, -recess+.04, (top+level)/2, span, level-top, 4, 1, 'frame')
    if vestibule:
        f.box(u, -recess+.06, top, span, .25, .14, 'frame')
    else:
        f.box(u, -recess/2, .05, span, recess, .10, 'stone')


def _arcade(f, side, level, depth, axis, gap, entrance, rng, glazed=False, dining=0.,
            *, occupied=False, west=False, lobby=0., cut=None, soffit='cdtuf_ceiling'):
    """Set-back glazing and colonnade. Keep a passage to the internal court."""
    length = f.length-depth*2
    if length < 1:
        return
    count = max(2, round(length/5.8))
    if not side and gap and count%2==0:
        count += 1
    if not side and axis:
        count = max(5,count)
    span = length/count
    for i in range(count+1):
        u = (i/count-.5)*length
        if not side and gap and abs(u)<gap/2+.18:
            continue
        if cut and cut[2:3]!=('glass',) and abs(u-cut[0])<cut[1]/2-.1:
            continue
        if side%2 and i in (0,count):
            continue
        if axis:
            f.b.cylinder(f.pt(u,-.92,level*.5),.43,level,'plaster',n=12)
            if f.lod<2:
                f.b.cylinder(f.pt(u,-.92,.29),.46,.58,'stone',n=12)
        else:
            f.box(u,-.6,level*.5,.56,.72,level,'plaster')
    for i,u in enumerate(_centers(length,count)):
        if not side and abs(u)<dining*.5:
            # The refectory supplies both the recessed windows and door leaves.
            if i != count//2:
                rng.random()  # preserve the original glazing sequence elsewhere
            continue
        if side==0 and gap and abs(u)<gap*.52:
            continue
        if cut and abs(u-cut[0])<cut[1]*.5:
            continue
        if not side and lobby and abs(u) < lobby/2:
            if i == count//2:
                _walk_portal(f, u, span, level, depth, vestibule=True)
            else:
                rng.random()  # retain the same glazing sequence beyond this lobby
                f.sheet(u, -depth, level/2, span, level, 'ybi_vitrine_glass')
                f.grid(u, -depth+.046, level/2, span, level, 4, 2, 'frame')
            continue
        if occupied and side != 2:
            if side == 0 and entrance and i == count//2 + int(west):
                _walk_portal(f, u, span, level, depth)
            else:
                f.sheet(u, -depth, level/2, span, level, 'ybi_vitrine_glass')
                f.grid(u, -depth+.046, level/2, span, level, 4, 2, 'frame')
            continue
        if side==0 and entrance and i==(count//2 + (1 if gap else 0)):
            _portal(f,u,span-.05,level-.04,depth-.075)
            continue
        if glazed and f.lod<2:
            for j in range(4):
                x = u+span*((j+.5)/4-.5)
                f.sheet(x,-depth+.016,level*.5,span/4-.008,level-.117,
                        rooms.glass(rng.choice((0,1,2,2,3))))
            f.box(u,-depth+.073,.172,span,.14,.344,'room_base')
            f.box(u,-depth+.081,1.422,span,.038,.041,'room_shade0')
        else:
            m = 'glass_dark' if rng.random()<.6 else 'glass'
            f.sheet(u,-depth+.016,level*.5,span-.045,level-.19,m)
        if f.lod<2:
            f.grid(u,-depth+.041,level*.5,span-.045,level-.19,4,2,'frame',.052)
            f.box(u,-depth*.62,level-.04,.55,.17,.055,'light')
    f.box(0,-depth*.5,level+.032,f.length,depth,.10,soffit)


def _glazed_front(f, kind, h, pitch, count):
    """Two different street elevations framing the entrance axis."""
    left = kind=='tongbo'
    # Relative extremes and bay count taken from the frontal oblique.
    length = f.length
    margin = length*(.17 if left else .216)
    jamb = length*(.011 if left else .079)
    side = 1 if left else -1
    span = length-margin-jamb
    u = -side*(margin-jamb)*.5
    z = pitch
    f.box(side*(length-margin)*.5,-.167,(h+z)*.5,margin,.42,h-z,'cdtuf_panel')
    f.box(-side*(length-jamb)*.5,-.17,(h+z)*.5,jamb,.425,h-z,'cdtuf_panel')
    header = .16 if left else pitch*.193
    top = h-header
    f.box(u,-.163,top+header*.5,span,.44,header,'cdtuf_panel')
    if f.lod==2:
        f.sheet(u,-.30,(z+top)*.5,span,top-z,'glass_dark')
    else:
        # Full-height rooms are behind the curtain wall. Opaque headers
        # conceal the actual slab edges rather than floating in the glass.
        rng = Random(kind+'/front')
    panels = 9 if left else 14
    bay = span/panels
    for i in range(1,count):
        base = z+(i-1)*pitch
        stride = min(pitch,top-base)
        # Zaoqing's lower gallery and the floor with the fitted classroom
        # already have their own rollers and window fittings.
        grouped = not (left and i in (1,3))
        if grouped and f.lod<2:
            rooms.front_blinds(f,u,span,2*panels,base,stride)
        f.box(u,-.202,base+.22,span,.265,.44,'cdtuf_gasket')
        if left:
            f.box(u,.089,base+.032,span,.57,.15,'cdtuf_sunshade')
        for j,x in enumerate(_centers(span,panels)):
            pos = u+x
            if f.lod<2:
                f.box(pos-bay*.5,-.225,base+stride*.5,.061,.155,stride,'frame')
                if left:
                    f.box(pos,-.236,base+stride*.5,.055,.14,stride,'frame')
                half_width = bay*.5
                for s in (-1,1):
                    x = pos+s*bay*.25
                    rooms.light(f,x,base+stride*.5,half_width,stride,-.30,rng,
                                clerestory=True,curtain=left and i==3)
                    if left and i==1:
                        # Independent use of blinds behind the recessed office
                        # gallery, including two groups on the same tube.
                        local=Random(173+j*33+(1 if s>0 else 0))
                        drop=(.79,.81,.12,0.,.047,.46,.34,0.,.59)[j]+local.uniform(-.07,.05)
                        if drop>.06:
                            top_y=base+stride-.243
                            width=half_width-.057
                            blind=drop*(stride-.265)
                            f.sheet(x,-.661,top_y-.5*blind,width,blind,
                                    ('room_shade0','room_shade1','room_shade2')[(j//2)%3])
                            f.box(x,-.667,top_y-blind,width,.037,.042,'room_gasket')
                        if (j in (1,4,7,8) and s<0):
                            f.sheet(x-.281,-.313,base+1.326,.31,.226,'room_paint')
                if not left:
                    f.box(pos,-.205,base+stride*.5,.048,.145,stride,'frame')
            # Zaoqing has a high-contrast alternating stack of short piers.
            # The opposite elevation has more, narrower, aligned blades.
            if left and i==1:
                continue
            delta = (.43 if i%2 else 0.) * bay if left else (.28 if i==3 else 0.)*bay
            xfin = pos+delta
            width = min(.71,.21*bay) if left else min(.47,.23*bay)
            xfin = min(xfin,u+span/2-width*.52)
            endfin = .561 if not left and i==count-1 else .978
            low = .026 if left else .016
            f.box(xfin,.048,base+stride*(endfin+low)*.5,width,.72,
                  stride*(endfin-low),'cdtuf_sunshade')
            if f.lod<2:
                # Individual sheet-metal returns and angle brackets.
                f.box(xfin,.044,base+stride*endfin,width+.041,.761,.051,'room_flash')
                f.box(xfin,-.237,base+stride*(low+.059),width*.69,.483,.131,'frame')
        if f.lod<2:
            f.box(u,-.213,base+stride*.732,span,.127,.061,'frame')
            f.box(u,-.208,base+stride*.154,span,.131,.073,'frame')
            f.box(u,-.19,base+stride*.039,span,.166,.215,'room_guide')
    for xmid,block in ((side*(length-margin)/2,margin),(-side*(length-jamb)/2,jamb)):
        rooms.cladding(f,xmid,.046,(z+h)*.5,block,h-z,(kind,xmid))
    if header>.6:
        rooms.cladding(f,u,.063,top+header*.5,span,header,kind)
    if not left:
        f.box(u,-.05,z+.04,span,.66,.38,'white')
        for x in _centers(span,7):
            f.box(u+x,-.27,z*.5,.62,.88,z,'cdtuf_panel')
    else:
        # Low entrance frame in front of the staggered glazed curtain wall.
        soffit = pitch*.82
        f.box(u,.12,soffit,span*.96,1.63,.62,'cdtuf_panel')
        for s in (-1,1):
            f.box(u+s*span*.47,.12,soffit/2,.81,1.63,soffit,'plaster')
        # Avoid closing the open centre passage.
        for x in _centers(span*.22,9):
            f.box(u-.364*span+x,.89,soffit*.5,.237,.49,soffit,'white')


def _academic(f, side, kind, z0, step, n, rng, roomed=False):
    """Tall punctured elevations on the central lawn with a deep white reveal."""
    length, h = f.length, step*n
    central = (kind,side) in (('tongbo',1),('pengbo',3))
    copper = kind=='pengbo' and side==3
    glass_end = min(length*.16,8.4) if central and not copper else 0
    if glass_end:
        x = -(length-glass_end)*.5
        if roomed:
            for j in range(n):
                for i in range(7):
                    rooms.light(f,x+glass_end*(i-3)/7,z0+step*(j+.5),
                                glass_end/7,step,-.289,rng,curtain=False)
        else:
            f.sheet(x,-.289,z0+h*.5,glass_end,h,'glass')
        f.grid(x,-.272,z0+h*.5,glass_end,h,7,n*3,'frame',.071)
        if not f.lod and not roomed:
            for j in range(n):
                for i in (1,3,5):
                    f.sheet(x+glass_end*(i-3)/7,-.248,z0+step*(j+.47),
                            glass_end/7-.08,step*.31,'glass_dark',.244)
    avail = length-glass_end
    center = glass_end*.5
    # A run of narrow punched openings, offset copper screen at Pengbing.
    bays = max(2,round((avail-1.8)/(1.72 if central else 2.03)))
    strip = min(.86,avail*.12)
    span = (avail-2*strip)/bays
    for s in (-1,1):
        f.box(center+s*(avail-strip)/2,-.167,z0+h*.5,strip,.348,h,'cdtuf_panel')
    for i in range(n):
        base = z0+i*step
        height = step*.728
        z = base+step*.485
        f.box(center,-.171,base+step*.061,avail,.366,step*.122,'cdtuf_panel')
        f.box(center,-.174,base+step*.924,avail,.369,step*.152,'cdtuf_panel')
        if roomed:
            f.sheet(center,.015,base+step*.93,avail,.022,'room_grout')
            f.box(center,.028,base+step*.043,avail,.096,.052,'room_flash')
            if not i:
                f.box(center,.047,base+.121,avail,.119,.202,'room_course')
        elif not f.lod:
            f.sheet(center,.016,base+step*.93,avail,.013,'stone')
        for j,p in enumerate(_centers(avail-2*strip,bays)):
            x = p+center
            opening = span*(.48 if j%3==0 else .59)
            if kind=='office':
                opening = span*(.799,.664,.831,.473,.838)[(j+i//2)%5]
            elif not central:
                opening = span*(.45,.66,.73,.49,.61,.72)[j%6]
            stone = 'cdtuf_panel'
            if copper and round(bays*.68)<=j<round(bays*.91):
                stone = 'cdtuf_louver'
                opening = span*.64
                if i==0:
                    f.box(x,.038,z0+h*.5,span,.244,h,'cdtuf_screen' if j%2 else 'cdtuf_louver')
                for s in (-1,1):
                    f.box(x+s*span*.46,.19,z,.13,.16,height,'cdtuf_copper')
                if f.lod<2:
                    for t in _centers(height,6):
                        f.box(x,.153,z+t,span*.82,.046,.053,'cdtuf_bronze')
                continue
            for sign in (-1,1):
                f.box(x+sign*(opening+span)*.25,-.17,z,(span-opening)*.5,.351,height,stone)
            if roomed:
                rooms.light(f,x,z,opening,height,-.294,rng)
                rooms.frame_trim(f,x,-.294,z,opening,height)
                if j%3==0:
                    f.sheet(x-span*.5,.018,base+step*.5,.018,step,'room_grout')
                if (j+3*i)%13==1:
                    f.box(x,.01,base+step*.062,opening*.76,.125,step*.074,'room_filter')
                    for t in range(4):
                        f.box(x,.085,base+step*(.034+t*.018),opening*.771,.076,.027,'room_flash')
            else:
                glass = rng.choices(['glass','glass_dark','glass_light'],[5,4,1])[0]
                f.sheet(x,-.294,z,opening,height,glass)
            if f.lod<2:
                f.box(x,-.247,z+height*.232,opening,.114,.071,'frame')
                f.box(x,-.211,z-height*.27,opening,.21,height*.08,'frame')
                f.box(x,-.114,z-height*.5,opening+.047,.327,.068,'silver')
                if not central and (j+1)%6==0:
                    f.box(x-span*.5,.104,z,.179,.298,height,'cdtuf_sunshade')
                if kind=='office':
                    f.box(x,-.195,z-height*.351,opening,.177,height*.262,'frame')
                    if f.lod==0:
                        for g in _centers(height*.22,5):
                            f.box(x,-.084,z-height*.351+g,opening,.081,.021,'steel')
                if j%4==1 and i%3:
                    f.box(x,-.223,z,.053,.084,height,'frame')
                if f.lod==0 and not roomed:
                    for s in (-1,1):
                        f.box(x+s*opening*.475,-.254,z,.055,.116,height,'frame')
                    chance = rng.random()
                    if chance<.144:
                        f.sheet(x,-.222,z+height*.365,opening-.049,height*.239,'glass_dark',.227)
                        f.box(x,.009,z+height*.245,opening,.047,.047,'frame')
                        for sign in (-1,1):
                            edge = x+sign*opening*.474
                            f.line((edge,.007,z+height*.245),
                                   (edge,-.225,z+height*.485),.024,'frame')
                    elif chance<.312:
                        f.sheet(x,-.277,z+.138*height,opening-.039,.68*height,'cdtuf_curtain')
                        for t in _centers(opening*.88,6):
                            f.sheet(x+t,-.269,z+.139*height,.018,.661*height,'steel')
                    if j%4==0:
                        f.sheet(x-span*.5,.028,z,.017,step,'stone')


def _ribbon(f, side, kind, z0, pitch, n, rng):
    """Strip windows with stepped metal soffits or red-trimmed ribbon frames."""
    length = f.length
    lab = kind=='lab'
    for i in range(n):
        base = z0+i*pitch
        edge = min(length*.16,1.18)
        avail = length-2*edge
        height = pitch*.742
        z = base+pitch*.53
        for s in (-1,1):
            f.box(s*(length-edge)*.5,-.17,base+pitch*.5,edge,.36,pitch,'cdtuf_panel')
        f.box(0,-.173,base+(pitch*.53-height*.5)/2,avail,.376,
              pitch*.53-height*.5,'cdtuf_panel')
        f.box(0,-.17,(z+height*.5+base+pitch)/2,avail,.36,
              pitch*.47-height*.5,'cdtuf_panel')
        f.box(0,-.121,base+pitch*.116,avail,.53,.103,'frame')
        count = max(2,round(avail/1.79))
        span = avail/count
        for j,u in enumerate(_centers(avail,count)):
            heavy = j%5==2 and lab
            width = span*(.57 if heavy else .886)
            f.box(u+.5*(width-span),-.143,z,span-width,.392,height,'cdtuf_panel')
            x = u+(span-width)*.5
            glass = rng.choices(['glass','glass_dark','glass_light'],[6,4,1])[0]
            f.sheet(x,-.285,z,width,height,glass)
            if f.lod < 2:
                f.box(x,-.239,z+height*.256,width,.115,.069,'frame')
                if width>1.31:
                    f.box(x,-.225,z,.053,.11,height,'frame')
                if lab and i<n-1:
                    f.box(x,-.173,z-height*.382,width,.132,height*.236,'steel')
                    if not f.lod:
                        for t in range(4):
                            f.box(x,-.088,z-height*(.308+t*.05),width,.064,.029,'frame')
                if not lab and not i%2 and j%7==4 and not f.lod:
                    _compressor(f,x,base+.39,.185)

def _residence(f, side, pitch, n, seed, entrance, levels=None):
    """Inset reddish ventilation screens and casements within a white grid."""
    length = f.length
    end = side%2 and length<27
    count = max(1,round(length/(5.21 if end else 3.7)))
    span = length/count
    roof = n*pitch
    if levels is None:
        levels = [(i*pitch,pitch) for i in range(n)]
    else:
        top = sum(levels[-1])
        f.box(0,-.196,(top+roof)*.5,length,.441,roof-top,'cdtuf_panel')
    for i,(z,pitch) in enumerate(levels):
        f.box(0,-.196,z+.083*pitch,length,.441,.166*pitch,'cdtuf_panel')
        f.box(0,-.194,z+.95*pitch,length,.435,.101*pitch,'cdtuf_panel')
        if not f.lod:
            f.sheet(0,.029,z+.148*pitch,length,.012,'stone')
        for j,u in enumerate(_centers(length,count)):
            # White frame, fairly deep reveals around a two-light bedroom bay.
            rng = Random(f'{seed}-{side}-{i}-{j}')
            if i==0 and entrance and side==0 and j==count//2:
                _porch(f,u,span-.29,pitch)
                continue
            if end and j in (0,count-1):
                f.box(u,-.17,z+pitch*.535,span,.354,pitch*.75,'cdtuf_panel')
                continue
            width = span*(.61 if end else .875)
            if not end and j in (count//3,2*count//3):
                width *= .915
            x = u
            h = .737*pitch
            mid = z+.533*pitch
            for s in (-1,1):
                f.box(u+s*(span+width)/4,-.188,mid,(span-width)*.5,.413,h,'cdtuf_panel')
            if end:
                _frame(f,x,mid,width,h,-.341,'glass_dark',rng,True)
                continue
            trim = ('cdtuf_louver','cdtuf_louver','cdtuf_screen')[(j//3+side)%3]
            f.box(x,-.36,mid,width,.119,h,trim)
            large = width*(.608 if j%6==2 else .635)
            x1 = x+.156*width
            x2 = x-.327*width
            glass = rng.choices(['glass','glass_dark','glass_light'],[5,6,1])[0]
            # Y38 shows drying racks indoors. Keep the single-pane drapes
            # in _frame at close range, with no laundry across the mullion.
            _frame(f,x1,mid+.145*h,large,.681*h,-.276,glass,rng,True)
            small_h, small_w = min(.907,h*.41),min(.718,.193*width)
            f.box(x2,-.285,mid+.199*h,small_w+.071,.087,small_h+.06,'frame')
            lean = rng.choice((.225,.19,0,0))
            f.sheet(x2,-.232,mid+.199*h,small_w,small_h,'glass',lean)
            if lean and not f.lod:
                f.box(x2,-.232+lean,mid+.199*h-small_h*.5,small_w,.038,.042,'frame')
                for s in (-1,1):
                    p = x2+s*small_w*.5
                    f.line((p,-.226,mid+.199*h+small_h*.5),
                           (p,-.226+lean,mid+.199*h-small_h*.5),.022,'frame')
            f.box(x,-.11,mid-.355*h,width,.141,.279*h,'cdtuf_bronze')
            if f.lod<2:
                for zz in _centers(h*.263, 7 if not f.lod else 3):
                    f.box(x,-.031,mid-.351*h+zz,width,.122,.055,'cdtuf_louver')
                for s in (-1,1):
                    f.box(x+s*width*.166,-.024,mid-.355*h,.069,.141,.275*h,trim)
            if j%7==2 and i in (2,3):
                # Double-storey vertical screens at selected stacked bays.
                f.box(x2,.073,mid,width*.28,.161,pitch,'cdtuf_bronze')
                if f.lod<2:
                    for dx in _centers(width*.28,7):
                        f.box(x2+dx,.191,mid,.052,.154,pitch,'cdtuf_copper')
            if f.lod<2 and i and j%6==3:
                _compressor(f,x2,z+.708,.153)
            if f.lod<2 and i and j%6==1:
                f.box(x1-.21*large,-.211,mid+h*.148,.049,.151,h*.68,'frame')
    if f.lod<2 and count>5:
        for j in range(2,count,6):
            f.line(((j-count*.5)*span,.096,.17), ((j-count*.5)*span,.096,roof+.42),
                   .054,'cdtuf_drain',8)


def _sports(f, side, h):
    length = f.length
    f.box(0,-.13,h*.5,length,.51,h,'cdtuf_panel')
    opening = length*(.71 if side%2 else .82)
    f.box(0,.128,h*.474,opening,.129,h*.836,'glass_dark')
    f.grid(0,.238,h*.474,opening,h*.836,max(4,round(opening/1.89)),
           max(2,round(h/2.6)),'frame')
    if not side:
        _doors(f,0,.281,0,min(opening*.64,14),min(3.45,h*.55))
        f.box(0,.841,h*.249,opening*.48,2.18,.21,'cdtuf_panel')
    for i,x in enumerate(_centers(opening,max(3,round(opening/1.52)))):
        if not side and abs(x)<opening*.293:
            continue
        f.b.box(f.pt(x,.447,h*.51),(.21,.89,h*.893),'cdtuf_sunshade',
                f.a-.46 if side!=2 else f.a+.46)


def _bridge(b,w,d,h,n):
    """Recessed ground floor, glass sides and a supported overhead link."""
    start = h/max(2,n) if n>1 else h*.55
    # The wider teaching links have room to open doors inwards while
    # keeping an aisle behind the tables. Retain the narrow dorm link core.
    study = d>=12 and w>=7
    for x in _centers(w,max(1,round(w/8))):
        for s in (-1,1):
            b.box((x,d*s*.35,h*.493),(.65,.6,h*.986),'plaster')
    if b.lod==2:
        b.box((0,0,(h+start)*.5),(w,d-.16,h-start),'glass_dark')
    else:
        if not study:
            b.box((0,0,(h+start)*.5),(w,1.23,h-start),'room_paint')
        for s in (-1,1):
            b.box((s*(w-.2)*.5,0,(h+start)*.5),(.208,d-.222,h-start),'room_paint')
            if study:
                # Join the corridor linings to the original closed ends.
                b.box((s*(w/2-.2645),0,(h+start)*.5),(.121,1.236,h-start),'room_paint')
    for i in range(max(1,n-1)):
        step = (h-start)/max(1,n-1)
        z = start+i*step
        b.box((0,0,z),(w,d,.33),'cdtuf_panel')
        if b.lod<2:
            for side,f in enumerate(_sides(b,w,d)[::2]):
                count = max(2,round(w/1.52))
                for j,x in enumerate(_centers(w,count)):
                    f.sheet(x,-.101,z+step*.5,w/count,step,rooms.glass((j//3+2*i+side)%3+1))
                rooms.floor_zone(f,0,z,step,d*.5-.799,i+side,start=-.181,office=True,study=study)
                if study:
                    rooms.front_blinds(f,0,w,count,z,step,link=True)
                f.box(0,-.092,z+step*.728,w,.105,.083,'frame')
                f.box(0,-.091,z+.422,w,.114,.289,'room_guide')
    for f in _sides(b,w,d)[::2]:
        f.grid(0,-.044,(h+start)*.5,w,h-start,max(2,round(w/1.52)),max(n-1,1),'frame')
        for x in _centers(w,max(1,round(w/4))):
            f.box(x,.08,(h+start)*.5,.26,.28,h-start,'cdtuf_panel')
    b.box((0,0,h),(w,d,.33),'stone')


class _GalleryWall(_Wall):
    """Upper room and curtain wall share the entrance level, not the site datum."""
    def __init__(self,b,w,r,axis=0.):
        from yibin_lake_section import SILL
        super().__init__(b,w,r)
        self.axis,self.sill = axis,SILL

    def pt(self, u, out, z):
        return super().pt(u+self.axis, out, z+self.sill)


def _activity_aperture(f,w,h):
    """An asymmetric open portal cut through the continuous glass grid, Y03."""
    from yibin_lake_section import GALLERY_END, DOOR_BAY, upper_door
    cx,cz = -.071*w,.642*h
    radius = min(h*.24,w*.071)
    half = radius*1.344
    stretch = 1.395
    n = 128 if not f.lod else 56
    angles = [(k*2*pi/n,False) for k in range(n)]
    if not f.lod:
        # The bent cover plates in Y03 024 have narrow butt joints. Carry
        # the 16 joints of yibin_lobby._curtain_wall_joints to the front.
        for j in range(16):
            a = 2*pi*(j*16+5)/256
            angles.extend(((a-.0017,True),(a+.0017,False)))
        angles.sort()
    n = len(angles)
    outside,glass,rim,inside,lining,profile = [],[],[],[],[],[]
    thin = f.lod<2
    # A flat cap clears the transoms (out=.0885). The mullion ends tuck
    # halfway under its face, keeping the clear opening and stair unchanged.
    for a,_ in angles:
        x,y = cos(a),sin(a)
        r = radius*(1+.118*cos(3*a-.553))
        r0 = half/max(abs(x),abs(y))
        p,q = cx+x*r*stretch,cz+y*r
        u,v = cx+x*(r+.126)*stretch,cz+y*(r+.126)
        profile.append(((p+u)*.5,(q+v)*.5))
        outside.append(f.pt(cx+x*r0*stretch,-.039,cz+y*r0))
        glass.append(f.pt(u,-.039,v))
        rim.append(f.pt(u,.109,v))
        inside.append(f.pt(p,.109,q))
        lining.append(f.pt(p,-.348 if thin else -2.51,q))
    quads = [(k,(k+1)%n,n+(k+1)%n,n+k) for k in range(n)]
    pane = 'room_lobby_pane' if thin else 'glass'
    f.b.mesh(outside+glass,quads,pane)
    f.b.mesh(glass+rim,quads,'frame')
    f.b.mesh(inside+lining,quads,'room_gasket' if thin else 'cdtuf_soffit')
    for k,(_,joint) in enumerate(angles):
        j = (k+1)%n
        f.b.face([rim[k],rim[j],inside[j],inside[k]],'cdtuf_gasket' if joint else 'cdtuf_zinc')
    edge = .38*w
    top,bot = h-.12,.31*h
    rng = Random('Y03 lakeside lobby')
    # Frit bands and sill rails follow an uninterrupted grid. The central bars
    # stop exactly at the cut edge so the landing remains clear in every view.
    def segments(coord,axis,lo,hi):
        hits = []
        for a,b in zip(profile,profile[1:]+profile[:1]):
            if min(a[axis],b[axis])<=coord<max(a[axis],b[axis]):
                t = (coord-a[axis])/(b[axis]-a[axis])
                hits.append(a[1-axis]*(1-t)+b[1-axis]*t)
        if len(hits)>=2:
            return ((lo,min(hits)),(max(hits),hi))
        return ((lo,hi),)
    grid_rows = [bot + (top-bot)*v for v in (0.,.132,.254,.368,.529,.643,.748,.824,1.)]
    for s in (-1,1):
        start,end = (cx+half*stretch,edge) if s==1 else (-edge,cx-half*stretch)
        cols = max(3,round((end-start)/1.382))
        width = (end-start)/cols
        for j in range(cols):
            x = start+(j+.5)*width
            for i,(low,high) in enumerate(zip(grid_rows,grid_rows[1:])):
                if thin and s==1 and j in (DOOR_BAY,DOOR_BAY+1) and i in (4,5):
                    if i==4:
                        z = grid_rows[4]
                        height = grid_rows[6]-z
                        f.sheet(x,-.04,z+height*.5,width,height,'glass_room0')
                        f.box(x,.038,z+height,width,.081,.089,'frame')
                        f.box(x+width*(.4 if j==DOOR_BAY else -.4),.103,z+1.023,.029,.066,.565,'silver')
                    continue
                vent = thin and i in (1,5) and rng.random() < (.337 if s>0 else .196)
                swing = rng.uniform(.143,.396) if vent else 0.
                f.sheet(x,-.04,(low+high)*.5,width,high-low,pane,swing)
                if vent:
                    f.box(x,swing-.001,low,width,.097,.069,'frame')
                    for a in (-1,1):
                        pp = x+a*(width-.037)*.5
                        f.line((pp,-.011,high),(pp,swing-.014,low),.027,'frame')
                        f.line((pp,-.084,low+.282),(pp,swing-.065,low+.068),.014,'silver')
            f.box(x-width*.5,.001,(top+bot)*.5,.067,.164,top-bot,'frame')
    for zmin,zmax in ((bot,cz-half),(cz+half,top)):
        if zmax>zmin:
            f.sheet(cx,-.04,(zmin+zmax)*.5,2*half*stretch,zmax-zmin,pane)
    for j in range(11):
        x = cx+half*stretch*(j*.2-1)
        for za,zb in segments(x,0,bot,top):
            f.box(x,.001,(za+zb)*.5,.063,.166,zb-za,'frame')
    for z in grid_rows:
        for xa,xb in segments(z,1,-edge,edge):
            if thin and z==grid_rows[5] and xb==edge:
                p0,p1 = upper_door(w,h)
                for p,q in ((xa,p0),(p1,xb)):
                    f.box((p+q)*.5,.005,z,q-p,.167,.067,'frame')
            else:
                f.box((xa+xb)*.5,.005,z,xb-xa,.167,.067,'frame')
    # Landing, exterior stair and glass balustrade. Rise and return mirror
    # the profile in Y03 photographs, leaving the lobby visible through it.
    low, high, run = cz-.624*radius, h*.672, 1.217*radius
    left = cx-.706*radius
    f.box(left,-.41,low-.17,1.83,4.3,.34,'cdtuf_panel')
    start = left+.75+run
    f.box((start+GALLERY_END)*.5,.91,high-.364,GALLERY_END-start,1.92,.728,'cdtuf_panel')
    # Join the full two-panel upper exit to the gallery, flush with both decks.
    jamb,_ = upper_door(w,h)
    f.box((jamb+GALLERY_END)*.5,-.139,high-.329,GALLERY_END-jamb,.178,.658,'cdtuf_panel')
    steps = max(9,round((high-low)/.17))
    for k in range(steps):
        f.box(left+.75+run*(k+.5)/steps,.91,low+(high-low)*(k+1)/steps-.28,
              run/steps+.004,1.93,.58,'cdtuf_ceiling')
    a,c = left+.75,left+.75+run
    for v in (0.,1.049):
        f.line((a,1.89,low+v),(c,1.89,high+v),.042,'silver')
        f.line((c,1.89,high+v),(GALLERY_END,1.89,high+v),.042,'silver')
    f.box(GALLERY_END,.937,high+.512,.028,1.95,1.024,'glass_room0' if thin else 'glass')
    f.line((GALLERY_END,-.015,high+1.049),(GALLERY_END,1.89,high+1.049),.042,'silver')
    f.box(GALLERY_END,.001,high+.524,.05,.05,1.064,'silver')
    for xa,xb,za,zb in ((left-.904,a,low,low),(a,c,low,high),(c,GALLERY_END,high,high)):
        for z1,z2,m in ((-.766,.081,'plaster'),(.084,1.023,'glass_room0' if thin else 'glass')):
            f.b.face([f.pt(xa,1.919,za+z1),f.pt(xb,1.919,zb+z1),
                      f.pt(xb,1.919,zb+z2),f.pt(xa,1.919,za+z2)],m)
        cols = max(1,round((xb-xa)/1.06))
        for j in range(cols+1):
            f.box(xa+(xb-xa)*j/cols,1.916,za+(zb-za)*j/cols+.524,.039,.049,1.066,'silver')


def _activity_roof(f,w,d,h,back):
    """Y03 site plan, eight openings above the third-floor lake terrace.

    The plan shows a slot about a quarter of the building length. Register
    the ends to the existing column grid, three cells per structural bay.
    Depth here is measured inwards from the lake curtain wall.
    """
    pitch = w*.76/24
    left,right = -9*pitch,-pitch
    near,far = back*.364,back*.856
    for a,c,y0,y1 in ((-w/2-f.axis,left,0,d),(right,w/2-f.axis,0,d),
                      (left,right,0,near),(left,right,far,d)):
        f.box((a+c)*.5,-(y0+y1)*.5,h+.035,c-a,y1-y0,.074,'cdtuf_roof')
    return left,right,near,far


def _lake_stone(b):
    """Pale dressed panels on the low lake walls, in building metres."""
    m = b.define('cdtuf_lake_stone','#ddd9d0',.69)
    if not b.uv or not getattr(m,'node_tree',None):
        return
    p = next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    if p.inputs['Base Color'].is_linked:
        return
    from lookdev import Graph
    g = Graph(m.node_tree)
    xyz = g.node('TexCoord',-1730,180,'活动中心局部坐标').outputs['Object']
    unit = g.node('NewGeometry',-1540,640,'独立石板').outputs['Random Per Island']
    tone = g.remap(unit,0.,1.,.936,1.054,-1280,620,'板材色差')
    grain = g.noise(xyz,77.,2.6,-1240,206,'石英细粒')
    fleck = g.remap(grain,.24,.78,.88,1.1,-982,276)
    damp = g.noise(xyz,3.78,4.1,-1230,-200,'局部吸水差异')
    patch = g.remap(damp,.26,.73,1.041,.951,-975,-4,'石材斑驳')
    gain = g.op('MULTIPLY',tone,g.op('MULTIPLY',fleck,patch,-743,251),-704,531)
    base = g.vec('SCALE',m.diffuse_color[:3],gain,-476,507)
    # A little unequal splash at the paving joint. Local Z=0 is the
    # pavement, while the entrance itself sits 1.7 m higher.
    z = g.node('SeparateXYZ',-1230,-570)
    g.set(z.inputs[0],xyz)
    reach = g.remap(damp,.38,.71,-.042,.158,-986,-219,'局部湿痕高度')
    gap = g.op('SUBTRACT',z.outputs[2],reach,-735,-385)
    stain = g.remap(gap,-.053,.014,.22,0.,-521,-288)
    colour = g.mix(base,(.37,.32,.24,1.),stain,-220,431,'MULTIPLY','板底尘迹')
    g.set(p.inputs['Base Color'],colour)
    g.set(p.inputs['Normal'],g.bump(grain,.23,.0013,-262,-32,'细凿面'))
    g.set(p.inputs['Roughness'],g.remap(grain,.26,.76,.57,.82,-270,190))


def _lake_cladding(f, w, west, east):
    """Wrap the two cheeks, sill wall and exposed apron in the Y03 bond."""
    from yibin_lake_section import SILL, SOFFIT, RECESS
    if f.lod>=2:
        return
    _lake_stone(f.b)
    # Y03 027/028 show about six courses from the west door sill to the
    # soffit. In 012 the shorter wall below the fins has three courses.
    # Continue their lines around each corner, cutting the bottom row.
    rise = SOFFIT/6
    below = (-SILL+.018,-2*rise,-rise,0.)
    above = tuple(i*rise for i in range(7))
    joint,thick = .009,.025

    def panels(a,c,out,levels,side=0):
        # On returns the run follows t and the outward normal is +/- X.
        def slab(u,v,z,width,depth,height,mat):
            if side:
                f.box(out+side*v,u,z,depth,width,height,mat)
            else:
                f.box(u,out+v,z,width,depth,height,mat)
        lo,hi = levels[0],levels[-1]
        slab((a+c)/2,.006,(lo+hi)/2,c-a,.016,hi-lo,'room_grout')
        count = max(1,round((c-a)/1.02))
        pitch = (c-a)/count
        for low,high in zip(levels,levels[1:]):
            for i in range(count):
                slab(a+(i+.5)*pitch,.5*thick,(low+high)/2,
                     pitch-joint,thick,high-low-joint,'cdtuf_lake_stone')

    full = below+above[1:]
    front,lip = .065,.898
    jamb = w*.465
    # Front pieces cap the ends of the returns. The recessed course
    # between them stops at their inside faces.
    panels(-w/2,west+thick,front,full)
    panels(jamb-thick,w/2,front,full)
    panels(-RECESS,front,west,above,1)
    panels(-RECESS,front,jamb,full,-1)
    panels(east+thick,jamb-thick,-RECESS,below)
    panels(-5.18,east+thick,lip,below)
    panels(-RECESS,lip,east,below,1)


def _lake_entrances(f, w, h):
    """Recessed double doors and the transverse landing on TJAD plan 001."""
    from yibin_lake_section import SILL, SOFFIT, DOOR_HEIGHT, ENTRIES, RECESS
    out = -RECESS
    x0,x1 = ENTRIES
    # Carry the existing apron back to the new sill, in the existing footprint.
    # The right exit shares the same protected level path to the stair.
    west,east = -27.21,3.56
    f.box((west+east)*.5,(.898-RECESS)/2,-SILL*.5,east-west,.898+RECESS,SILL,'cdtuf_panel')
    f.box((west+east)*.5,-.625,SOFFIT+.15,east-west,3.312,.30,'plaster')
    f.box(0,-.932,SOFFIT+.497,w*.968,2.624,.394,'plaster')
    for x in ENTRIES:
        _doors(f,x,out,0.,2.14,DOOR_HEIGHT,clear=True)
        for a in (-1,1):
            f.box(x+a*1.42,out+.01,DOOR_HEIGHT*.5,.693,.12,DOOR_HEIGHT,'cdtuf_ceiling')
            f.box(x+a*1.09,out+.093,DOOR_HEIGHT*.5,.081,.058,DOOR_HEIGHT,'frame')
        transom = SOFFIT-DOOR_HEIGHT
        f.box(x,out+.012,DOOR_HEIGHT+.18,3.52,.17,.35,'cdtuf_panel')
        z = DOOR_HEIGHT+(transom+.35)*.5
        f.sheet(x,out,z,3.52,transom-.35,'glass_room1')
        f.grid(x,out+.044,z,3.52,transom-.35,3,1,'frame')
    rng = Random('Y03 entrance')
    for a,c in ((x0+1.77,x1-1.77),(x1+1.77,w*.465)):
        count = max(2,round((c-a)/.726))
        for j in range(count):
            x = a+(c-a)*(j+.5)/count
            f.sheet(x,out,SOFFIT*.5,(c-a)/count,SOFFIT,rooms.glass(rng.choice((0,1,1,2))))
            f.box(x-(c-a)/count*.5,out+.078,SOFFIT*.5,.072,.091,SOFFIT,'frame')
            if x < -13 or x > 4.:
                f.box(x,out+.228,SOFFIT*.5,.134,.29,SOFFIT,'white')
        f.box((a+c)*.5,out+.073,.068,c-a,.132,.136,'frame')
    # Close the high edge next to the terrace. The high flight has its own rail.
    a,c = -5.18,east
    f.box((a+c)*.5,.811,.521,c-a,.018,1.012,'glass_room1')
    f.box((a+c)*.5,.811,1.055,c-a,.064,.054,'silver')
    for i in range(9):
        f.box(a+i*(c-a)/8,.811,.52,.042,.048,1.044,'steel')
    f.box(east,-.61,.523,.025,2.842,1.023,'glass_room1')
    f.box(east,-.61,1.055,.064,2.842,.054,'silver')
    # Opaque end returns and base, below the recessed glazing.
    for a,c in ((-w/2,west),(w*.465,w/2)):
        f.box((a+c)*.5,-1.215,(SOFFIT-SILL)*.5,c-a,2.56,SOFFIT+SILL,'cdtuf_panel')
    f.box(0,out-.18,-SILL*.5,w*.94,.36,SILL,'cdtuf_panel')
    _lake_cladding(f,w,west,east)
    detail.activity_soffit(f,w,h,west,east)


def _auditorium_envelope(b,w,d,back,roof):
    # Preserve the outside faces and lobby wall. Leave a continuous void
    # behind the lobby for the curved seating, full stage and fly space.
    left,right,front,rear=-19.56,25.96,-10.17,19.23
    inside=.68,16.51
    def slab(x0,x1,y0,y1,z0,z1):
        b.box(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),
              (x1-x0,y1-y0,z1-z0),'cdtuf_panel')
    slab(-w/2,w/2,back-d/2,front,0.,roof)
    slab(-w/2,w/2,rear,d/2,0.,roof)
    slab(-w/2,left,front,rear,0.,roof)
    slab(right,w/2,front,rear,0.,roof)
    slab(left,right,front,rear,0.,inside[0])
    slab(left,right,front,rear,inside[1],roof)


def _activity(b,w,d,h):
    # Keep the existing bank, gate threshold and water level. Y03 024 and 027
    # put the bottom of the curtain wall ~4.6 m above this door, not above grade.
    from yibin_lake_section import SILL, GLASS_CENTRE
    site = _Wall(b,w,d/2)
    front = _GalleryWall(b,w,d/2)
    f = _GalleryWall(b,w,d/2,GLASS_CENTRE)
    roof = h+SILL
    if b.lod<2:
        back = min(d*.28,9.7)
        _auditorium_envelope(b,w,d,back,roof)
        well = _activity_roof(f,w,d,h,back)
        rooms.activity_hall(f,w,h,back,well)
    else:
        _auditorium_envelope(b,w,d,2.56,roof)
        b.box((0,0,roof+.035),(w,d,.074),'cdtuf_roof')
        f.box(0,-2.45,h*.629,w*.76,.29,h*.667,'cdtuf_shadow')
    _lake_entrances(front,w,h)
    for sign in (-1,1):
        width = .12*w-sign*f.axis
        x = sign*(w-width)/2
        front.box(x,-1.27,h*.654,width,2.61,h*.692,'cdtuf_panel')
        if b.lod < 2:
            front.box(x,-back*.5,h*.655,width,back-.147,h*.69,'cdtuf_panel')
            rooms.cladding(front,x,.042,h*.654,width,h*.692,sign)
    front.box(0,-1.22,h*.312,w,2.9,.28,'plaster')
    front.box(0,-1.28,h-.058,w,2.63,.139,'white')
    _activity_aperture(f,w,h)
    _water_stairs(site)
    # Y03 plans 002/003 & fig 013: 8-tier shingled terracotta-crimson stair drum
    # with terrace-level frameless glass balustrade and stainless-steel rail.
    detail.activity_stair_drum(b, w, d, h)
    # Y08 fig 08: West-wing recessed cutout lettering 'STUDENT ACTIVITY CENTER'.
    detail.activity_west_signage(b, w, d, h)
    # Y03 figs 029/030: 2F lakeside walnut cafe terrace w/ burgundy umbrellas & pergola beams.
    detail.activity_cafe_terrace(b, w, d, h)
    # Y03 figs 014/018: Lakefront foyer diagrid ceiling, bronze stair & social steps.
    interiors_ext.build_activity_foyer_ext(b, w, d, h)
    for k,g in enumerate(_sides(b,w,d)[1:]):
        g.box(0,.059,h*.423,g.length*.71,.18,h*.61,'glass_dark')
        g.grid(0,.174,h*.423,g.length*.71,h*.61,max(3,round(g.length*.51)),4,'steel')
        for u in _centers(g.length*.71,max(2,round(g.length*.46))):
            g.box(u,.26,h*.423,.13,.51,h*.61,'cdtuf_sunshade')
    import yibin_auditorium
    yibin_auditorium.build(b,w,d,roof)
    if b.lod<2:
        # Keep the two southern intakes on the slab beside the open terrace.
        for x in (well[0]-4.55,well[0]-1.30,w*.229,.304*w):
            f.box(x,-4.56,h+.693,1.426,1.16,1.283,'room_flash')
            f.box(x,-3.962,h+.691,1.217,.053,.926,'room_filter')
            for j in range(8):
                f.box(x,-3.904,h+.313+j*.099,1.25,.09,.035,'silver')
        # Stop the walkway just short of the folded lake-side coping.
        end = min(3.47,well[2]-.196)
        for x in _centers(w*.76,round(w*.482)):
            f.box(x,-(end+.05)*.5,h+.096,.836,end-.05,.068,'room_guide')


def build(b, kind, w, d, h, floors, seed=0, entrance=True, courtyard=None):
    """Construct one exterior in a shared Kit, without flushing or placing it.

    Width and depth give the local cladding envelope. Height is measured to
    the roof deck. Pass True for an estimated court or (x, y) for its clear
    dimensions. Main teaching blocks default to an open court.
    """
    if min(w,d,h)<=0 or floors<1:
        raise ValueError('A campus wing needs positive extents and storeys')
    _palette(b)
    floors = int(floors)
    if kind=='rotunda':
        return _rotunda(b,w,d,h)
    if kind=='gym' and floors==1:
        return _workshop(b,w,d,h)
    if kind=='apartment':
        return _tower(b,w,d,h,floors,seed,entrance)
    if kind=='activity':
        return _activity(b,w,d,h)
    if kind=='bridge':
        return _bridge(b,w,d,h,floors)
    sides = _sides(b,w,d)
    if kind=='gym':
        b.box((0,0,h/2),(w-.48,d-.48,h),'cdtuf_soffit')
        for i,f in enumerate(sides):
            _sports(f,i,h)
        return _roof(b,w,d,h,None,seed,kind)
    main = kind in ('tongbo','pengbo') and floors>1
    courtyard = main if courtyard is None else courtyard
    hole = None
    if courtyard and min(w,d)>14:
        ix,iy = (min(20,w*.403),min(27,d*.424)) if courtyard is True else courtyard
        hole = (min(max(ix,4.),w-10),min(max(iy,4.),d-10))
    gallery = min(1.96,(w-hole[0])*.142,(d-hole[1])*.142) if hole else 0.
    inner = tuple(v+2*gallery for v in hole) if hole else None
    gap = min(hole[0]*.26,4.1) if main and hole and entrance else 0.
    cut = _PASSAGES.get((kind,w,d,hole)) if not gap else None
    # The photos of Zhonghong show warm gold soffits under every overhang.
    soffit = 'lake_trim' if kind=='waterside' else 'cdtuf_ceiling'
    pitch = h/floors
    arcaded = floors>1 and kind not in ('dorm','apartment','service') and min(w,d)>6
    inset = .394 if kind=='dorm' else .353
    ground = min(3.18 if main else 1.58,w*.162,d*.162)
    z0 = pitch if arcaded else 0.
    # Keep the court and the through-passage clear. In the detailed modes
    # the backing is a recessed core, with actual occupied perimeter floor area.
    roomed = (main or kind=='waterside') and b.lod<2 and min(w,d)>12
    core_limit = .5*min(w-inner[0],d-inner[1])-.39 if inner else min(w,d)*.43
    roomed = roomed and core_limit>ground+1.86
    upper_core = min(core_limit,6.47) if roomed else inset
    lower_core = min(core_limit,ground+4.914) if roomed else ground
    dining = yibin_refectory.opening(b,kind,w,d,h,floors,hole,entrance,ground)
    hall = kind == 'office' and (w, d, h) == yibin_court.SIZE and floors == 2
    # Keep the double-height office lobby void at every detail level.
    lobby_gap = min(18., w * .44) if kind == 'office' and floors == 6 else 0.
    s05 = kind == 'canteen' and hole is None and (w, d, h) == (88, 48, 13.8)
    if hall:
        # The upper courtyard is the second-storey datum. No intermediate slab
        # or office infill crosses this double-height space (Y03, plans 002/003).
        yibin_hall_detail.build(b)
    elif arcaded:
        # On S05 Phase-2 Canteen, keep the ground/2F dining
        # hall open in front of the rear service zone so build_s05_canteen_interior
        # is visible & walkable through the glazed arcade.
        if s05:
            # The stair slab belongs to the interior. Cap the service block at
            # 2F so it cannot protrude through the lower north-east terrace.
            b.box((0., 19.14, pitch), (w - 2 * inset, 9.4, 2*pitch), 'cdtuf_soffit')
        else:
            _ring(b,w-2*lower_core,d-2*lower_core,inner,0,pitch,
                  'room_paint' if roomed else 'cdtuf_shadow',gap or dining or lobby_gap or cut)
            if dining:
                yibin_refectory.build(b,dining,pitch,ground,inner)
            _ring(b,w,d,inner,pitch-.072,pitch+.031,soffit,lobby_gap)
    if not (s05 or hall):
        if lobby_gap:
            _ring(b,w-2*upper_core,d-2*upper_core,inner,z0,min(h,pitch*2.),
                  'cdtuf_soffit',lobby_gap)
            if h > pitch * 2.:
                _ring(b,w-2*upper_core,d-2*upper_core,inner,pitch*2.,h,'cdtuf_soffit')
        else:
            _ring(b,w-2*upper_core,d-2*upper_core,inner,z0,h,
                  'room_paint' if roomed else 'cdtuf_soffit')
    if roomed:
        for j in range(floors):
            base = pitch*j
            _ring(b,w-.712,d-.712,inner,base-.061,base+.092,'room_tile')
            _ring(b,w-.727,d-.727,inner,base+pitch-.186,base+pitch-.074,'room_ceiling')
        # Close the two returns of the open entrance passage.
        if gap:
            for sign in (-1,1):
                sides[0].box(sign*(gap+.16)*.5,-(ground+lower_core)*.5,pitch*.5,
                             .161,lower_core-ground+.095,pitch,'room_paint')
        for k in (0,2):
            fc = _face_cut(cut,k)
            if not fc:
                continue
            for sign in (-1,1):
                sides[k].box(fc[0]+sign*(fc[1]+.16)*.5,-(ground+lower_core)*.5,
                             pitch*.5,.161,lower_core-ground+.095,pitch,'room_paint')
    if hole:
        north = kind=='waterside' and (w,d)==(42.4,36.5) and hole==(13,13) and floors==4
        _gallery(b,hole,pitch,floors,gallery,gap,north_court=north,cut=cut)
    for i,f in enumerate(sides):
        rng = Random(f'{seed}|{i}')
        if hall and i==3:
            yibin_court.build(b,f)
            continue
        if arcaded:
            _arcade(f,i,pitch,ground,main,gap,entrance,rng,roomed,dining,
                    occupied=hall or s05, west=hall, lobby=lobby_gap,
                    cut=_face_cut(cut,i,w), soffit=soffit)
        if s05:
            continue  # staggered upper envelope wraps all four arcades together
        n = floors-int(arcaded)
        if roomed:
            rooms.floor_zone(f,i,0,pitch,lower_core-ground,seed,
                             start=-ground,office=True,
                             gap=(gap if i==0 else 0) or _room_gap(cut,i,w))
            for j in range(1,floors):
                rooms.floor_zone(f,i,pitch*j,pitch,upper_core-.35,seed,
                                 office=(j==1 and i==0))
        if kind=='dorm':
            # Y22 and Y23 show a taller ground floor in the four original
            # residences. Carry the sill lines round the ends of each wing.
            early = n==6 and abs(h-24.8)<.001
            if i!=2 or not early or not yibin_infills.build(f,d,pitch,n,seed):
                levels = yibin_infills.levels(h) if early else None
                _residence(f,i,pitch,n,seed,entrance,levels)
        elif main and i==0:
            _glazed_front(f,kind,h,pitch,floors)
        elif main or kind in ('teaching','office'):
            if kind=='office' and floors==6 and i in (2,3):
                _office_piers(f,i-2,h,pitch)
            else:
                _academic(f,i,kind,z0,pitch,n,rng,roomed)
            if roomed:
                for u in (-f.length*.485,f.length*.485):
                    rooms.riser(f,u,h,pitch)
            if kind=='office' and floors==6 and i in (2,3):
                # The road-facing corner lies west of this block in Y22.
                _office_corner(f,i-2,h,pitch)
        elif kind=='waterside':
            spans = _SHARED_ROOF.get((kind,w,d),{}).get(i)
            rooms.lakeside(f,i,z0,pitch,n,seed,exposed=spans,
                           opening=_face_cut(cut,i) if cut else None,
                           street_span=_LAKE_STREET.get((w,d,i)))
        else:
            _ribbon(f,i,kind,z0,pitch,n,rng)
            if kind=='canteen' and i==0:
                _dining(f,pitch)
            if kind=='lab' and i==0 and w>75:
                _mech_box(f,w,floors,pitch)
            if i==0 and not arcaded and entrance and w>6:
                _porch(f,0,min(4.9,w*.56),pitch)
    if s05:
        import yibin_canteen_envelope
        yibin_canteen_envelope.build(b, pitch, h)
    else:
        _roof(b,w,d,h,hole,seed,kind)
    if roomed and main:
        rooms.roof_services(sides,h,hole,seed)
    if kind=='office' and floors==6:
        detail.yuebin_detail(b,sides,w,d,h,floors,pitch,seed,portal=_walk_portal)
        interiors_ext.build_yuebin_lobby_and_offices(b,w,d,h,floors,hole)
    elif kind=='canteen':
        detail.canteen_detail(b,sides,w,d,h,floors,pitch,hole,dining,seed)
        if s05:
            interiors_ext.build_s05_canteen_interior(b,w,d,h,floors)
    elif kind=='teaching' and floors==2 and w<=25:
        detail.annex_teaching_detail(b,sides,w,d,h,floors,pitch)
    elif kind=='dorm':
        has_infills = (round(w,2), round(d,2)) in yibin_infills.FRONTS and floors==6 and abs(h-24.8)<.001
        detail.dorm_detail(b,sides,w,d,h,floors,pitch,seed,has_infills)
        interiors_ext.build_residential_foyer_and_rooms(b,sides,kind,w,d,h,floors,pitch,seed,has_infills)
        _residence_roof(b,w,d,h,seed)
    # S05 has its own service drops outside the retained pedestrian strip.
    if not s05 and kind in ('tongbo','pengbo','waterside','teaching','lab','office','canteen'):
        interiors_ext.build_teaching_lab_ext(b,sides,kind,w,d,h,floors,pitch,hole,seed)
    if kind in ('tongbo','pengbo'):
        detail.academic_courtyard_and_facade_detail(b,sides,kind,w,d,h,floors,pitch,hole,seed)
        interiors_ext.build_academic_coffered_lobby(b,sides,kind,w,d,h,pitch,hole)
    elif kind=='waterside':
        detail.zhonghong_detail(b,sides,w,d,h,floors,pitch,hole,seed)
        interiors_ext.build_zhonghong_lakeside_lab(b,sides,w,d,h,floors,pitch,hole,seed)


def _circle_mesh(b, w, d, h, z, mat, count):
    """Elliptical drum. Keep separate faces for the cap and soffit."""
    pts = [(w/2*cos(2*pi*i/count),d/2*sin(2*pi*i/count),zz)
           for zz in (z,z+h) for i in range(count)]
    sides = [(i,(i+1)%count,count+(i+1)%count,count+i) for i in range(count)]
    b.mesh(pts,sides+[tuple(reversed(range(count))),tuple(range(count,count*2))],mat)


def _rotunda(b,w,d,h):
    """Low curved annex on the athletic-field side of Pengbing."""
    detail.rotunda_detail(b,w,d,h)


def _workshop(b,w,d,h):
    """Large-span practical training shed. Ground access for loading."""
    b.box((0,0,h*.495),(w-.45,d-.45,h*.99),'cdtuf_panel')
    for i,f in enumerate(_sides(b,w,d)):
        length = f.length
        width = length*.92
        f.box(0,-.105,h*.7,width,.281,h*.24,'glass_dark')
        f.grid(0,.072,h*.7,width,h*.24,round(width/1.83),2,'silver')
        f.box(0,-.18,.48,length,.238,.96,'stone')
        for u in _centers(length,max(3,round(length/6.6))):
            f.box(u,.026,h*.495,.286,.59,h*.99,'plaster')
        if i in (0,2):
            for s in (-1,1):
                u = s*length*.24
                f.box(u,.033,2.63,5.94,.375,5.26,'frame')
                f.box(u,.231,2.57,5.51,.061,5.09,'cdtuf_zinc')
                if b.lod<2:
                    for z in _centers(4.87,24):
                        f.box(u,.275,2.58+z,5.48,.033,.032,'steel')
                f.box(u,.691,5.48,6.55,1.79,.178,'silver')
    b.box((0,0,h-.055),(w+.41,d+.51,.28),'cdtuf_ceiling')
    for i in range(1,5):
        b.box((w*(i/5-.5),0,h+.11),(.29,d+.66,.16),'cdtuf_zinc')
    for i in range(1,4):
        b.box((0,d*(i/4-.5),h+.125),(w+.67,.29,.16),'cdtuf_zinc')
    if b.lod<2:
        for x in _centers(w,round(w/1.12)):
            b.box((x,0,h+.094),(.05,d+.52,.055),'plaster')


def _weathered_render(b):
    """Fine render under the eaves. Both ends share the same metre scale."""
    m=b.define('cdtuf_rainscreen','#cfccc6',.81)
    if b.lod==2 or not b.uv:
        return
    p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    if p.inputs['Base Color'].is_linked:
        return
    from lookdev import Graph
    g=Graph(m.node_tree)
    xyz=g.node('TexCoord',-1700,350,'楼体米制坐标').outputs['Object']
    uv=g.vec('MULTIPLY',xyz,(1.,1.,.067),-1480,430)
    streak=g.noise(uv,2.25,3.7,-1250,440,'竖向雨痕')
    broad=g.noise(xyz,.185,4.5,-1250,110,'粉刷色差')
    z=g.node('SeparateXYZ',-1450,-270)
    g.set(z.inputs[0],xyz)
    soil=g.remap(z.outputs[2],.19,3.17,.52,1.,-1090,-240,'地面溅水')
    rain=g.remap(streak,.325,.596,.726,1.,-922,439)
    tone=g.remap(broad,.28,.688,.80,1.09,-898,95)
    value=g.op('MULTIPLY',rain,tone,-658,362)
    value=g.op('MULTIPLY',value,soil,-462,340)
    base=g.vec('SCALE',tuple(m.diffuse_color)[:3],value,-253,352)
    g.set(p.inputs['Base Color'],base)
    grit=g.noise(xyz,74.,2.9,-745,-393,'抹面砂浆')
    g.set(p.inputs['Normal'],g.bump(grit,.22,.0023,-374,-274))


def _tower_end(f,high,h,pitch,floors):
    """Retain the mostly blind S10 gable and S11–12 paired stair lights."""
    d=f.length
    f.box(0,-.14,h/2,d,.248,h,'cdtuf_soffit')
    if f.lod<2:
        # An actual recessed expansion joint behind each course. The
        # movement joints are independent of the stair glazing.
        n=max(4,round(d/3.1))
        for u in _centers(d,n):
            for i in range(2*floors):
                f.box(u,-.002,(i+.5)*pitch*.5,d/n-.018,.039,pitch*.5-.016,'cdtuf_rainscreen')
        f.box(0,.035,.359,d,.149,.718,'concrete')
        f.box(0,.065,.743,d+.057,.186,.057,'room_flash')
        f.box(0,.067,h-.088,d+.042,.187,.148,'room_course')
        f.box(0,.119,h-.196,d+.048,.061,.085,'cdtuf_zinc')
        # One outside stack, located on the solid return. Feed through the
        # parapet and discharge into the sock of a trapped yard drain.
        u=d*(-.423 if high else .425)
        f.line((u,.189,h-.307),(u,-.258,h-.143),.076,'cdtuf_pipe',8)
        f.line((u,.189,.351),(u,.189,h-.289),.075,'cdtuf_pipe',9)
        f.line((u,.189,.372),(u,.364,.177),.076,'steel',8)
        f.line((u,.364,.2),(u,.364,.013),.086,'steel',8)
        f.box(u,.37,.012,.444,.479,.029,'steel')
        for i in range(floors):
            z=(i+.722)*pitch
            f.box(u,.122,z,.176,.291,.042,'steel')
            f.line((u,.189,z-.063),(u,.189,z+.057),.092,'cdtuf_zinc',8)
    else:
        f.box(0,-.018,h/2,d,.072,h,'cdtuf_rainscreen')
    if high:
        f.box(d*.327,-.036,h/2,1.81,.22,h,'glass_dark')
        for i in range(floors):
            for s in (-1,1):
                x = -.128*d+s*.624
                z=(i+.57)*pitch
                f.sheet(x,.031,z,.827,1.54,'glass_dark')
                if f.lod<2:
                    f.box(x,.094,z,.059,.139,1.58,'frame')
                    f.box(x,.075,z-.789,.925,.19,.059,'room_flash')
            f.box(d*.327,.049,i*pitch+.26,1.83,.104,.52,'steel')
    else:
        x=-d*.37
        f.box(x,.029,h*.5,3.54,.28,h,'glass_dark')
        f.grid(x,.186,h*.5,3.54,h,3,floors,'silver')
        if f.lod<2:
            for i in range(floors):
                f.box(x,.197,i*pitch+.162,3.54,.073,.324,'frame')
                if i>0 and i%3==1:
                    f.sheet(x+1.18,.256,(i+.844)*pitch,1.104,pitch*.252,'glass',.192)
                    f.box(x+1.18,.45,(i+.718)*pitch,1.153,.056,.063,'frame')


def _tower_lights(f,x,z,width,height,rng):
    """Projecting corner units, screened vents and fixed return panes."""
    depth=rng.choice((-.116,-.116,-.072))
    f.sheet(x,-.217,z,width,height,'cdtuf_shadow')
    for side in (-1,1):
        u=x+side*width*.25
        shade=rng.random()
        if shade<.39:
            drop=height*rng.uniform(.18,.89)
            f.sheet(u,-.189,z+(height-drop)*.5,width*.48,drop,
                    rng.choice(('room_shade0','room_shade1','room_shade2')))
        top=height*.263
        f.sheet(u,depth,z-top*.5,width*.5,height-top,rooms.glass(rng.choice((1,2,3))))
        open_by=rng.uniform(.119,.282) if rng.random()<.155 else 0.
        f.sheet(u,depth,z+(height-top)*.5,width*.5,top,rooms.glass(rng.choice((1,2,3))),open_by)
        if open_by:
            f.box(u,depth+open_by,z+height*.5-top,width*.5,.06,.053,'frame')
    f.box(x,depth+.031,z,.054,.088,height,'frame')
    f.box(x,depth+.027,z+height*.237,width,.085,.058,'frame')
    f.box(x,.049,z-height*.5,width+.065,.315,.083,'room_flash')


def _tower(b,w,d,h,floors,seed,entrance):
    """Residential slabs. Two projecting stairs or one bronze crown."""
    _weathered_render(b)
    high = floors>=14
    detailed_tower = high and b.lod<2 and b.uv
    if detailed_tower:
        import yibin_towers
    pitch = h/floors
    b.box((0,0,h*.5),(w-.46,d-.46,h),'cdtuf_ceiling')
    for k,f in enumerate(_sides(b,w,d)):
        rng = Random(f'{seed}-{k}')
        if k%2:
            _tower_end(f,high,h,pitch,floors)
            continue
        n = max(5,round(w/3.7))
        step = w/n
        for i in range(floors):
            f.box(0,-.103,i*pitch+.32,w,.311,.64,'cdtuf_panel')
            f.box(0,-.121,(i+1)*pitch-.231,w,.29,.462,'plaster')
            for j,u in enumerate(_centers(w,n)):
                z = (i+.524)*pitch
                f.box(u-step*.5+.19,-.075,z,.38,.336,pitch-1.07,'plaster')
                x = u+.19
                if b.lod<2 and not high:
                    _tower_lights(f,x,z,step-.36,pitch-1.04,rng)
                    if j in (0,n-1) or (j%4==1 and i%2):
                        f.box(x,.077,z-.926,step*.88,.67,.131,'cdtuf_panel')
                        f.box(x,.375,z-.432,step*.81,.047,.866,'glass_room0')
                        f.box(x,.379,z+.014,step*.84,.082,.054,'silver')
                        for side in (-1,1):
                            f.box(x+side*step*.401,.163,z-.431,.064,.531,.889,'silver')
                else:
                    if detailed_tower:
                        yibin_towers.window(f,x,z,step-.36,pitch-1.04,rng)
                    else:
                        f.sheet(x,-.21,z,step-.36,pitch-1.04,
                                rng.choice(('glass_dark','glass','glass')))
                    if b.lod<2:
                        f.box(x,-.092,z,.055,.25,pitch-1.03,'frame')
                        f.box(x,-.095,z+.48,step-.37,.24,.049,'frame')
        f.box(0,.072,.284,w,.154,.548,'concrete')
        if high and k==2:
            for s in (-1,1):
                x = s*w*.197
                core_w = w*.167
                if detailed_tower:
                    yibin_towers.stairs(f,x,core_w,h,floors)
                else:
                    f.box(x,.193,h*.5+2.64,core_w,1.96,h+5.28,'plaster')
                f.box(x,.186,h+5.3,core_w+.17,2.14,.119,'stone')
                if detailed_tower:
                    continue
                for i in range(floors+1):
                    for side in (-1,1):
                        c = x+side*core_w*.313
                        f.sheet(c,1.188,(i+.5)*pitch,.83,1.32,'glass_dark')
        if not k and entrance:
            _porch(f,0,4.27,pitch)
    detail.apartment_detail(b,_sides(b,w,d),w,d,h,floors,pitch,high,seed)
    interiors_ext.build_residential_foyer_and_rooms(b,_sides(b,w,d),'apartment',w,d,h,floors,pitch,seed,False)
    _roof(b,w,d,h,None,seed,'apartment')
    if not high:
        for f in _sides(b,w,d):
            if b.lod==2:
                f.box(0,-.078,h+1.11,f.length,.24,2.21,'cdtuf_bronze')
            else:
                for z in (.809,2.148):
                    f.box(0,.031,h+z,f.length,.178,.102,'cdtuf_bronze')
            for x in _centers(f.length,round(f.length/.61)):
                f.box(x,.082,h+1.11,.115,.24,2.25,'cdtuf_copper')
            f.box(0,.009,h+2.294,f.length+.154,.56,.17,'plaster')


def _office_piers(f, side, h, pitch):
    """White vertical returns framing Y22's tall dark daylight slots."""
    n = max(5,round((f.length-1.8)/2.03))
    span = (f.length-1.72)/n
    rng = Random(473316+side)
    # The floor behind a two-storey band has a recessed insulated spandrel.
    for u in (-1,1):
        f.box(u*(f.length-.86)*.5,-.117,(h+pitch)*.5,.86,.436,h-pitch,'cdtuf_panel')
    for j,x in enumerate(_centers(f.length-1.72,n)):
        for level in range(1,6):
            z = (level+.5)*pitch
            a = 0 if level<3 else 1 if level==3 else 2
            width = span*(.668,.773,.477,.729,.588,.805,.569,.747)[(j+3*a)%8]
            for sign in (-1,1):
                f.box(x+sign*(span+width)*.25,-.105,z,(span-width)*.5,
                      .412,pitch,'cdtuf_panel')
            if f.lod==2:
                f.sheet(x,-.22,z,width,pitch,'glass_dark')
                continue
            # The very dark insulated return is recessed from the pane.
            f.sheet(x,-.341,z,width,pitch,'cdtuf_shadow')
            if rng.random()<.31:
                drop = pitch*rng.uniform(.148,.74)
                f.sheet(x,-.312,z+pitch*.5-drop*.5,width-.09,drop,
                        rng.choice(('room_shade0','room_shade1','room_shade2')))
            glass = rooms.glass(rng.choice((1,2,2,3,4)))
            f.sheet(x,-.186,z,width,pitch,glass,rng.uniform(-.009,.009))
            for sx in (-1,1):
                f.box(x+sx*(width-.062)*.5,-.141,z,.065,.122,pitch,'frame')
            f.box(x,-.115,z-pitch*.449,width,.143,pitch*.101,'room_gasket')
            f.box(x,-.103,z+pitch*.219,width,.114,.052,'frame')
            if level in (1,3,4):
                f.box(x,-.055,z-pitch*.5,span,.361,.13,'cdtuf_panel')
                f.box(x,.128,z-pitch*.5-.061,span,.083,.079,'room_flash')
            if not f.lod and rng.random()<.175:
                f.sheet(x,-.049,z+.357*pitch,width-.093,pitch*.261,glass,.167)
                f.box(x,.122,z+.226*pitch,width,.084,.056,'frame')
    f.box(0,-.087,h-.121,f.length,.431,.242,'cdtuf_panel')


def _office_corner(f,side,h,pitch):
    """Two-storey recessed blue glass wrapped by a rust-red frame."""
    # Stop on a pier and a floor slab so the red portal never cuts a light.
    bays = max(2,round((f.length-1.8)/2.03))
    width = .86+(f.length-1.72)*round(bays*(.315 if side else .586))/bays
    x = (f.length-width)*(.5 if side==0 else -.5)
    high = 3*pitch-.06
    divisions=max(5,round(width/1.4))
    if f.lod==2:
        f.box(x,.11,high/2,width,.326,high,'glass')
    else:
        # The perimeter wall already has finished offices. A single outer
        # pane per opening now reflects either the street or the lawn.
        rng=Random(139210+side*125)
        for j in range(3):
            f.b.define('yb_cornercoat'+str(j),('#445b65','#486167','#3c525b')[j],.07,.32)
        for j in range(5):
            for k in range(divisions):
                u=x+width*((k+.5)/divisions-.5)
                h0=high*(j+.5)/5
                f.sheet(u,.257,h0,width/divisions,high/5,'yb_cornercoat'+str(rng.choice((0,1,1,2))),
                        rng.uniform(-.005,.005))
        for i in (1,2):
            f.box(x,.207,pitch*i,width,.077,.252,'room_gasket')
    f.grid(x,.32,high/2,width,high,divisions,5,'frame')
    # Butt the two red fascia runs at the inside edge of the longer one.
    # Its outer reach is 1.069 m, well beyond the old 0.555 m end return.
    if side==0:
        f.box(x+.257,.414,high,width+1.624,1.31,.33,'red')
        f.box(f.length*.5+.164,.164,high*.5,.392,.392,high,'frame')
    else:
        f.box(x+.398,.414,high,width+.314,1.31,.33,'red')
    f.box(x+width*(.5 if side==1 else -.5),.414,high/2,.33,1.31,
          high,'red')
    if side==1:
        width = f.length*.496
        x = f.length*.5-width*.5-.26
        high = pitch*2.01
        z = h-high*.5
        if f.lod==2:
            f.box(x,.132,z,width,.44,high,'glass_dark')
        else:
            for i in range(15):
                for k in (-1,1):
                    f.sheet(x+width*((i+.5)/15-.5),.342,z+k*.25*high,
                            width/15,.5*high,'yb_cornercoat'+str(rng.choice((1,2,2))),
                            rng.uniform(-.012,.012))
            f.box(x,.397,z,width,.096,.223,'frame')
        for s in (-1,1):
            f.box(x,.53,z+s*high*.5,width+.76,1.67,.35,'red')
        for i,u in enumerate(_centers(width,15)):
            f.box(x+u,.52,z,.148,1.29,high,'frame')
            if i%2:
                f.box(x+u,.988,z,.994,.1,high,'steel')


def _dining(f,pitch):
    """Canteen overhang and recessed bronze panel facing the sports courts."""
    length = f.length
    width = .81*length
    z = pitch*2.04
    h = pitch*1.23
    f.box(0,.132,z,width,.32,h,'glass_dark')
    f.grid(0,.324,z,width,h,round(width/1.63),4,'frame')
    for s in (-1,1):
        f.box(0,.361,z+s*h*.5,width+.94,1.39,.40,'cdtuf_panel')
        f.box(s*width*.5,.361,z,.46,1.39,h,'cdtuf_panel')
    panel = length*.32
    f.box(0,.785,z,panel,.34,h,'cdtuf_bronze')
    for x in _centers(panel,round(panel/(.446 if f.lod==0 else .819))):
        f.box(x,.941,z,.114,.266,h,'cdtuf_louver')
    if not f.lod:
        for y in _centers(h,8):
            f.box(0,.946,z+y,panel,.162,.065,'cdtuf_copper')


def _mech_box(f, length, n, pitch):
    """Paired glazed cores on the longer industrial frontage."""
    height = n*pitch
    for center, fraction in ((.063,.142),(.326,.073)):
        width = fraction*length
        u = center*length
        f.box(u,.184,height*.5,width,.476,height,'glass')
        f.grid(u,.413,height*.5,width,height,
               max(3,round(width/1.7)),n*2,'frame')
        for sign in (-1,1):
            f.box(u+sign*width*.5,.413,height*.5,.287,.48,height,'cdtuf_panel')


def _water_stairs(f):
    """Broad seated stair and landing over the bank in activity-centre space.

    A cut in the site runs from local x = -30.8 to -5.2, y = -33 to -44.
    Local wall depth is 21 metres. Water sits at -1.58 m in the world and
    the building origin sits 0.134 m above campus datum.
    """
    import yibin_waterfront
    yibin_waterfront.build(f)


def _residence_roof(b,w,d,h,seed):
    """Edge flues and roof-access volumes inferred from the roof silhouettes."""
    if w<31 or d<12:
        return
    rng = Random(f'roof{seed}')
    x = w*.352
    width = min(7.05,w*.134)
    depth = d*.476
    b.box((x,0,h+1.455),(width,depth,2.89),'cdtuf_ceiling')
    b.box((x,0,h+2.946),(width+.41,depth+.41,.193),'stone')
    b.box((x,0,h+3.073),(width+.28,depth+.28,.069),'cdtuf_roof')
    b.box((x-width*.5-.034,d*.084,h+1.113),(.072,1.59,2.23),'frame')
    for s in (-1,1):
        b.box((x,s*(depth*.5+.042),h+1.604),(width*.646,.11,1.546),'glass_dark')
        if b.lod<2:
            for t in _centers(width*.59,5):
                b.box((x+t,s*(depth*.5+.092),h+1.604),(.062,.055,1.573),'silver')
    # A pair of trunk lines runs to the services at the far end of the roof.
    route = .52*w
    b.box((-.014*w,-.069*d,h+.104),(route,.987,.146),'concrete')
    for s in (-1,1):
        y = d*(-.069)+s*.154
        b.rod((-.274*w,y,h+.341),(.246*w,y,h+.341),.107,'cdtuf_zinc',n=6)
        if not b.lod:
            for k in _centers(route,max(3,round(route/3.2))):
                b.box((k-.014*w,y,h+.222),(.108,.26,.248),'steel')
    # Aerial images reveal two staggered rows. Their individual functions
    # and actual dimensions have not been surveyed.
    n = max(4,round(w/5.71))
    for s in (-1,1):
        for j,u in enumerate(_centers(w-4.1,n)):
            y = s*(d*.5-1.51)
            x = u+s*.65
            if j%4==1 and rng.random()<.4:
                continue
            height = rng.uniform(.74,1.41)
            b.box((x,y,h+.067),(1.51,1.28,.185),'stone')
            b.box((x,y,h+height*.5),(.88,.702,height),'plaster')
            b.box((x,y,h+height+.021),(.938,.746,.27),'frame')
            b.box((x,y,h+height+.217),(1.151,.977,.148),'cdtuf_ceiling')
            if b.lod==0:
                for c in (-.081,.046):
                    b.box((x,y,h+height+c),(1.032,.832,.029),'silver')
        if b.lod<2:
            b.box((0,s*(d*.5-.615),h+.054),(w-.92,.241,.036),'steel')
    if not b.lod:
        for x in _centers(w-.95,round(w/3.076)):
            b.box((x,0,h+.041),(.021,d-.81,.01),'steel')
    detail.dorm_roof_detail(b,w,d,h,seed)

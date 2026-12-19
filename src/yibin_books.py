"""Inside the library. Inclined exhibition books and rows of spine-out copies."""
from itertools import pairwise
from math import atan2, cos, pi, radians, sin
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


def _quad(b,points,slot,spine=False,trim=False):
    # Right-hand edge of the spine meets the left of the front cover.
    x,y=slot%8,slot//8
    l,r=(.023,.108) if spine else (.14,.985)
    low,high=.987,.013
    if trim:
        # Small unprinted patch above the title on the spine.
        l,r,low,high=.034,.095,.066,.018
    b.print_uv[len(b.f)]=[((x+u)/8,1-(y+v)/8)
                         for u,v in ((l,low),(r,low),(r,high),(l,high))]
    b.face(points,'lib_jacket_web' if b.lod==2 else 'lib_jacket')


# Y30, 00:16.5 and 00:22.5–23. The curved wall turns through 65° either
# side of the stone doorway. Dimensions and hidden connections are inferred.
_BAYS = 16
_PITCH = radians(65)/_BAYS
_FRONT, _BACK, _OUTER = 13.31, 13.707, 13.762
_DECK, _STEP, _BOARD = .084, .419, .026
_CROWN = _DECK + 8*_STEP


def _book(b, pt, slot, width, height, thickness):
    """Local axes run along the title, into the pages and up the cover."""
    w = width/2

    def cover(j):
        return [pt(u,j,v) for u,v in ((-w,0),(w,0),(w,height),(-w,height))]

    front, back = cover(0), cover(thickness)
    _quad(b,front,slot)
    _quad(b,[back[0],front[0],front[3],back[3]],slot,True)
    if not b.lod:
        # Let both boards overhang the fore edge. Warm cut paper remains
        # visible when the observer walks almost parallel to the shelves.
        pages = []
        for face, j in ((front,.0016),(back,thickness-.0016)):
            inner = cover(j)
            cut = [pt(u,j,v) for u,v in ((-w,.001),(w-.002,.001),
                                           (w-.002,height-.002),(-w,height-.002))]
            for i in (0,1,2):
                for a,c in ((face,inner),(inner,cut)):
                    points = [a[i],c[i],c[i+1],a[i+1]]
                    _quad(b,points if face is front else points[::-1],slot,trim=True)
            pages.append(cut)
        front, back = pages
    for i in ((1,2) if b.lod==2 else (0,1,2)):
        b.face([front[i],back[i],back[i+1],front[i+1]],'lib_textblock')
    if b.lod<2:
        _quad(b,cover(thickness)[::-1],slot,trim=True)


def _rest(b, pt, t, foot, empty=False):
    """Bent sheet-metal shoe and inclined back support with a die-cut arch."""
    w = .054
    h = .157
    def heel(x):
        p = pt(x,t+.154,0)
        return (p[0],p[1],foot)
    # One continuous folding from the low front lip through the heel.
    edges = [[pt(u,j,v) for u in (-w,w)] for j,v in
             ((-.003,.012),(-.003,-.002),(t,-.002))]
    edges.append([heel(-w),heel(w)])
    for a,c in pairwise(edges):
        b.face([a[0],c[0],c[1],a[1]],'silver')
    if empty:
        for sign in (-1,1):
            b.face([pt(sign*u,.001,v) for u,v in
                    ((.03,0),(w,0),(w,.078),(.03,.078))][::sign],'silver')
        arch = []
        for k in range(10):
            a = pi*(1-k/9)
            arch.append((pt(.03*cos(a),.001,.078+.03*sin(a)),pt(w*(2*k/9-1),.001,h)))
        for (x,y),(u,v) in pairwise(arch):
            b.face([x,u,v,y],'silver')
    else:
        b.face([pt(u,t+.001,v) for u,v in ((-w,0),(w,0),(w,h),(-w,h))],'silver')


def _group(b, base, slot, rng, level):
    """Face-out copy, occasional exposed rest, loose copies behind or beside it."""
    # Y30 at 00:16.5 shows slim volumes among larger course books. Build
    # each shoe on the X axis first, then fit the whole row between uprights.
    height = rng.uniform(.212,.332)
    if b.lod<2:
        # Different trims for the thin handbooks and larger course books.
        # Keep the same physical size on the flat copies of each title.
        height += -.021 if slot in _PAPER else .014 if slot in _TINT else 0.
    width = height*rng.uniform(.584,.768)
    t = .011+.043*rng.random()**1.55
    angle = rng.uniform(-.246,.246)
    c,s = cos(angle),sin(angle)
    r = _FRONT+rng.uniform(.041,.166)
    lean = rng.uniform(.073,.335)
    ct,st = cos(lean),sin(lean)

    def pos(u,d,z):
        return (r+s*u+c*d,-c*u+s*d,base+z)
    def pt(u,j,v):
        return pos(u,j*ct+v*st,.002+(t-j)*st+v*ct)

    # The lower five tiers in the close view include flat piles, multiple
    # copies and empty holders. A top shelf has more room between jackets.
    mode = rng.random() if level<5 and b.lod!=2 else 1
    if mode<.025:
        t = 0
        _rest(b,pt,t,base,True)
        return
    if mode<.39:
        r = min(r,_FRONT+.069)
    if mode>=.108:
        _book(b,pt,slot,width,height,t)
        if b.lod<2:
            _rest(b,pt,t,base)
    if mode<.39:
        copies = rng.randint(1,3) if mode<.108 else rng.randint(1,2)
        # Keep the lower rear edge clear of the support. Stack against the
        # heel with enough setback that even the top copy clears the lean.
        front = 0 if mode<.108 else (t+copies*t*st)/ct+.008
        # Reserve depth for the corner swung towards the chordal back panel.
        length = min(height,_BACK-r-front-.020-(width/2+.013)*abs(s))
        lift = .002 if mode>=.108 else 0
        for i in range(copies):
            shift = rng.uniform(-.013,.013)
            start = front+rng.uniform(-.004,.006)
            def flat(u,j,v,dx=shift,d=start,z=(i+1)*t+lift):
                return pos(u+dx,d+v,z-j)
            _book(b,flat,slot,length*width/height,length,t)


def _band(b, a, c, r, back, low, high, mat, n=1, bevel=0, exposed=None):
    """Radial end cuts let the crown, cheeks and plinth meet at a true mitre."""
    from yibin_atrium import _sweep
    p = [(r+bevel,low),(back,low),(back,high),(r+bevel,high)]
    if bevel:
        p.extend(((r,high-bevel),(r,low+bevel)))
    sections = []
    for k in range(n+1):
        t = a+(c-a)*k/n
        sections.append([(d*cos(t),d*sin(t),z) for d,z in p])
    if b.lod==2 and exposed:
        # Omit contact faces behind the shelves and under the plinth.
        faces = []
        for i in range(n):
            for j in exposed:
                u,v = 4*i+j,4*i+(j+1)%4
                faces.append((u,u+4,v+4,v))
        b.mesh([v for row in sections for v in row],faces,mat)
    else:
        _sweep(b,sections,mat,False)


def _end(b, angle, side, base):
    """Narrow edge lipping and flush joint caps at each exposed return."""
    c,s = cos(angle),sin(angle)
    def pt(r,d,z):
        return (c*r-s*side*d,s*r+c*side*d,base+z)
    b.box(pt(_FRONT+.014,.001,_CROWN/2),(.036,.002,_CROWN),'lib_beech',angle)
    b.box(pt(_FRONT+.033,.0007,_CROWN/2),(.002,.0014,_CROWN),'lib_inlay',angle)
    for j in (0,4,8):
        z = _DECK+_STEP*j-_BOARD/2
        for r in (_FRONT+.072,_BACK-.067):
            b.rod(pt(r,0,z),pt(r,.001,z),.007,'yb_stacks',10)
            b.rod(pt(r,.001,z),pt(r,.0014,z),.006,'lib_bronze',10)


def _case(b, a, base, ceiling):
    c = a+_BAYS*_PITCH
    crown = base+_CROWN
    # The rear panels and recessed toe board carry right through the curve.
    _band(b,a,c,_BACK,_OUTER,base,crown,'lib_inlay',_BAYS)
    _band(b,a,c,_FRONT+.063,_BACK,base,base+_DECK-_BOARD,'yb_stacks',_BAYS,exposed=(3,))
    _band(b,a,c,_FRONT-.007,_OUTER,crown,crown+.055,'lib_beech',_BAYS,.003 if b.lod<2 else 0)
    if b.lod<2:
        if not b.lod:
            _end(b,a if a<pi/2 else c,-1 if a<pi/2 else 1,base)
        # Hide the diffuser above the sightline, lighting the face of the
        # case from the aisle. End returns close the trough against the slab.
        _band(b,a,c,12.08,12.421,ceiling-.032,ceiling,'lib_line',_BAYS)
        _band(b,a,c,12.013,12.08,ceiling-.182,ceiling,'yb_ivory',_BAYS)
        for angle in (a,c-.004):
            _band(b,angle,angle+.004,12.08,12.421,ceiling-.182,ceiling-.032,'yb_ivory')

    # The inner cheeks run uninterrupted from bottom to crown. At each
    # exposed end the double thickness stands a few mm proud of the shelves.
    for i in range(_BAYS+1):
        t = a+i*_PITCH
        end = i in (0,_BAYS)
        half = .038 if end else .012
        lo,hi = max(a,t-half/_FRONT),min(c,t+half/_FRONT)
        _band(b,lo,hi,_FRONT+(-.006 if end else .001),_BACK,
              base if end else base+_DECK,crown,'lib_beech',1,.001 if not b.lod else 0)
        if not b.lod:
            for sign in (-1,1):
                if (i==0 and sign<0) or (i==_BAYS and sign>0):
                    continue
                angle = hi if sign>0 else lo
                for j in range(1,8):
                    z = base+_DECK+j*_STEP-_BOARD
                    for r in (_FRONT+.058,_BACK-.055):
                        # Nickel shelf supports, flush with the panel sides.
                        p = (r*cos(angle),r*sin(angle),z-.0045)
                        q = (p[0]-.013*sign*sin(angle),p[1]+.013*sign*cos(angle),p[2])
                        b.rod(p,q,.0045,'silver',6)
    for level in range(9):
        z = base+_DECK+level*_STEP
        if b.lod==2:
            exposed = (0,3) if level==8 else (0,2,3)
            _band(b,a,c,_FRONT,_BACK,z-_BOARD,z,'lib_beech',_BAYS,exposed=exposed)
        elif not level:
            _band(b,a+.038/_FRONT,c-.038/_FRONT,_FRONT,_BACK,z-_BOARD,z,'lib_beech',_BAYS,.0018)
        else:
            for i in range(_BAYS):
                lo = a+i*_PITCH+(.038 if not i else .012)/_FRONT
                hi = a+(i+1)*_PITCH-(.038 if i==_BAYS-1 else .012)/_FRONT
                _band(b,lo,hi,_FRONT,_BACK,z-_BOARD,z,'lib_beech',1,.0018)


def _spread(b, start, bay, cuts, weights):
    """Distribute the spare arc between groups, including their flat copies."""
    spans = []
    for lo,hi in pairwise(cuts):
        angles = [atan2(y,x) for x,y,z in b.v[lo:hi]]
        spans.append((min(angles),max(angles)))
    left = (.038 if not bay else .012)/_FRONT
    right = (.038 if bay==_BAYS-1 else .012)/_FRONT
    free = _PITCH-left-right-sum(hi-lo for lo,hi in spans)
    if free<=0:
        raise ValueError('Exhibition books do not fit the curved shelf')
    unit = free/sum(weights)
    cursor = start+left
    # Keep the final share of the clearance against the right upright.
    for (i,j),(lo,hi),weight in zip(pairwise(cuts),spans,weights[:-1]):
        angle = cursor+weight*unit-lo
        c,s = cos(angle),sin(angle)
        b.v[i:j] = [(x*c-y*s,x*s+y*c,z) for x,y,z in b.v[i:j]]
        cursor = angle+hi


# Cover families in the original 8 x 8 atlas, classified by printed area.
# Y30 shows occasional runs of red on the lower tiers and mostly light
# stock above, with blue, ochre and green interspersed among those titles.
_RED = {2,6,9,10,11,12,13,17,28,33,36,39,50,58,61}
_BAND = {0,4,8,15,19,26,30,32,41,43,52,57,63}
_TINT = {1,3,14,21,22,23,25,35,44,45,47,51,54,62}
_PAPER = set(range(64))-_RED-_BAND-_TINT


def _contents(b, a, base, wing):
    rng = Random(1650+wing)
    # Exclude titles already exhibited in the preceding bay. Different
    # wings have independent sequences, and flat copies keep their cover.
    titles = Random(710+wing)
    layout = Random(1605+wing)
    previous = set()
    styles = [set() for _ in range(8)]
    for i in range(_BAYS):
        deck = [slot for slot in range(64) if slot not in previous]
        titles.shuffle(deck)
        previous.clear()
        # Subtle runs of related jackets carry across more than one tier.
        # Keep their random stream independent of the cut sizes and rests.
        family_bias = layout.choice((_RED,_TINT,_PAPER,_BAND))
        rows = []
        for level in range(8):
            if b.lod==2:
                count = 2 if rng.random()<.32 else 1
            else:
                count = 3 if rng.random()<(.57 if level<6 else .37) else 2
            # The eleven layouts in tools/library_print.py recur less
            # conspicuously if adjacent cells do not use the same design.
            nearby = styles[level] | (styles[level-1] if level else set())
            styles[level] = set()
            cuts = [len(b.v)]
            gaps = []
            weights = (37,19,15,29) if level<3 else (9.4,11.6,30,49)
            for _ in range(count):
                gaps.append(rng.uniform(.48,1.52)**2)
                family = titles.choices((_RED,_BAND,_TINT,_PAPER),weights)[0]
                if b.lod<2 and layout.random()<.39:
                    family = family_bias
                slot = min(deck,key=lambda s: (s%11 in nearby,s not in family))
                deck.remove(slot)
                styles[level].add(slot%11)
                nearby.add(slot%11)
                previous.add(slot)
                _group(b,base+_DECK+level*_STEP,slot,rng,level)
                cuts.append(len(b.v))
            gaps.append(titles.uniform(.48,1.52)**2)
            rows.append((cuts,gaps))
        if b.lod<2:
            # Break the regular pairs on the upper tiers. Shift the entire
            # book and stand before fitting either row to the curved case.
            for (low,gaps),(high,spaces) in pairwise(rows[5:]):
                if len(low)==len(high)==3 and layout.random()<.56:
                    start = low.pop(-2)
                    stop = low[-1]
                    b.v[start:stop] = [(x,y,z+_STEP) for x,y,z in b.v[start:stop]]
                    high.insert(0,start)
                    low[-1] = start
                    spaces.insert(0,gaps.pop(-2))
        for cuts,gaps in rows:
            _spread(b,a+i*_PITCH,i,cuts,gaps)


def _portal(b, base):
    """Stone reveals join the radially cut cheek panels around a recessed door."""
    a = radians(85)
    head = 2.463
    top = _CROWN+.055
    front,back = (_FRONT-.006)*sin(a),_OUTER*sin(a)
    edge,outer = (_FRONT-.006)*cos(a),_OUTER*cos(a)
    jamb = .691
    courses = (0,head,top) if b.lod==2 else (0,.128,.91,1.703,head,top)
    for lo,hi in pairwise(courses):
        for sign in (-1,1):
            inner = jamb if lo<head else 0
            plan = [(sign*inner,front),(sign*edge,front),(sign*outer,back),(sign*inner,back)]
            if sign<0:
                plan.reverse()
            b.mesh([(x,y,base+z) for z in (lo,hi-.002) for x,y in plan],
                   [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],'yb_strata')
    if b.lod<2:
        # Dark bedding behind the 2 mm horizontal reveals.
        for z in courses[1:-1]:
            for s in (-1,1):
                b.box((s*.926,front+.143,base+z-.001),(.462,.274,.002),'yb_shadow')
    for s in (-1,1):
        b.box((s*(jamb-.033),13.457,base+1.201),(.066,.334,2.402),'lib_inlay')
    b.box((0,13.457,base+2.432),(2*jamb,.334,.06),'lib_inlay')
    b.box((0,13.4,base+1.204),(1.239,.053,2.383),'lib_maple')
    if b.lod==2:
        b.box((.497,13.334,base+1.068),(.159,.079,.039),'silver')
    else:
        for s in (-1,1):
            b.box((s*.613,13.438,base+1.201),(.024,.022,2.402),'yb_stacks')
        for z in (1.062,.984):
            b.rod((.558,13.374,base+z),(.558,13.365,base+z),.029,'silver',14)
        b.rod((.558,13.365,base+1.062),(.558,13.302,base+1.062),.012,'silver',10)
        b.box((.495,13.302,base+1.062),(.146,.025,.021),'silver')


def exhibition(b, z, ceiling):
    """Two runs of outward-facing books, joined at the centre of the gallery."""
    _jacket(b)
    for wing,a in enumerate((radians(20),radians(95))):
        _case(b,a,z,ceiling)
        _contents(b,a,z,wing)
    _portal(b,z)


def row(b,x,y,base,seed):
    """Opposing groups of closely packed spines on a common paper core."""
    _jacket(b)
    rng = Random(seed)
    for sign in (-1,1):
        # Keep the five runs inside the two steel uprights. Some have been
        # pushed up to an end stop and some still have room for returns.
        stops = [-2.57]+[1.028*(i-1.5)+rng.uniform(-.09,.09) for i in range(4)]+[2.57]
        for lo,hi in pairwise(stops):
            length = (hi-lo)*rng.uniform(.71,.983)
            center = x+lo+.5*length+(hi-lo-length)*rng.uniform(.05,.95)
            size = rng.uniform(.216,.301)
            count = round(length/rng.uniform(.023,.04))
            b.box((center,y+.129*sign,base+(size-.026)*.5),
                  (length,.226,size-.026),'lib_textblock')
            # Physically different bindings, with occasional consecutive
            # copies of a title. Normalise the widths to the available run.
            copies = []
            for i in range(count):
                if not i or rng.random()>.23:
                    binding = (rng.uniform(.62,1.48),size+rng.uniform(-.025,.024),
                               rng.randrange(64))
                copies.append(binding)
            unit = length/sum(w for w,h,slot in copies)
            cursor = center+.5*length*sign
            for i,(w,h,slot) in enumerate(copies):
                left = cursor
                right = cursor-w*unit*sign
                cursor = right
                top = base+h
                near = y+sign*rng.uniform(.246,.269)
                far = y+sign*.019
                p = [(left,near,base),(right,near,base),(right,near,top),(left,near,top)]
                _quad(b,p,slot,True)
                b.face([p[3],p[2],(right,far,top),(left,far,top)],'lib_textblock')
                if i==0 or not b.lod:
                    b.face([(left,far,base),p[0],p[3],(left,far,top)],'yb_stacks')
                if i==count-1:
                    b.face([p[1],(right,far,base),(right,far,top),p[2]],'yb_stacks')

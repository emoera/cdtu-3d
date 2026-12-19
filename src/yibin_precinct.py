"""Background academic blocks, in the same AEQD metres as the Yibin site.

The numbered footprints are OSM geometry. Roof forms and yard connections
are interpretations for distant views. No imagery is mapped onto the mesh.
"""
from math import atan2, cos, hypot, pi, sin, tau
from random import Random

# Yibin University, Lingang. Dark gabled roofs alternate with lower pale links.
GABLES = {1280201968, 1280201969, 1280201970, 1280201976, 1280201978, 1280201980}
LOW = {1280201971, 1280201972, 1280201977, 1280201979}
COURTS = {1280201957, 1280201958, 1280201959, 1280201981}
DORMS = {1280201961, 1280201962, 1280201963, 1280201964, 1280201965,
         1280204326, 1280204327, 1280204328}
RESEARCH = {-1, -2, -4, -5, -6, -9, -10, -11}
CDUT_LIBRARY = 1204450925
CDUT_CORE = {
    1204439349, 1204440118, 1204440794, 1204450919, 1204450920,
    1204450921, 1204450922, 1204450923, 1204450925, 1204450926,
    1204450927, 1204664877, 1230333629, 1230333636, 1231076668,
    1238815339, 1280192432, 1280192433, 1280192434,
}

# Keep non-terrain finishes in a separate namespace. Variations represent
# oxide, dust, different panes and how much light comes through each room.
def palette(b):
    for key, hex_ in {
        'basalt':'#4c4b49', 'warm':'#998d7e', 'screed':'#958f81', 'flashing':'#696966',
        'render':'#e2ddd1', 'tile':'#2e3540', 'moss':'#787961', 'dark':'#2a3032',
        'oak':'#756352', 'rib':'#eeebe2', 'soil':'#545444', 'parquet':'#c0b398',
        'grass':'#586939', 'hedge':'#404e29', 'rill':'#344842', 'bank':'#546441',
        # CDUT Art-Deco / Republican cream-white stone + deep navy window bays (Y73)
        'cdut_stone':'#ecebe6', 'cdut_trim':'#f4f3ee', 'cdut_navy':'#26323e',
        # SWU Research Institute New-Chinese / Republican academy (Y72)
        'swu_stone':'#ecebe6', 'swu_coffee':'#4b3e38', 'swu_roof':'#3a3533',
    }.items():
        b.define('precinct_'+key,hex_,.24 if key=='cdut_navy' else .79,.28 if key=='cdut_navy' else 0.0)
    for i,hex_ in enumerate(('#243036','#394342','#555c58','#303a3c','#72756c')):
        b.define('precinct_pane'+str(i),hex_,.23,.32)


def floors(ident,default):
    if ident in GABLES:return 5
    if ident in LOW:return 2
    if ident in DORMS:return 6
    if ident==1280201960:return 2
    if ident in COURTS:return 5
    if ident==CDUT_LIBRARY:return 6
    return {-1:6,-2:5,-4:3,-5:4,-6:4,-9:4,-10:6,-11:5}.get(ident,default)


def _local(x,y,angle):
    c,s=cos(angle),sin(angle)
    return lambda u,v,z:(x+c*u-s*v,y+s*u+c*v,z)


def _inside(g,xy):
    """Even-odd rule for rooftop plant on irregular or stepped footprints."""
    x,y=xy[:2]
    hits=0
    for (u,v),(s,t) in zip(g,g[1:]+g[:1]):
        if (v>y)!=(t>y) and x<u+(y-v)*(s-u)/(t-v):
            hits+=1
    return hits%2


def _pitched(b,xy,a,length,width,z,material,rise):
    p=_local(*xy,a)
    l=length*.5+.43
    d=width*.5+.73
    for half in (-1,1):
        b.face([p(-l,0,z+rise),p(l,0,z+rise),p(l,half*d,z),p(-l,half*d,z)][::half],material)
        b.face([p(l*half,-d,z),p(l*half,d,z),p(l*half,0,z+rise)][::half],'precinct_warm')
        b.box(p(0,half*(d-.11),z-.14),(2*l,.29,.35),'precinct_basalt',a)
    if b.lod!=2:
        b.box(p(0,0,z+rise),(2*l+.34,.28,.23),'precinct_basalt',a)


def _side(b,xy,a,l,z,h,n,wall,rng,style,door,link=False):
    p=_local(*xy,a)
    def box(u,v,w,X,Y,Z,material):
        b.box(p(u,v,w),(X,Y,Z),material,a)
    lo=z+4.2 if link else z
    if l<3.4:return
    # The gable ends are predominantly masonry, with a glazed stair slit.
    if style=='end':
        box(0,-.11,(h+lo)*.5,2.15,.32,h-lo-.52,'precinct_pane0')
        if b.lod<2:
            for s in (-1,1):
                box(s*2.05,-.26,(h+lo)*.5,.56,.84,h-lo,'precinct_warm')
        return
    if style=='shed':
        box(0,-.05,lo+2.6,l*.74,.19,1.37,'precinct_pane3')
        return
    pitch={'dorm':3.42,'glazed':5.21,'brick':4.16}.get(style,4.87)
    count=max(1,round((l-1.04)/pitch))
    dx=(l-1.04)/count
    height={'dorm':1.93,'glazed':2.88,'brick':2.44}.get(style,2.17)
    panels={'dorm':.70,'glazed':.96,'brick':.61}.get(style,.79)
    # Use complete masonry walls with inset-tone glazing, separate bays and
    # a projecting sill or balcony on the longer faces. Geometry cost stays
    # bounded even for the 1.4 km blocks.
    for j in range(1 if link else 0,n):
        t=z+j*3.68
        for i in range(count):
            u=dx*(i-(count-1)/2)
            material='precinct_pane'+str(rng.choice((0,1,1,2,3,3,3,4)))
            x0,x1=u-dx*panels*.5,u+dx*panels*.5
            v=-.046
            b.face([p(x0,v,t+1.96-height/2),p(x1,v,t+1.96-height/2),
                    p(x1,v,t+1.96+height/2),p(x0,v,t+1.96+height/2)],material)
        if b.lod!=2 and l>13 and (style in ('glazed','dorm') or j==n-1):
            balcony=style=='dorm'
            box(0,-.42 if balcony else -.13,t+.62 if balcony else t+3.36,
                l-.53,1.24 if balcony else .62,.53 if balcony else .24,
                'precinct_render' if balcony else 'precinct_rib')
    if l>12 and b.lod!=2:
        if style in ('dorm','glazed','brick'):
            for k in range(1,count,2 if style!='glazed' else 3):
                box((k-count/2)*dx,-.25,(lo+h)*.5,.42,.81,h-lo,
                    'precinct_warm' if style=='brick' else wall)
        if count>7 and style!='dorm':
            offset=(round(.28*count)-count/2)*dx
            box(offset,-.34,(lo+h)*.5,2.28,.93,h-lo-.19,'precinct_pane0')
            box(offset+1.31,-.41,(lo+h)*.5,.51,1.25,h-lo+.21,wall)
    if door and l>9 and not link:
        w=min(8.23,l*.45)
        box(0,-.45,z+1.68,w,1.,3.47,'precinct_pane0')
        box(0,-1.55,z+3.54,w+1.18,3.84,.42,'precinct_flashing')
        box(0,-2.08,z-.06,w+1.16,4.3,.23,'precinct_screed')
        if b.lod!=2:
            for s in (-1,1):box(s*w*.46,-2.69,z+1.67,.34,.34,3.34,wall)


def _roof_plant(b,g,xy,a,l,h,rng,wall,mech):
    """Distributed stair heads, paired condensers and shrouded intake."""
    p=_local(*xy,a)
    def fits(u,v,x,y):
        return all(_inside(g,p(u+sx*x,v+sy*y,0)) for sx in (-1,1) for sy in (-1,1))
    u0=l*rng.choice((-.24,-.14,.18,.26))
    if fits(u0,5.1,4,3.6):
        b.box(p(u0,5.1,h+1.62),(6.75,5.2,3.24),wall,a)
        b.box(p(u0,5.1,h+3.31),(7.15,5.55,.19),'precinct_flashing',a)
        b.box(p(u0,2.43,h+1.4),(3.96,.24,1.93),'precinct_pane2',a)
    for j in range(1 if b.lod==2 else (3 if mech else 1)):
        x=-u0+1.6*j
        y=5.7+6.25*j
        if not fits(x,y,5.4,2.65):continue
        b.box(p(x,y,h+.15),(10.6,5.18,.29),'precinct_flashing',a)
        if b.lod==2:continue
        if mech and j==1:
            b.box(p(x,y,h+.48),(9.87,4.46,.58),'precinct_pane0',a)
            for k in range(-2,3):
                b.box(p(x+1.87*k,y,h+.81),(.19,4.52,.12),'precinct_rib',a)
        else:
            for k in range(-1,2):
                z=rng.uniform(1.1,1.93)
                b.box(p(x+3.12*k,y,h+.21+z*.5),(2.72,3.5,z),'precinct_rib',a)
                b.cylinder(p(x+3.12*k,y,h+.23+z),.91,.17,'precinct_dark',8)
            b.box(p(x,y+2.07,h+.63),(9.48,.51,.72),'precinct_screed',a)


def _compound(b,g,base,bottom,h,n,wall,rng):
    # The mapped perimeter encloses an open court. Four independent wings
    # follow the existing corners. The actual width of the wings is unknown.
    x,y=(sum(c)/4 for c in zip(*g))
    inner=[(x+(u-x)*.466,y+(v-y)*.466) for u,v in g]
    for i in range(4):
        a,c=g[i],g[(i+1)%4]
        e,f=inner[(i+1)%4],inner[i]
        angle=atan2(c[1]-a[1],c[0]-a[0])
        l=hypot(c[0]-a[0],c[1]-a[1])
        for q,r in ((a,c),(e,f)):
            b.face([(*q,bottom),(*r,bottom),(*r,h),(*q,h)],wall)
            _side(b,((q[0]+r[0])/2,(q[1]+r[1])/2),atan2(r[1]-q[1],r[0]-q[0]),
                  hypot(r[0]-q[0],r[1]-q[1]),base,h,n,wall,rng,'brick',i==0)
        b.face([(*v,h) for v in (a,c,e,f)],'precinct_screed')
        if i%2==0:
            ctr=tuple(sum(v)/4 for v in zip(a,c,e,f))
            _pitched(b,ctr,angle,l*.75,hypot(*[q-r for q,r in zip(a,f)])*.72,h+.03,'precinct_tile',3.05)


def _hip_box(b, g, z, mat_roof, mat_trim, rise=3.1):
    """Build a crisp four-sided hipped roof over a rectangular/polygonal footprint (SWU Y72)."""
    if b.lod == 2:
        return
    cx = sum(q[0] for q in g) / len(g)
    cy = sum(q[1] for q in g) / len(g)
    n = len(g)
    # Outward eave overhang + inward ridge inset scaled to footprint
    eave = [(cx + (x - cx) * 1.045, cy + (y - cy) * 1.045) for x, y in g]
    ridge = [(cx + (x - cx) * 0.52, cy + (y - cy) * 0.52) for x, y in g]
    top = z + rise
    for i in range(n):
        j = (i + 1) % n
        b.face([(*g[i], z), (*g[j], z), (*eave[j], z), (*eave[i], z)], mat_trim)
        b.face([(*eave[i], z), (*eave[j], z), (*eave[j], z + 0.28), (*eave[i], z + 0.28)], mat_trim)
        b.face([(*eave[i], z + 0.28), (*eave[j], z + 0.28), (*ridge[j], top), (*ridge[i], top)], mat_roof)
    b.face([(*pt, top) for pt in ridge], mat_roof)


def academic(b,ident,kind,g,roof,base,bottom,h,n):
    """Build a counter-clockwise surrounding block in world coordinates."""
    rng=Random(3278+ident)
    wall=rng.choice(('precinct_render','yo_chalk','yo_taupe','precinct_warm'))
    if ident in DORMS or ident in GABLES or ident in COURTS:wall='precinct_render'
    if ident in COURTS:
        _compound(b,g,base,bottom,h,n,wall,rng)
        return
    pairs=list(zip(g,g[1:]+g[:1]))
    lengths=[hypot(q[0]-s[0],q[1]-s[1]) for q,s in pairs]
    longest=max(lengths)
    primary=lengths.index(longest)
    gable=ident in GABLES or ident==1280201960
    dorm=kind=='dormitory' or ident in DORMS
    research=ident in RESEARCH
    cdut_b=ident in CDUT_CORE
    library=ident==CDUT_LIBRARY
    style=('dorm' if dorm else 'shed' if ident==1280201960 else 'glazed' if (kind=='link' or library)
           else 'brick' if ident in GABLES else rng.choice(('glazed','brick','stone')))
    if research:
        wall='precinct_swu_stone'
    elif cdut_b:
        wall='precinct_cdut_stone'
    top=rng.choice(('precinct_screed','precinct_flashing','precinct_moss','precinct_warm'))
    if ident in DORMS or ident in LOW or library or cdut_b:top='precinct_screed'
    if research:top='precinct_swu_roof'
    for tri in roof:
        b.face([(x,y,h) for x,y in tri],top)
        if kind=='link':b.face([(x,y,bottom) for x,y in reversed(tri)],'precinct_basalt')
    for i,((x,y),(u,v)) in enumerate(pairs):
        b.face([(x,y,bottom),(u,v,bottom),(u,v,h),(x,y,h)],wall)
        l=lengths[i]
        if l<1.:continue
        a=atan2(v-y,u-x)
        xy=((x+u)/2,(y+v)/2)
        end=l<longest*.59 and (gable or dorm)
        if research and b.lod!=2 and l>4.5:
            # SWU Y72 New-Chinese/Republican academy: cream-white stone + paired dark coffee-brown vertical mullions & top attic frieze
            p=_local(*xy,a)
            nb=max(2,round((l-1.4)/4.8))
            dx=(l-1.4)/nb
            for k in range(nb):
                u0=-l*.5+0.7+(k+.5)*dx
                # Dark coffee-brown vertical window-spandrel column framing paired bays
                b.box(p(u0,-.08,(base+h)*.5),(dx*.66,.14,h-base-.9),'precinct_swu_coffee',a)
                for fl in range(n):
                    zf=base+fl*3.68
                    b.face([p(u0-dx*.26,-.16,zf+.75),p(u0+dx*.26,-.16,zf+.75),
                            p(u0+dx*.26,-.16,zf+2.85),p(u0-dx*.26,-.16,zf+2.85)],'precinct_pane0')
            # Continuous dark coffee-brown top attic frieze beneath overhanging hipped eave
            b.box(p(0,-.12,h-.55),(l+.2,.28,1.05),'precinct_swu_coffee',a)
            # Protruding 2-storey cream-white classical stone portico (综合楼) on primary front of main blocks
            if ident in (-1,-2) and i==primary and l>18.:
                pw=min(16.5,l*.32)
                b.box(p(0,-2.6,base+7.3),(pw+1.2,5.4,.62),'precinct_swu_stone',a)
                b.box(p(0,-2.6,base+7.85),(pw+1.8,5.9,.38),'precinct_swu_coffee',a)
                b.box(p(0,-3.2,base+.22),(pw+1.8,6.6,.44),'precinct_screed',a)
                for s in (-1.0,-0.34,0.34,1.0):
                    b.box(p(s*pw*.44,-4.7,base+3.65),(.68,.68,7.3),'precinct_swu_stone',a)
            continue
        if cdut_b and b.lod!=2 and l>4.5:
            # CDUT Y73 Art-Deco / Republican cream-white stone + deep dark-navy vertical window bays + stepped stone pilasters
            p=_local(*xy,a)
            nb=max(2,round((l-1.6)/4.4))
            dx=(l-1.6)/nb
            for k in range(nb):
                u0=-l*.5+0.8+(k+.5)*dx
                b.face([p(u0-dx*.30,-.06,base+1.1),p(u0+dx*.30,-.06,base+1.1),
                        p(u0+dx*.30,-.06,h-1.2),p(u0-dx*.30,-.06,h-1.2)],'precinct_cdut_navy')
                # Horizontal stone floor spandrels inside dark-navy bay
                for fl in range(1,n):
                    zf=base+fl*3.68
                    b.box(p(u0,-.10,zf),(dx*.64,.16,.46),'precinct_cdut_stone',a)
            # Rhythmic vertical Art-Deco cream-white stone pilasters & stepped top cornice
            for k in range(nb+1):
                up=-l*.5+0.8+k*dx
                b.box(p(up,-.16,(base+h)*.5),(.48,.34,h-base+.3),'precinct_cdut_trim',a)
            b.box(p(0,-.26,h+.12),(l+.6,.58,.68),'precinct_cdut_trim',a)
            b.box(p(0,-.18,base+.65),(l+.3,.36,1.3),'precinct_screed',a)
            if library and i==primary:
                # Grand Art-Deco stepped entrance portico on CDUT Library/Admin (1204450925)
                pw=min(22.,l*.36)
                b.box(p(0,-2.8,base+7.6),(pw+1.6,5.8,.78),'precinct_cdut_trim',a)
                for s in (-1.0,-0.5,0.5,1.0):
                    b.box(p(s*pw*.44,-5.0,base+3.8),(.78,.78,7.6),'precinct_cdut_stone',a)
            continue
        _side(b,xy,a,l,base,h,n,wall,rng,'end' if end else style,
              i==primary or (l>.87*longest and not end),kind=='link')
        if not gable:
            b.box((*xy,h+.36),(l,.39,.73),wall,a)
            if i==primary and l>19 and kind!='link':
                _roof_plant(b,g,xy,a,l,h,rng,wall,not dorm and ident not in LOW)
        if i==primary and gable:
            p=_local(*xy,a)
            # Some OSM outlines have a split edge and a slight taper.
            width=max((s-x)*-sin(a)+(t-y)*cos(a) for s,t in g)
            steel=ident==1280201960
            _pitched(b,p(0,width/2,0)[:2],a,l,width,h,'yo_paint' if steel else 'precinct_tile',
                     1.05 if steel else 3.19)
    # Rooftop landmark crowns for SWU (hipped brown-charcoal tiled roofs) & CDUT Library (4-tier Art-Deco clock/bell tower)
    if research:
        _hip_box(b, g, h, 'precinct_swu_roof', 'precinct_swu_stone', rise=3.2)
    elif library:
        # CDUT Y73 unmistakable 4-tier stepped pure-white stone Art-Deco central clock/bell tower + central dark slit + spire!
        cx, cy = sum(q[0] for q in g) / len(g), sum(q[1] for q in g) / len(g)
        (x0, y0), (x1, y1) = pairs[primary]
        ang = atan2(y1 - y0, x1 - x0)
        z_t = h
        tiers = ((16.0, 16.0, 7.8), (12.4, 12.4, 7.2), (9.0, 9.0, 6.8), (5.8, 5.8, 5.2))
        for tw, td, th in tiers:
            b.box((cx, cy, z_t + th * 0.5), (tw, td, th), 'precinct_cdut_stone', ang)
            b.box((cx, cy, z_t + th + 0.22), (tw + 0.9, td + 0.9, 0.44), 'precinct_cdut_trim', ang)
            if b.lod != 2:
                # Central dark-navy vertical glazed slit on all 4 sides of each tier
                b.box((cx, cy, z_t + th * 0.5), (tw + 0.16, tw * 0.22, th * 0.86), 'precinct_cdut_navy', ang)
                b.box((cx, cy, z_t + th * 0.5), (tw * 0.22, td + 0.16, th * 0.86), 'precinct_cdut_navy', ang)
            z_t += th + 0.44
        # Slender brushed-steel rooftop spire needle
        b.cylinder((cx, cy, z_t + 4.8), 0.32, 9.6, 'yo_alloy', 6, 0.04)
    elif cdut_b and b.lod != 2:
        for i, ((x, y), (u, v)) in enumerate(pairs):
            l = lengths[i]
            if l < 1.0:
                continue
            b.box(((x + u) * 0.5, (y + v) * 0.5, h + 0.55), (l, 0.44, 1.1), 'precinct_cdut_stone', atan2(v - y, u - x))


# Estimated academic paths. The endpoints meet the existing local streets
# (e.g. 1231080159, 1231080160 and 1333849178), not the CDTU gate approach.
LINKS = (
    # Lingang residential courts
    ((-848,-781),(-891,-739),(-920,-708),(-923,-695),(-888,-661),(-862,-660),(-832,-678),(-788,-651),(-771,-643),(-738,-614),(-728,-605),(-707,-576),(-688,-584),(-664,-609)),
    ((-848,-781),(-817,-775),(-757,-755),(-732,-748),(-664,-777)),
    ((-800,-767),(-775,-741),(-760,-726)),
    ((-757,-755),(-714,-710),(-672,-668)),
    ((-672,-668),(-638,-704),(-598,-721)),
    # Service drive around the radiating blocks
    ((-611,-723),(-575,-724),(-543,-726),(-505,-735),(-460,-759),(-435,-800),
     (-426,-838),(-431,-875),(-436,-920),(-421,-946),(-391,-975)),
    ((-668,-781),(-677,-812),(-683,-847),(-680,-876),(-670,-913),
     (-648,-952),(-612,-977),(-559,-983),(-516,-981),(-478,-976),(-447,-969),(-423,-978)),
    # SWU research courtyards and buildings beyond the cross street
    ((511,-42),(504,-35),(514,-9),(534,37),(557,60),(584,63),(632,45),(686,19),
     (709,-6),(746,-27),(758,-44),(743,-95),(748,-119),(738,-135),(681,-118),(643,-117),
     (588,-97),(565,-102),(519,-90),(511,-69),(511,-42)),
    ((571,55),(595,34),(623,22),(660,9),(700,-8)),
    ((591,34),(603,21),(586,-34),(574,-68),(586,-96)),
    ((679,-119),(661,-116),(649,-144)),
    ((619,100),(630,139),(680,126),(714,131),(728,166),(754,221),
     (709,237),(616,276),(601,269),(575,197),(580,172),(630,139)),
    ((602,257),(594,230),(602,207),(649,189),(688,181),(728,166)),
    ((680,126),(694,163),(688,181)),
    ((632,45),(643,75)),
)
STREAM=((-805,-791),(-773,-780),(-753,-779),(-732,-785),
        (-712,-793),(-698,-810),(-696,-825),(-697,-875),(-692,-911),
        (-673,-951),(-637,-982),(-589,-1007),(-553,-1011),(-496,-1014),
        (-465,-1015),(-415,-1050),(-395,-1063))


def _strip(b,path,width,z,mat,grade):
    """Joined mitres for ribbons following the longitudinal street grade."""
    dirs=[atan2(t-y,s-x) for (x,y),(s,t) in zip(path,path[1:])]
    old=None
    for i,(x,y) in enumerate(path):
        c=dirs[max(0,i-1)]
        a=dirs[min(i,len(dirs)-1)]
        mid=atan2(sin(c)+sin(a),cos(c)+cos(a))
        p=_local(x,y,mid)
        span=width*.5/max(.67,cos(c-mid))
        new=[]
        for offset in (-span,span):
            tx,ty,_=p(0,offset,0)
            new.append((tx,ty,grade(ty)+z))
        if old:b.face([old[0],new[0],new[1],old[1]],mat)
        old=new


def _garden(b,grade):
    # Surrounding arcades and lawn. Keep the radial court open to the sky.
    cx,cy=-556,-862
    def p(i,r,h):
        angle=i*tau/72
        x,y=cx+cos(angle)*r,cy+sin(angle)*r
        return x,y,grade(y)+h
    for i in range(72):
        b.face([p(i,0,.034),p(i,32,.034),p(i+1,32,.034)],'precinct_grass')
        for r,s,z,m in ((32,42,.051,'precinct_screed'),(42,52.52,.054,'precinct_parquet'),
                        (41,51.2,7.62,'precinct_screed')):
            b.face([p(i,r,z),p(i,s,z),p(i+1,s,z),p(i+1,r,z)],m)
        if i%3!=2 and b.lod!=2:
            b.face([p(i,49,.05),p(i+1,49,.05),p(i+1,49,7.41),p(i,49,7.41)],'precinct_pane1')
        for r,s in ((51.2,1),(41,-1)):
            b.face([p(i,r,7.03),p(i+1,r,7.03),p(i+1,r,7.62),p(i,r,7.62)][::s],
                   'precinct_render')
            if i%2==0:
                b.box(p(i,r-s*.35,3.54),(.78,.78,7.1),'precinct_render',i*tau/72)
    # Broad apron, narrowing to the ends of each wing. The main plaza
    # opens to the southeast. Constrain the paths to the yard's elevation.
    for i in (6,13,20,27,34,40,49,57,70):
        a,c=p(i,47,0),p(i,70,0)
        _strip(b,[a[:2],c[:2]],14,.064,'precinct_screed',grade)
    _strip(b,[(-510,-894),(-489,-919),(-442,-955),(-399,-998),(-379,-1018)],
           33,.053,'precinct_screed',grade)
    for side in (-1,1):
        path=[(x+side*9,y+side*9) for x,y in ((-505,-900),(-483,-919),(-433,-963),(-394,-1005))]
        _strip(b,path,3.42,.062,'precinct_hedge',grade)
    _strip(b,[(-667,-876),(-692,-888),(-712,-901),(-741,-923)],6.,.117,'precinct_screed',grade)
    _strip(b,[(-505,-976),(-513,-1009),(-530,-1029),(-564,-1042)],5.,.108,'precinct_parquet',grade)


PARKING=(
    (549,45,-.359,12),(656,131,-.359,9),(643,201,-.359,12),
    (-568,-722,-.18,11),(-744,-750,.41,9),(-514,-729,-.28,8),
)


def _parking(b,grade):
    # Recessed surface parking, away from the moving-car paths.
    rng=Random(1237724624)
    for x,y,a,count in PARKING:
        p=_local(x,y,a)
        def pt(u,v,h):
            s,t,_=p(u,v,0)
            return s,t,h+grade(t)
        span=count*1.41
        b.face([pt(-span,-3,.13),pt(span,-3,.13),pt(span,3,.13),pt(-span,3,.13)],'precinct_basalt')
        for i in range(count):
            u=i*2.82-span
            b.face([pt(u,-2.81,.145),pt(u+.14,-2.81,.145),
                    pt(u+.14,2.81,.145),pt(u,2.81,.145)],'yo_chalk')
            if rng.random()<.36:continue
            t=u+1.39+rng.uniform(-.22,.22)
            v=rng.uniform(-.36,.36)
            mat=rng.choice(('precinct_pane0','yo_chalk','yo_cloud','yo_slate','precinct_dark'))
            angle=a+rng.uniform(-.074,.074)
            b.box(pt(t,v,.75),(1.81,4.53,.91),mat,angle)
            b.box(pt(t,v,1.36),(1.67,2.79,.53),'precinct_dark',angle)
            b.box(pt(t,v,1.64),(1.58,2.17,.107),mat,angle)


def _too_close(x,y,track,r):
    for (ax,ay),(bx,by) in zip(track,track[1:]):
        u,v=bx-ax,by-ay
        t=max(0,min(1,((x-ax)*u+(y-ay)*v)/(u*u+v*v)))
        if (x-ax-u*t)**2+(y-ay-v*t)**2<r*r:return True
    return False


def _paved(x,y):
    if any(_too_close(x,y,path,5.65) for path in LINKS):return True
    if _too_close(x,y,STREAM,11.25):return True
    if _too_close(x,y,[(-510,-894),(-489,-919),(-442,-955),(-399,-998),(-379,-1018)],19):return True
    if _too_close(x,y,[(-667,-876),(-692,-888),(-712,-901),(-741,-923)],4):return True
    if _too_close(x,y,[(-505,-976),(-513,-1009),(-530,-1029),(-564,-1042)],4):return True
    return any(hypot(x-p,y-q)<n*1.41+3 for p,q,a,n in PARKING)


def yards(b,grade,exclude):
    """Return additional street tree anchors, reusing existing linked meshes."""
    trees=[]
    rng=Random(849081798)
    _strip(b,STREAM,21,-.071,'precinct_bank',grade)
    _strip(b,STREAM,11.5,-.029,'fringe_channel',grade)
    for i,path in enumerate(LINKS):
        _strip(b,path,9.35,.014+.001*i,'precinct_screed',grade)
        _strip(b,path,6.14,.031+.001*i,'precinct_basalt',grade)
    _garden(b,grade)
    # Central plaza terrace & water mirror for SWU Yibin Research Institute.
    if b.lod!=2:
        px,py=616.,-48.
        pz=grade(py)
        b.box((px,py,pz+.11),(28.,22.,.22),'precinct_screed',-.36)
        b.box((px,py,pz+.24),(14.,8.,.18),'precinct_warm',-.36)
        b.box((px,py,pz+.30),(12.4,6.4,.12),'precinct_rill',-.36)
        b.box((px,py,pz+2.2),(1.1,1.1,3.9),'yo_alloy',-.36)
    if b.lod==2:return trees
    _parking(b,grade)
    for track in (*LINKS,STREAM):
        for (x,y),(u,v) in zip(track,track[1:]):
            l=hypot(u-x,v-y)
            p=_local(x,y,atan2(v-y,u-x))
            for sign in (-1,1):
                for j in range(round(l/8.3)):
                    if rng.random()<.61:continue
                    s=(j+rng.uniform(.32,.78))*8.3
                    tx,ty,_=p(s,sign*rng.uniform(12,17) if track is STREAM else sign*rng.uniform(6.1,8.7),0)
                    if exclude(tx,ty) or any((tx-a)**2+(ty-c)**2<31 for a,c in trees):continue
                    if not _paved(tx,ty):
                        trees.append((tx,ty))
    return trees

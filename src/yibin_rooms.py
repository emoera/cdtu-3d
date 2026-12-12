"""Measured-in-metres facade zones for the two teaching blocks at Yibin.

Furniture, trim and services are explicit modelling assumptions. The envelope,
floor elevations, passage and open courts belong to yibin_facades. Nothing
here depends on the camera, screen coordinates or the rendering engine.
"""
from random import Random

# The five glazing grades are thin panes. lookdev applies their view-dependent
# reflection/throughput. LOD2 uses the sealed solid web representation instead.
_TINTS = ('#8aa8af','#73969f','#62838e','#486978','#365766')
_FINISH = {
    'paint':'#b1aea3', 'chalk':'#51675d', 'chalk_rim':'#7c877e',
    'ceiling':'#dfdbcf', 'tile':'#aaa69c', 'timber':'#ae8361',
    'chair':'#656e73', 'pinboard':'#757064', 'base':'#615e58',
    'shade0':'#a4adac', 'shade1':'#b6ae9f', 'shade2':'#9babae',
    'shade3':'#d3caba', 'gasket':'#2d363a', 'panel0':'#d9d6cf',
    'panel1':'#d2d0c9', 'panel2':'#c9c8c1', 'guide':'#466467',
    'course':'#817f73', 'flash':'#a0a19c', 'cornice':'#dad7cf',
    'grout':'#99968c','filter':'#656962','lead':'#484d4c',
    'membrane0':'#898984','membrane1':'#898883','membrane2':'#97958d',
    'membrane3':'#868780','membrane4':'#93928d','patch':'#696963',
}


def palette(b):
    # Individual LED diffusers are visible even under high exterior contrast.
    # They remain actual sources, with a limited flux to avoid blown windows.
    for i,colour in enumerate(((.96,.886,.781,1.),(.775,.869,.97,1.))):
        m = b.define('room_led'+str(i),'#e7e7e4',.42,0.)
        if hasattr(m,'node_tree') and m.node_tree is not None:
            p = next((p for p in m.node_tree.nodes if p.type=='BSDF_PRINCIPLED'),None)
            if p:
                p.inputs['Emission Color'].default_value = colour
                p.inputs['Emission Strength'].default_value = 2.54
    for i,c in enumerate(_TINTS):
        b.define('glass_room'+str(i),c,.155,.18)
    for name,c in _FINISH.items():
        metal = .37 if name in ('flash','guide','grout') else 0.
        b.define('room_'+name,c,.528 if metal else .752,metal)


def glass(u):
    return 'glass_room'+str(max(0,min(4,int(u))))


def _drape(f,x,dep,z,w,h,rng,mat):
    """One pleated curtain. The hem is never coincident with the sill."""
    n = max(4,round(w/(.087 if f.lod==0 else .149)))
    folds = []
    for j in range(n+1):
        s = j/n-.5
        setback = dep-.055*(j%2)-rng.random()*.015
        folds += [f.pt(x+w*s,setback,z-h/2+rng.uniform(-.019,.019)),
                  f.pt(x+w*s*.92,setback,z+h/2)]
    f.b.mesh(folds,[(j,j+2,j+3,j+1) for j in range(0,2*n,2)],mat)


def light(f,u,z,width,height,out,rng,*,clerestory=False,curtain=True):
    """Single thickness of glass, optionally with a propped-out top light."""
    grade = rng.choices((0,1,2,3,4),(4,5,3,2,1))[0]
    depth = out
    top = z+height*.5
    swing = min(.395,height*.092)
    split = z+height*.232
    vent = rng.random()<(.193 if clerestory else .221)
    t = glass(grade)
    if vent:
        # Leave the opening unobstructed along the lower edge. Do not put a
        # second sheet behind the angled glass.
        f.sheet(u,depth,z-.134*height,width,.732*height,t)
        angle = swing*rng.uniform(.55,1.32)
        f.sheet(u,depth+.034,(top+split)*.5,width-.022,top-split,
                glass(grade+rng.choice((-1,0,1))),angle)
        f.box(u,depth+angle+.056,split,width,.061,.059,'frame')
        for s in (-1,1):
            x = u+s*(width*.5-.021)
            f.line((x,depth+.04,top),(x,depth+angle+.049,split),.026,'frame',5)
            if not f.lod:
                f.line((x,depth+.005,split+.162),(x,depth+angle,split+.025),.014,'steel',4)
    else:
        f.sheet(u,depth,z,width,height,t)
    if not curtain:
        return
    q = rng.random()
    mat = 'room_shade'+str(rng.randrange(4))
    if q<.58 and width>.48:
        # The fabric is inside the room, behind the window return.
        open_fraction = rng.uniform(.026,.237) if q<.153 else rng.uniform(.38,.83)
        pull = (1.-open_fraction)*width
        a = pull*rng.uniform(.12,.87)
        half = height*.5
        for side,length in ((-1,a),(1,pull-a)):
            if length>.075:
                _drape(f,u+side*(width-length)/2,depth-.289,z+.027,
                       length,min(2*half+.095,height*1.048),rng,mat)
        if not f.lod:
            f.box(u,depth-.315,top+.047,width+.159,.104,.083,'room_guide')
    elif q<.702:
        # Roller shade, weighted hem and a pre-stressed top tube.
        drop = rng.uniform(.18,.67)*height
        f.sheet(u,depth-.214,top-.5*drop,width-.024,drop,mat)
        f.box(u,depth-.214,top-drop,width,.035,.043,'room_guide')


def _table(f,x,y,z,w,full,rng):
    # Shared writing desk and seat. In film LOD the side frames become thin
    # bent panels. The broad back edge of the seat stays visible in both.
    f.box(x,y,z+.749,w,.52,.058,'room_timber')
    f.box(x,y-.189,z+.626,w-.055,.045,.203,'room_base')
    for s in (-1,1):
        f.box(x+s*(w*.5-.084),y,z+.362,.043,.363,.724,'room_chair')
    f.box(x,y-.447,z+.469,w-.13,.343,.054,'room_chair')
    f.box(x,y-.602,z+.709,w-.156,.066,.374,'room_chair')
    for s in (-1,1):
        f.box(x+s*(w*.5-.127),y-.458,z+.248,.044,.304,.476,'frame')
    if full:
        if rng.random()<.23:
            f.box(x-.154,y+.054,z+.792,.278,.202,.032,'room_shade2')


def room(f,x,w,start,depth,z0,pitch,rng,office=False):
    """Set dressing in the actual space between windows and a recessed core."""
    rear = start-depth
    if w<1.45 or depth<1.24:
        return
    floor = z0+.092
    top = z0+pitch-.122
    # The structural slab and back wall are provided continuously by the caller.
    f.box(x,rear+.051,floor+.092,w,.09,.184,'room_base')
    f.box(x+w/2,rear+depth*.5,(floor+top)*.5,.146,depth+.053,top-floor,'room_paint')
    f.box(x,start-depth*.52,top-.107,w,.263,.225,'room_ceiling')
    on = rng.random()<(.625 if office else .403)
    lamp = 'room_led'+str(rng.randrange(2)) if on else 'room_shade0'
    # One or two banks of ceiling luminaires, hung from the glazing head.
    for j in (-1,1):
        for k in ((.265,.73) if depth>4 else (.5,)):
            u = x+j*.228*w
            y = start-depth*k
            length = min(w*.356,1.514)
            drop = min(.492,pitch*.117)
            f.box(u,y,top-drop,length,.229,.079,'room_guide')
            f.box(u,y,top-drop-.054,length-.05,.194,.042,lamp)
            if not f.lod:
                for s in (-1,1):
                    f.box(u+s*length*.38,y,top-drop*.5,.02,.02,drop,'silver')
    if w<3.4 or depth<2.38:
        return
    door_x = x-w*.32
    f.box(door_x,rear+.053,floor+1.135,1.12,.137,2.27,'room_base')
    f.box(door_x,rear+.142,floor+1.127,.975,.063,2.16,'room_timber')
    f.sheet(door_x,rear+.181,floor+1.71,.538,.602,'room_guide')
    if not f.lod:
        f.box(door_x+.374,rear+.193,floor+1.05,.156,.09,.04,'silver')
    # Chalk/presentation board with rail, or a storage and display wall.
    xb,wb = x+w*.116,w*.482
    if not office:
        f.box(xb,rear+.055,floor+1.806,wb,.152,1.483,'room_chalk_rim')
        f.sheet(xb,rear+.142,floor+1.813,wb-.127,1.391,'room_chalk')
        f.box(xb,rear+.167,floor+1.086,wb+.085,.161,.074,'silver')
        if rng.random()<.37:
            f.sheet(xb,rear+.196,floor+2.315,wb*.62,1.207,'room_ceiling')
    else:
        f.box(xb,rear+.317,floor+.977,wb,.602,1.954,'room_pinboard')
        for j in range(3):
            f.box(xb,rear+.629,floor+.47*(1+j),wb,.103,.058,'room_timber')
        f.box(xb,rear+.621,floor+.974,.075,.123,1.941,'room_timber')
    if depth<3.86:
        return
    rows = 1 if office else 2
    cols = 2 if w<7.15 else 3
    for i in range(rows):
        for j in range(cols):
            if office and j==0 and rng.random()<.61:
                continue
            tx = x+w*.78*((j+.5)/cols-.5)
            y = start-depth*(.294+i*.324)
            _table(f,tx,y,floor,min(w*.62/cols,1.54),not f.lod,rng)


def floor_zone(f,side,z,pitch,depth,seed,*,start=-.35,office=False,gap=0.):
    """Trim side rooms so corners remain buildable and passages stay open."""
    border = max(.325,-start) if not side%2 else max(depth-start+.055,1.564)
    length = f.length-2*border
    if length<2.4 or depth<1.32:
        return
    zones = [(0.,length)] if gap<=0 else [(s*(length+gap)/4,(length-gap)/2) for s in (-1,1)]
    for middle,section in zones:
        n = max(1,round(section/7.98))
        w = section/n
        f.box(middle-section*.5,start-depth*.5,z+pitch*.5,.137,depth,pitch-.134,'room_paint')
        for i in range(n):
            rng = Random(f'{seed}/{side}/{z}/{middle}/{i}')
            room(f,middle+w*(i+.5-n/2),w,start,depth,z,pitch,rng,office)


def frame_trim(f,x,dep,z,w,h):
    for s in (-1,1):
        f.box(x+s*w*.487,dep+.04,z,.049,.094,h,'room_gasket')
        f.box(x,dep+.047,z+s*(h*.5-.024),w,.091,.044,'frame')
    f.box(x,dep*.437,z-h*.5-.027,w+.091,-dep+.195,.074,'room_flash')
    f.box(x,.089,z-h*.5-.066,w+.105,.059,.077,'room_course')


def riser(f,x,height,pitch):
    """Downpipe with stand-off anchors, elbows, clamp bands and cable raceway."""
    if f.lod>=2:
        return
    # At the open arcade, turn in under the soffit before dropping to grade.
    bottom = pitch+.147
    f.line((x,.143,bottom),(x,.143,height+.229),.069,'room_flash',8)
    f.line((x,.143,height+.21),(x,-.38,height+.261),.066,'steel',7)
    f.line((x,.143,bottom),(x,-.119,pitch-.178),.069,'room_flash',8)
    xc = max(-f.length*.5+3.399,min(f.length*.5-3.399,x))
    f.line((x,-.119,pitch-.178),(xc,-2.936,pitch-.216),.069,'room_flash',8)
    f.line((xc,-2.936,pitch-.216),(xc,-2.936,.247),.069,'room_flash',8)
    f.line((xc,-2.936,.252),(xc,-2.763,.131),.068,'steel',8)
    f.box(x-.237,.052,(bottom+height)*.5,.064,.106,height-bottom,'room_course')
    for i in range(1,round(height/pitch)):
        for k in (.17,.68):
            z = (i+k)*pitch
            f.box(x,.112,z,.173,.234,.043,'steel')
            if not f.lod:
                f.box(x-.237,.068,z-.123,.083,.135,.037,'silver')
    f.box(x-.237,.097,pitch+1.547,.334,.178,.438,'room_flash')
    f.box(x-.237,.203,pitch+1.47,.281,.038,.097,'room_gasket')


def cladding(f,x,out,z,w,h,seed):
    """Separate joints and subtle panel tone variation on solid return walls."""
    if f.lod>=2 or w<.65:
        return
    cols,rows = max(1,round(w/1.645)),max(2,round(h/1.065))
    rng = Random(str(seed))
    for j in range(rows):
        v = z+h*((j+.5)/rows-.5)
        f.sheet(x,out+.008,v-.5*h/rows,w,.017,'room_grout')
        for i in range(cols):
            p = x+w*((i+.5)/cols-.5)
            if rng.random()<.293:
                f.sheet(p,out+.006,v,w/cols-.016,h/rows-.016,
                        'room_panel'+str(rng.choices((0,1,2),(6,3,1))[0]))
    for i in range(1,cols):
        f.sheet(x+w*(i/cols-.5),out+.01,z,.016,h,'room_grout')


def roof_services(faces,h,hole,seed):
    """Membrane laps, ventilation bank and pipes on supported plinths.

    The ventilator group is placed on the long solid perimeter, outside the
    gallery. Small conduits are dropped in film mode, all here in web mode.
    """
    if not hole:
        return
    for i,f in enumerate(faces):
        if f.lod>=2:
            return
        span = f.length-.485 if i%2==0 else hole[1]-.024
        width = f.r-hole[1-i%2]*.5-.291
        if width<1.98 or span<4.22:
            continue
        rng = Random(f'roof/{i}/{seed}')
        n = max(2,round(width/2.163))
        dx = width/n
        for j in range(n):
            mx = -.241-dx*(j+.5)
            sections = max(3,round(span/7.834))
            length = span/sections
            for r in range(sections):
                x = (r+.5-sections*.5)*length
                f.box(x,mx,h+.047,length-.023,dx-.016,.022,
                      'room_membrane'+str(rng.randrange(5)))
                if rng.random()<.103:
                    f.box(x+.46,mx-.042,h+.063,1.24,.638,.016,'room_patch')
                if not f.lod:
                    f.box(x,mx-.48*dx,h+.06,length,.027,.019,'room_flash')
        # Narrow inner upstands and a gutter lip, with inset drain baskets.
        f.box(0,-.422,h+.083,span,.261,.056,'room_course')
        for s in (-1,1):
            u = s*(span*.5-2.273)
            f.box(u,-.431,h+.121,.452,.321,.067,'room_gasket')
            for j in range(6):
                f.box(u+.067*(j-2.5),-.431,h+.165,.032,.306,.026,'room_flash')
        if i not in (0,3):
            continue
        access = i==0
        n_units = 4 if access else 3
        x0 = (-.247 if access else .133)*span
        y0 = -min(width-.86,4.125)
        for j in range(n_units):
            u = x0+(j-(n_units-1)/2)*1.765
            size = .974 if j==0 else 1.162
            f.box(u,y0,h+.173,1.436,1.9,.237,'concrete')
            f.box(u,y0,h+.318+size*.5,1.266,1.736,size,'room_flash')
            # Exhaust grille and a recessed axial fan facing upward.
            f.box(u,y0+.867,h+.341+size*.5,1.133,.076,size*.717,'room_filter')
            for k in range(7):
                f.box(u,y0+.935,h+.341+size*(.221+k*.096),1.106,.081,.044,'silver')
            f.b.cylinder(f.pt(u,y0,h+.356+size),.523,.091,'room_lead',n=16)
            f.b.cylinder(f.pt(u,y0,h+.421+size),.135,.052,'room_flash',n=10)
            for k in range(-4,5):
                length = 2*(.51**2-(k*.104)**2)**.5
                f.box(u+k*.104,y0,h+size+.419,.017,length,.015,'silver')
            f.box(u,y0-1.132,h+.453,.294,.686,.273,'room_guide')
        f.box(x0,y0-1.613,h+.392,1.735*n_units,.542,.483,'silver')
        for s in (-1,1):
            z = h+.32+s*.067
            out = y0-1.973
            a = x0-s*1.1
            b = x0+.284*span
            f.line((a,out,z),(b,out,z),.059,'room_gasket',7)
            f.line((b,out,z),(b,out-1.497,z),.059,'room_gasket',7)
            f.line((b,out-1.497,z),(b,out-1.497,h+.048),.059,'room_gasket',7)
        for k in range(7):
            f.box(x0+.041*span*k,y0-1.973,h+.162,.127,.455,.203,'concrete')
        if access:
            # Galvanised run beside a safe clear route to the access hatch.
            for k in range(16):
                f.box(x0+.853*k,y0+1.732,h+.073,.812,.86,.052,'cdtuf_soffit')

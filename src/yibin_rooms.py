"""Facade zones for the teaching wings and activity centre at Yibin, in metres.

Furniture, trim and services are explicit modelling assumptions. The envelope,
floor elevations, passage and open courts belong to yibin_facades. Nothing
here depends on the camera, screen coordinates or the rendering engine.
"""
from math import pi, cos, sin
from random import Random
from pathlib import Path

# The five glazing grades are thin panes. lookdev applies their view-dependent
# reflection/throughput. LOD2 uses the sealed solid web representation instead.
_TINTS = ('#8aa8af','#73969f','#62838e','#486978','#365766')
_FINISH = {
    'paint':'#e0ddd3', 'chalk':'#e6e9e7', 'chalk_rim':'#96a59e',
    'ceiling':'#dfdbcf', 'tile':'#c3c0b4', 'timber':'#e8b370',
    'column':'#dcdcd9', 'stone':'#85817d', 'skirt':'#a6a6a4', 'wash':'#e5e1d8', 'veneer':'#d5b99b', 'rail':'#282a30', 'orange':'#df7629', 'oak':'#966549',
    'chair':'#59636b', 'pinboard':'#757064', 'base':'#615e58',
    'shade0':'#a4adac', 'shade1':'#b6ae9f', 'shade2':'#9babae',
    'shade3':'#d3caba', 'gasket':'#2d363a', 'panel0':'#d9d6cf',
    'panel1':'#d2d0c9', 'panel2':'#c9c8c1', 'guide':'#466467',
    'course':'#817f73', 'flash':'#a0a19c', 'cornice':'#dad7cf',
    'grout':'#99968c','filter':'#656962','lead':'#484d4c',
    'membrane0':'#898984','membrane1':'#898883','membrane2':'#97958d',
    'membrane3':'#868780','membrane4':'#93928d','patch':'#696963',
}


def _scan(g, key, coords, y, *, rough=False, box=False):
    """Use existing local scans when available. No network calls at build time."""
    import bpy
    path = Path(__file__).resolve().parents[1]/'assets/realism'/key
    img = bpy.data.images.get(key)
    if img is None:
        if not path.is_file():
            return None
        img = bpy.data.images.load(str(path),check_existing=True)
    if rough:
        img.colorspace_settings.name = 'Non-Color'
    n = g.node('TexImage',-1010,y,key)
    n.image = img
    if box:
        n.projection = 'BOX'
        n.projection_blend = .45
    g.set(n.inputs['Vector'],coords)
    return n.outputs['Color']


def _wear(m, name):
    """Thin paint, polished skirting and whiteboard wipe marks in metres."""
    if not getattr(m,'node_tree',None):
        return
    p = next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not p or p.inputs['Base Color'].is_linked:
        return
    from lookdev import Graph
    g = Graph(m.node_tree)
    uv = g.node('TexCoord',-1510,330,'墙体米制坐标')
    if name=='chalk':
        strokes = g.vec('MULTIPLY',uv.outputs['UV'],(1.6,14.,1.),-1240,410)
        wipe = g.noise(strokes,2.13,3.,-1030,320,'板擦残迹')
        trace = g.noise(uv.outputs['UV'],3.24,2.,-970,-72,'未擦净的边缘')
        strength = g.op('MULTIPLY',trace,wipe,-699,236)
        fade = g.remap(strength,.21,.57,0.,.174,-426,308)
        colour = g.mix(m.diffuse_color,(.34,.385,.398,1.),fade,-183,378)
        rough = g.remap(wipe,.15,.84,.23,.51,-440,-76)
    else:
        coords = g.vec('SCALE',uv.outputs['Object'],.55,-1270,370)
        grain = _scan(g,'concrete_wall_009_diff_2k.jpg',coords,378,box=True)
        if grain is None:
            grain = g.noise(coords,48.,3.,-1000,380,'涂料颗粒')
        fleck = g.noise(coords,183.,2.,-928,-53,'细微磨痕')
        satin = name=='skirt'
        colour = g.mix(m.diffuse_color,grain,.28 if satin else .16,-660,372,'MULTIPLY')
        rough = g.remap(fleck,.24,.81,.165 if satin else .49,.46 if satin else .78,-505,42)
        g.set(p.inputs['Normal'],g.bump(fleck,.17,.00019,-447,-164))
        if satin:
            g.set(p.inputs['Metallic'],.72)
    if name!='column':
        ao = g.node('AmbientOcclusion',-955,-477,'接缝及面板周边')
        ao.samples = 3
        ao.inputs['Distance'].default_value = .174
        contact = g.remap(ao.outputs['AO'],.23,1.,.63,1.,-632,-410)
        colour = g.mix(colour,contact,.68,11,325,'MULTIPLY')
    g.set(p.inputs['Base Color'],colour)
    g.set(p.inputs['Roughness'],rough)


def _finish(m, name):
    """Millimetre joints and finish variation using the existing metric UVs."""
    if not getattr(m, 'node_tree', None):
        return
    tree = m.node_tree
    p = next((p for p in tree.nodes if p.type=='BSDF_PRINCIPLED'), None)
    if not p or p.inputs['Base Color'].is_linked:
        return
    from lookdev import Graph
    g = Graph(tree)
    uv = g.node('TexCoord', -1420, 300, '室内米制坐标').outputs['UV']
    if name in ('tile','stone'):
        tile = g.node('TexBrick', -1180, 450, '抛光地砖')
        tile.offset = 0.
        g.set(tile.inputs['Vector'], uv)
        c = m.diffuse_color
        for key,val in [('Color1',c),('Color2',tuple(.91*k for k in c[:3])+(1.,)),
                        ('Mortar',(.133,.129,.121,1.)),('Scale',1.),('Mortar Size',.0024),
                        ('Mortar Smooth',.55),('Brick Width',.8),('Row Height',.8)]:
            g.set(tile.inputs[key], val)
        grain = g.noise(uv, 39., 2., -1180, -110, '细颗粒')
        albedo = g.mix(tile.outputs[0], grain, .17, -740, 400, 'MULTIPLY')
        relief = g.op('SUBTRACT', 1., tile.outputs['Fac'], -735, -130)
        if name=='stone':
            scan = _scan(g,'concrete_tiles_02_rough_2k.jpg',uv,-593,rough=True)
            mottling = g.noise(uv,2.05,3.,-1180,-393,'抛光不均')
            variation = g.mix(mottling,grain,.36,-797,-358)
            if scan is not None:
                variation = g.mix(variation,scan,.24,-534,-388)
            rough = g.remap(variation,.34,.77,.047,.206,-302,105)
            g.set(p.inputs['Coat Weight'],.18)
            g.set(p.inputs['Coat Roughness'],.087)
        else:
            rough = g.remap(grain, .22, .82, .245, .345, -460, 160)
        g.set(p.inputs['Normal'], g.bump(relief, .35, .0008, -410, -110))
    else:
        uv = g.vec('MULTIPLY',uv,(1.,13.,1.),-1210,300)
        grain = g.noise(uv, 4.8, 3., -940, 280, '木纹')
        albedo = g.mix(m.diffuse_color, grain, .42, -550, 420, 'MULTIPLY')
        rough = g.remap(grain, .19, .86, .29, .49, -510, 120)
    g.set(p.inputs['Base Color'], albedo)
    g.set(p.inputs['Roughness'], rough)


def palette(b):
    # Two common colour temperatures for individual diffusers.
    # They remain actual sources, with a limited flux to avoid blown windows.
    for i,colour in enumerate(((.96,.886,.781,1.),(.775,.869,.97,1.))):
        m = b.define('room_led'+str(i),'#e7e7e4',.42,0.)
        if hasattr(m,'node_tree') and m.node_tree is not None:
            p = next((p for p in m.node_tree.nodes if p.type=='BSDF_PRINCIPLED'),None)
            if p:
                p.inputs['Emission Color'].default_value = colour
                p.inputs['Emission Strength'].default_value = 4.82
    m = b.define('room_spot','#f9eee0',.32,0.)
    if getattr(m,'node_tree',None):
        p = next((p for p in m.node_tree.nodes if p.type=='BSDF_PRINCIPLED'),None)
        if p:
            p.inputs['Emission Color'].default_value = (1.,.84,.69,1.)
            p.inputs['Emission Strength'].default_value = 21.
    for i,c in enumerate(_TINTS):
        b.define('glass_room'+str(i),c,.155,.18)
    for name,c in _FINISH.items():
        metal = .37 if name in ('flash','guide','grout') else 0.
        m = b.define('room_'+name,c,.528 if metal else .752,metal)
        if b.lod<2 and name in ('tile','stone','timber','veneer','oak'):
            _finish(m, name)
        if b.lod<2 and name in ('column','skirt','wash','chalk'):
            _wear(m,name)


def glass(u):
    return 'glass_room'+str(max(0,min(4,int(u))))


def front_blinds(f,center,span,panes,base,height,*,link=False):
    """Lower neighbouring rollers by room, clipping fabric at the partitions.

    In Y23 (675.jpg) and Y24 the blinds on the same wall stop at different
    heights. Which rooms are shading a projection is an assumption.
    """
    length = f.length-(.65 if link else .70)
    count = max(1,round(length/7.98))
    pitch = span/panes
    depth = -.32 if link else -.514
    head = base+height-.212
    for i in range(count):
        rng = Random(f'roller/{f.length}/{f.a}/{base}/{i}')
        # The open, partly shaded and darkened rooms share the same fabric.
        setting = rng.random()
        if setting<.23:
            continue
        lower = rng.uniform(.09,.29) if setting<.56 else (
            rng.uniform(.34,.57) if setting<.8 else rng.uniform(.68,.91))
        # The outer bays of a link terminate inside the adjoining wings.
        left = length*(i/count-.5)+(.34 if link and not i else .082)
        right = length*((i+1)/count-.5)-(.34 if link and i==count-1 else .082)
        for j in range(panes):
            edge = center-span*.5+pitch*j
            a,b = max(edge+.023,left),min(edge+pitch-.023,right)
            if b-a<.24:
                continue
            x = (a+b)*.5
            drop = min(.93,max(.05,lower+rng.uniform(-.115,.115)))*(height-.51)
            f.sheet(x,depth,head-drop*.5,b-a,drop,'room_shade2')
            f.box(x,depth,head-drop,b-a,.034,.038,'room_guide')
            if not f.lod:
                f.box(x,depth,head,b-a,.089,.078,'room_ceiling')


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
    # Isolate the random stream of a single pane. Simplifying curtain pleats
    # must never change the rest of the facade between LOD 0 and LOD 1.
    rng = Random(rng.getrandbits(63))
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
    if q<.58 and width>.48 and not clerestory:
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


def _leg(f,u,y,z,full):
    """Folded sheet frame. Return lips face the aisle in the close mesh."""
    # Front post and seat support share one long, flat shoe. The two visible
    # flanges retain a useful silhouette along and across the desk rows.
    for v,h in ((y,.737),(y+.414,.434)):
        f.b.face([f.pt(u,v+dv,z+dz) for dv,dz in (
            (-.041,.026),(.041,.026),(.041,h),(-.041,h))],'room_rail')
        f.sheet(u,v+.041,z+(h+.026)/2,.043,h-.026,'room_rail')
        if full:
            f.sheet(u,v-.041,z+(h+.026)/2,.043,h-.026,'room_rail')
    if full:
        f.box(u,y+.174,z+.017,.048,.796,.034,'room_rail')
    else:
        f.b.face([f.pt(u,y+v,z+h) for v,h in (
            (-.222,0.),(.57,0.),(.57,.032),(-.222,.032))],'room_rail')


def _table(f,x,y,z,w,full,rng):
    """Fixed double desk, feet and sloping back. The board is towards -out."""
    # Light wood on dark frames in the Yibin campus classroom photos.
    f.box(x,y,z+.744,w,.424,.031,'room_timber')
    f.sheet(x,y-.176,z+.633,w-.112,.199,'room_oak')
    for s in (-1,1):
        _leg(f,x+s*(w*.5-.064),y,z,full)
    f.box(x,y+.406,z+.439,w-.089,.363,.032,'room_timber')
    f.sheet(x,y+.637,z+.628,w-.101,.365,'room_timber',-.061)
    f.sheet(x,y+.645,z+.812,w-.052,.026,'room_rail')
    if full:
        f.box(x,y+.012,z+.604,w-.073,.388,.018,'room_timber')
        for s in (-1,0,1):
            # Straps run from the seat edge to the dark cap.
            u = x+s*(w*.5-.051)
            f.sheet(u,y+.652,z+.629,.027,.386,'room_rail',-.061)
        f.b.face([f.pt(x+u,y+v,z+.760) for u,v in (
            (-.003,-.211),(.003,-.211),(.003,.211),(-.003,.211))],'room_rail')
        if rng.random()<.134:
            f.box(x-.154,y+.034,z+.771,.278,.202,.023,'room_shade2')
            f.box(x-.154,y+.034,z+.785,.285,.206,.005,'room_ceiling')


def _laminates(b):
    """Lacquered light timber and the powder coat on the prototype classroom fixtures."""
    tube=b.define('room_desk_tube','#41484b',.36,.36)
    if getattr(tube,'node_tree',None):
        # Kit's smooth-face flag is material-wide. Keep the tubes separate
        # from the folded sheet and the square hardware on the media wall.
        tube['soft_fabric']=True
        from lookdev import Graph
        g=Graph(tube.node_tree)
        paint=next(n for n in tube.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        coords=g.node('TexCoord',-1800,240,'椅架米制坐标').outputs
        pos=coords['Object']
        # The rail unwrap measures distance from a hand in two directions,
        # along the bar and down its curved shoulder. Legs keep their paint.
        reach=g.vec('DOT_PRODUCT',coords['UV'],coords['UV'],-1570,540)
        palm=g.remap(reach,.026,1.,1.,0.,-1360,540,'横杆握持处')
        polish=g.noise(pos,17.,3.,-1570,156,'漆面光泽')
        stipple=g.noise(pos,468.,2.,-1180,-185,'喷粉颗粒')
        rub=g.op('MULTIPLY',palm,g.remap(polish,.29,.75,.42,1.,-1110,365),-880,523)
        rough=g.remap(polish,.26,.74,.493,.314,-890,175)
        rough=g.op('SUBTRACT',rough,g.op('MULTIPLY',rub,.213,-653,324),-425,175)
        colour=g.mix(tube.diffuse_color,(.171,.166,.153,1.),rub,-421,530)
        g.set(paint.inputs['Base Color'],colour)
        g.set(paint.inputs['Roughness'],rough)
        g.set(paint.inputs['Normal'],g.bump(stipple,.24,.00013,-425,-132))
    b.define('room_desk_nick','#858683',.482,.47)
    metal=b.define('room_steel','#44494d',.315,.414)
    if getattr(metal,'node_tree',None):
        from lookdev import Graph
        g=Graph(metal.node_tree)
        paint=next(n for n in metal.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        uv=g.node('TexCoord',-1610,-110).outputs['Object']
        powder=g.noise(uv,154.,2.,-1320,-270,'喷粉颗粒')
        abrasion=g.noise(uv,12.8,4.,-1320,306,'手汗与擦痕')
        edge=g.node('NewGeometry',-1070,590,'圆管和棱边').outputs['Normal']
        top=g.vec('DOT_PRODUCT',edge,(0.,0.,1.),-820,591)
        fleck=g.remap(abrasion,.55,.723,.0,1.,-886,321)
        flake=g.op('MULTIPLY',fleck,top,-652,481)
        color=g.mix(metal.diffuse_color,(.28,.25,.21,1.),flake,-351,456,'MIX','边缘磨亮')
        rough=g.remap(abrasion,.26,.72,.54,.214,-667,23)
        g.set(paint.inputs['Base Color'],color)
        g.set(paint.inputs['Roughness'],rough)
        g.set(paint.inputs['Normal'],g.bump(powder,.23,.00019,-320,-267))
    b.define('room_latch','#a1a2a0',.218,.72)
    b.define('room_edge','#c58b56',.395)
    b.define('room_reveal','#745541',.505)
    b.define('room_ink','#444f74',.513)
    b.define('room_red','#903831',.418)
    for i,colour in enumerate(('#dca66b','#e9bc80','#e6b573','#dda96a')):
        m = b.define('room_ash'+str(i),colour,.37)
        if not getattr(m,'node_tree',None):
            continue
        p = next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if not p or p.inputs['Base Color'].is_linked:
            continue
        from lookdev import Graph
        g = Graph(m.node_tree)
        coords = g.node('TexCoord',-2030,240,'板材裁切坐标').outputs
        coord = coords['UV']
        # Each cut has a different origin in whole metres. The scan period
        # differs from the metre grid so a new cut samples different fibres.
        tex_uv = g.vec('MULTIPLY',coord,(1.613,1.227,1.),-1340,240)
        pattern = _scan(g,'white_oak_veneer_diff_1k.jpg',tex_uv,438)
        wear = _scan(g,'white_oak_veneer_rough_1k.jpg',tex_uv,14,rough=True)
        if pattern is not None and wear is not None:
            variance = g.remap(pattern,.127,.302,.526,1.357,-665,391)
            gloss = g.remap(wear,.669,.802,.26+i*.044,.424+i*.039,-654,33)
        else:
            grain = g.vec('MULTIPLY',coord,(24.,1.,1.),-1080,223)
            pattern = g.noise(grain,7.2,2.,-933,300,'细纹')
            variance = g.remap(pattern,.18,.79,.94,1.08,-675,382)
            gloss = g.remap(pattern,.18,.79,.267,.409,-653,40)
        # A shallow oval at the writing edge follows the forearm. It changes
        # the sheen of the lacquer without printing a stain in the wood.
        cell = g.vec('FRACTION',coord,(0.,0.,0.),-1780,-214)
        delta = g.vec('SUBTRACT',cell,(.5,.5,0.),-1550,-214)
        grip = g.vec('MULTIPLY',delta,(5.9,3.8,0.),-1330,-300)
        radius = g.vec('DOT_PRODUCT',grip,grip,-1110,-377)
        polish = g.remap(radius,.018,1.,(.089,.042,.128,.077)[i],0.,-858,-375,'前沿抛光')
        # The edge tape and the upright backs have a softer print than
        # the face veneer. Follow the rolled profile into the edge finish.
        up = g.vec('DOT_PRODUCT',coords['Normal'],(0.,0.,1.),-1400,720)
        contrast = g.remap(up,.2,.97,.657,.9,-770,712,'椅背与封边')
        g.set(p.inputs['Base Color'],g.mix(m.diffuse_color,variance,contrast,-330,390,'MULTIPLY'))
        g.set(p.inputs['Roughness'],g.op('SUBTRACT',gloss,polish,-402,78))
        g.set(p.inputs['Normal'],g.bump(pattern,.16,.00012,-388,-144))
        g.set(p.inputs['Coat Weight'],.14-i*.014)
        g.set(p.inputs['Coat Roughness'],g.op('SUBTRACT',.237+i*.05,polish,-401,-379))


def _veneer_cut(rng):
    """Metric cross/grain coordinates for one cut, with a reversible feed."""
    u,v = rng.randrange(37)+.5,rng.randrange(37)+.5
    a = rng.uniform(-.055,.055)
    cross = rng.uniform(.91,1.09)
    along = rng.choice((-1,1))*rng.uniform(.93,1.06)
    def uv(across,length):
        return (u+across*cross*cos(a)-length*along*sin(a),
                v+across*cross*sin(a)+length*along*cos(a))
    return uv


def _edge_profile(thick,lip):
    """Height, inset and signed distance along the band from the top."""
    flat = thick-lip+lip*pi/2
    yield 0.,.004,-flat-.004*(2**.5-1.)
    yield .004,0.,.004-flat
    for k in range(5):
        t = k*pi/8
        yield thick-lip*(1-sin(t)),lip*(1-cos(t)),lip*(t-pi/2)


def _desk_leaf(f,x,y,z,w,d,thick,r,mat):
    """Roll the lip around the corners and wrap the narrow edge strip."""
    # Keep the chord error below 0.2 mm on the large seat radius as well
    # as the tighter writing surface corners.
    steps = max(5,round(9*(r/.04)**.5))
    n = 4*(steps+1)
    stock = Random(f'leaf/{x:.4f}/{y:.4f}/{z:.4f}')
    ash = mat.startswith('room_ash')
    # Small differences in routing and wear at each end of the run let the
    # highlight taper. Keep the writing plane and the flat band at full size.
    corners = [tuple(_edge_profile(thick,stock.uniform(.0028,.0064) if ash else .005))
               for _ in range(4)]
    rings = len(corners[0])
    face,band = _veneer_cut(stock),_veneer_cut(stock)
    rest = stock.uniform(-.128,.128)
    loops,flat,strip = [],[],[]
    for k in range(rings):
        for i,corner in enumerate(corners):
            dz,cut,arc = corner[k]
            a = i*pi/2
            u = (w*.5-r)*(1 if i in (0,3) else -1)
            v = (d*.5-r)*(1 if i<2 else -1)
            for j in range(steps+1):
                angle = a+pi*j/(2*steps)
                dx,dy = u+(r-cut)*cos(angle),v+(r-cut)*sin(angle)
                loops.append(f.pt(x+dx,y+dy,z+dz))
                if k in (0,rings-1):
                    flat.append(face(d*.5-dy,dx-rest))
                strip.append(arc)
    # f.pt maps outward to -Y. Clockwise winding on the top faces upwards.
    faces = [list(range(n)), list(reversed(range(len(loops)-n,len(loops))))]
    # Unroll the veneer along the perimeter. Planar UV projection otherwise
    # turns the grain across the strip and switches axes halfway round a bend.
    mapped = ash and hasattr(f.b,'print_uv')
    if mapped:
        f.b.print_uv[len(f.b.f)] = flat[:n]
        f.b.print_uv[len(f.b.f)+1] = flat[n:][::-1]
    along = [w*.5-r-pi*r*.5-rest]
    for i in range(n):
        step = pi*r/(2*steps) if i%(steps+1)<steps else ((w,d)[i//(steps+1)%2]-2*r)
        along.append(along[-1]-step)
    for ring in range(rings-1):
        base = ring*n
        for i in range(n):
            a,b = base+i,base+(i+1)%n
            if mapped:
                f.b.print_uv[len(f.b.f)+len(faces)] = [
                    band(strip[a],along[i]),band(strip[a+n],along[i]),
                    band(strip[b+n],along[i+1]),band(strip[b],along[i+1])]
            faces.append((a,a+n,b+n,b))
    f.b.mesh(loops,faces,mat)


def _study_finishes(b):
    """A small shared palette for the detailed classroom only."""
    for name,colour in {
        'paper':'#f6f1dc','page':'#d8cbb4','rule':'#93a5ae','pencil':'#716a65',
        'marker':'#78817e','trace':'#bac0bb','canvas':'#243345','strap':'#162338',
        'pouch':'#34475a',
        'clay':'#ac6b48','trim':'#704133','zip':'#101921','badge':'#b3936b',
        'mint':'#88b6ad','blue':'#2777b9','cap':'#c03937','bottle':'#abc5cf',
        'enameled':'#426d70','lid':'#28383d','tea':'#ddd3b8','tape':'#e5cc71',
        'graphite':'#575656','textbook':'#31587b','rust':'#ac5536','jade':'#398675',
        'cutcream':'#ede2ce','cutgrey':'#c1b7a6','cutwarm':'#dbcbb0',
        'tab':'#e79676','margins':'#bd827c','scuff':'#946136','edgewear':'#efd1a2'
    }.items():
        metal = name in ('enameled','tea')
        m = b.define('room_'+name,colour,.249 if metal else .651,.19 if metal else 0.)
        if not getattr(m,'node_tree',None):
            continue
        p = next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if not p:
            continue
        if name in ('enameled','tea','paper','lid','page') and not p.inputs['Normal'].is_linked:
            from lookdev import Graph
            g=Graph(m.node_tree)
            pos=g.node('NewGeometry',-1220,-180,'物体表面').outputs['Position']
            grain=g.noise(pos,282.,2.3,-926,-150)
            if name in ('enameled','tea'):
                g.set(p.inputs['Metallic'],.48)
                g.set(p.inputs['Coat Weight'],.37)
                g.set(p.inputs['Coat Roughness'],.157)
                g.set(p.inputs['Roughness'],g.remap(grain,.23,.74,.214,.478,-633,-34))
            g.set(p.inputs['Normal'],g.bump(grain,.28,.00021,-420,-286))
        if name=='bottle':
            p.inputs['Transmission Weight'].default_value = .78
            p.inputs['Roughness'].default_value = .127
            p.inputs['IOR'].default_value = 1.369
            p.inputs['Coat Weight'].default_value = .26
        if name=='pouch':
            m['soft_fabric']=True
        if name in ('canvas','clay','strap','trim','zip','pouch') and not p.inputs['Normal'].is_linked:
            from lookdev import Graph
            g = Graph(m.node_tree)
            pos = g.node('TexCoord',-990,30,'织物米制坐标').outputs['Object']
            grain = g.noise(pos,334.,2.,-714,55,'帆布纹')
            g.set(p.inputs['Normal'],g.bump(grain,.37,.00081,-395,70))
            g.set(p.inputs['Sheen Weight'],.173)


class _PersonalItems:
    """Small items on one desk, in local coordinates relative to its top."""
    def __init__(self,f,x,y,z,angle):
        self.f,self.x,self.y,self.z = f,x,y,z
        self.c,self.s = cos(angle),sin(angle)
        self.angle = f.a-angle

    def p(self,x,y,z):
        return self.f.pt(self.x+self.c*x-self.s*y,self.y+self.c*y+self.s*x,self.z+z)

    def block(self,x,y,z,w,d,h,mat):
        self.f.b.box(self.p(x,y,z),(w,d,h),'room_'+mat,self.angle)

    def rod(self,a,b,r,mat,n=6):
        self.f.b.rod(self.p(*a),self.p(*b),r,'room_'+mat,n=n)

    def stroke(self,points,r,mat):
        for a,b in zip(points,points[1:]):
            self.rod(a,b,r,mat,5)

    def skin(self,profile,mat,n=24,power=1.,crease=0.):
        """Loft elliptical sections with optional soft seams and pinches."""
        if crease:
            # Interpolate intermediate sections on the yielding fabric. Keep
            # the contact patch and crown on their original measured levels.
            smooth = []
            for k in range(len(profile)-1):
                a,b = profile[max(k-1,0)],profile[k]
                c,d = profile[k+1],profile[min(k+2,len(profile)-1)]
                smooth.append(b)
                if k in (0,len(profile)-2):
                    continue
                mid = [(9*(u+v)-i-j)/16 for i,u,v,j in zip(a,b,c,d)]
                mid[2] = (b[2]+c[2])*.5
                smooth.append(mid)
            profile = smooth+[profile[-1]]
        points = []
        for k,(u,v,z,w,d) in enumerate(profile):
            for i in range(n):
                angle = -i*2*pi/n
                def signed(x):
                    return (1 if x>=0 else -1)*abs(x)**power
                fold = 1.+crease*(.6*sin(7*angle+k*.54)+.4*sin(12*angle-.53*k))
                points.append(self.p(u+w*fold*signed(cos(angle)),
                                     v+d*fold*signed(sin(angle)),z))
        polygons = [tuple(reversed(range(n))),tuple(range(len(points)-n,len(points)))]
        for k in range(len(profile)-1):
            for i in range(n):
                a,b = k*n+i,k*n+(i+1)%n
                polygons.append((a,b,b+n,a+n))
        self.f.b.mesh(points,polygons,'room_'+mat)
        return points

    def bottle(self,style):
        from yibin_drinks import bottle
        bottle(self,style)

    def backpack(self,leather=False):
        from yibin_bags import bag
        bag(self,leather)

    def volume(self,alt,thick):
        """Quiet cover design, bound spine, page block and two dog-eared tabs."""
        w,d = .197,.263
        for h in (.001,thick-.001):
            self.block(0,0,h,w,d,.002,alt)
        # Printed signatures. A trimmed paper edge has small changes in
        # registration and ink coverage, not even stripes on one face.
        rng=Random(round(57033*self.x+1492*self.y+10941*thick))
        stack=thick-.004
        z=.002
        while stack>1e-7:
            height=stack if stack<.0027 else rng.uniform(.00095,.00235)
            width=w-.007+rng.uniform(-.00043,.00027)
            self.block(-.093+width/2,rng.uniform(-.00026,.00031),z+height*.5,
                       width,d-.006+rng.uniform(-.00042,.00054),height,
                       rng.choice(('page','page','cutcream','cutgrey','cutwarm')))
            z+=height
            stack-=height
        self.block(-w*.5+.002,0,thick*.5,.005,d,thick,alt)
        if alt in ('ink','rust'):
            self.block(rng.uniform(-.031,.072),.128,thick*rng.uniform(.37,.72),
                       .037,.019,.00031,'tab')
        kit=self.f.b
        if hasattr(kit,'print_uv'):
            import bpy
            from pathlib import Path
            from lookdev import Graph
            key='room_cover_'+alt
            mat=kit.define(key,'#c8c8bf',.38)
            if not mat.get('printed'):
                g=Graph(mat.node_tree)
                paper=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
                art=g.node('TexImage',-880,490,'工科讲义 · 原创插图')
                filename=Path(__file__).resolve().parents[1]/'assets'/'stationery'/(alt+'.png')
                art.image=bpy.data.images.load(str(filename),check_existing=True)
                art.extension='EXTEND'
                g.set(paper.inputs['Base Color'],art.outputs[0])
                pos=g.node('NewGeometry',-1480,-86,'纸张微纹').outputs['Position']
                wear=g.noise(pos,168.,3.,-1200,-167)
                g.set(paper.inputs['Coat Weight'],.21)
                g.set(paper.inputs['Roughness'],g.remap(wear,.24,.76,.22,.54,-614,-220))
                g.set(paper.inputs['Normal'],g.bump(wear,.21,.00041,-622,-450))
                mat['printed']=True
            nx,ny=8,5
            pts=[]
            for j in range(ny+1):
                for i in range(nx+1):
                    u,v=i/nx,j/ny
                    dz=.0003+.00063*sin(v*pi)*sin(u*pi)+.00148*u**7*v**6
                    pts.append(self.p((u-.5)*w,(v-.5)*d,thick+dz))
            faces=[]
            for j in range(ny):
                for i in range(nx):
                    k=j*(nx+1)+i
                    q=(k,k+nx+1,k+nx+2,k+1)
                    kit.print_uv[len(kit.f)+len(faces)]=[(v%(nx+1)/nx,1-(v//(nx+1))/ny) for v in q]
                    faces.append(q)
            kit.mesh(pts,faces,key)
        self.block(-.088,0,thick+.0004,.001,d-.004,.0008,'graphite')
        if alt=='rust':
            # A turned corner on a single cover, with a darkened crease.
            self.f.b.face([self.p(*p) for p in ((.098,.131,thick+.0022),
                          (.084,.131,thick+.0012),(.098,.113,thick+.0011))],'room_page')

    def pen(self,body='ink'):
        """A retractable gel pen lying along the local X axis, clip facing up."""
        z=.0046
        for a,b,r,mat in ((-.071,-.064,.0029,'latch'),(-.064,-.057,z,body),
                          (-.057,-.055,z,'steel'),(-.055,.022,z,body),
                          (.022,.055,z,'graphite'),(.055,.057,z,'latch')):
            self.rod((a,0,z),(b,0,z),r,mat,12)
        self.f.b.rod(self.p(.057,0,z),self.p(.069,0,z),z,'room_latch',n=12,r2=.0007)
        self.block(-.061,0,.0096,.004,.003,.0016,body)
        self.block(-.042,0,.0108,.041,.003,.0009,body)

    def takeaway(self):
        from yibin_drinks import takeaway
        takeaway(self)

    def pencil_case(self):
        """Soft zipped canvas pouch, fuller at the tail."""
        n=72
        body=self.skin([(0,0,0,.084,.02),(0,0,.002,.093,.027),
                        (0,0,.008,.099,.031),(.003,0,.022,.101,.032),
                        (.005,.001,.033,.099,.027),(.006,.002,.039,.096,.021),
                        (.006,.004,.043,.092,.013),(.006,.005,.045,.089,.006)],
                       'pouch',n,.56,.021)
        # Follow each folded gusset up to the zipper tape.
        for end in (0,n//2):
            for side in (-1,1):
                j=(end+side*n//8)%n
                path=body[j::n]+[self.p(.006+(.085 if end==0 else -.085),.005,.045)]
                for a,b in zip(path,path[1:]):
                    self.f.b.rod(a,b,.00082,'room_canvas',n=6)
        self.block(.006,.005,.0456,.172,.007,.0012,'zip')
        for s in (-1,1):
            v=.005+s*.0035
            self.rod((-.08,v,.0454),(.092,v,.0454),.0009,'canvas',8)
        self.rod((-.079,.005,.0461),(.091,.005,.0461),.00074,'marker',8)
        self.block(-.062,.005,.0475,.009,.008,.0026,'steel')
        self.block(-.068,.006,.0494,.015,.004,.0012,'latch')

    def _notes(self,rng,xs,h,surface,graph=False):
        """Ruled paper, with gaps between worked problems and a sketched curve."""
        def mark(path,weight,mat):
            pts=[self.p(x,y+d,surface(x,y+d)+(.00014 if mat=='rule' else .00024))
                 for x,y in path for d in (-weight,weight)]
            self.f.b.mesh(pts,[(i,i+1,i+3,i+2) for i in range(0,len(pts)-2,2)],'room_'+mat)
        start,stop=xs[1],xs[-2]
        count=int((2*h-.03)/.009)
        used=rng.randint(count//3,count)
        for k in range(count):
            y=.009*k-h+.024
            mark([(x,y) for x in xs[1:-1]],.00024,'rule')
            if k>used or k%6==5 or (graph and 2<=k<=8):
                continue
            x=start+rng.uniform(.001,.009)
            end=rng.uniform(start+.043,stop)
            while x+.009<end:
                n=rng.randint(4,10)
                line=[(x+.0017*j,y-rng.uniform(.0007,.0057)) for j in range(n)
                      if x+.0017*j<stop]
                mark(line,.00054,'ink' if k%6 else 'red')
                x+=n*.0017+rng.uniform(.002,.01)
        if graph:
            y=.081-h
            mark([(x,y) for x in xs[2:-2]],.00041,'pencil')
            self.rod((xs[3],y-.033,surface(xs[3],y-.033)+.00041),
                     (xs[3],y+.016,surface(xs[3],y+.016)+.00041),.00041,'pencil')
            mark([(x,y-.023*sin(48*(x-xs[3]))) for x in xs[3:-2]],.00068,'ink')

    def spiral_pad(self,rng):
        """A5 revision pad folded back on itself, with exposed wire loops."""
        self.block(0,0,.0008,.151,.213,.0016,'rust')
        self.block(0,0,.0067,.148,.210,.0102,'page')
        self.block(0,0,.0119,.148,.210,.0002,'paper')
        for i in range(21):
            y=-.095+.0095*i
            self.f.b.cylinder(self.p(-.069,y,.0121),.0017,.0002,'room_graphite',n=8)
            arc=[(-.076+.007*cos(j*pi/6),y,.0123+.0065*sin(j*pi/6)) for j in range(10)]
            self.stroke(arc+[(-.076,y,.0008)],.00072,'steel')
        self._notes(rng,[-.062+.008*i for i in range(18)],.105,lambda x,y:.012,True)

    def notebook(self,rng,large=False):
        from yibin_notebook import opened
        opened(self,rng,large)


def _in_use(f,x,y,z,row,col):
    """Leave empty seats between groups of belongings, with a fixed seed per desk."""
    rng = Random(f'classroom/{row}/{col}')
    def at(dx,dy=0.,angle=0.,dz=0.):
        return _PersonalItems(f,x+dx,y+dy,z+dz,angle)
    place = row,col
    if place in ((3,0),(2,2)):
        right = col==2
        at(-.306 if right else .325,-.012,.34 if right else -.364).backpack(right)

    # Keep the printed covers visible. One reader has tucked an exercise
    # book under the text, another has turned a book sideways to share.
    books = {(0,1):(.264,-.021,'rust'), (1,0):(-.337,.012,'ink'),
             (2,1):(.371,-.061,'textbook'), (3,1):(.364,.037,'jade'),
             (3,2):(-.372,-.029,'ink'), (4,0):(-.281,.008,'textbook')}
    if place in books:
        u,v,cover = books[place]
        height=0.
        if place==(3,1):
            pad=at(u-.032,v-.008,rng.uniform(-.15,.12))
            height=.009
            for dz in (.0006,height-.0006):
                pad.block(0,0,dz,.208,.282,.0012,'rust')
            pad.block(0,0,height/2,.205,.279,height-.0024,'page')
        if place==(2,1):
            at(.298,.134,rng.uniform(-.15,-.06)).pencil_case()
            angle=rng.uniform(-1.48,-1.26)
        else:
            angle=rng.uniform(-.31,.34)
        at(u,v,angle,height).volume(cover,rng.uniform(.016,.032))

    if place==(3,1):
        at(-.349,.025,rng.uniform(-.22,-.109)).notebook(rng,large=True)
        at(-.096,.041,rng.uniform(-1.43,-1.13)).pen('strap')
        at(.109,-.102,rng.uniform(-.74,.32)).bottle('enameled')
    elif place==(2,0):
        angle=rng.uniform(-.34,-.15)
        at(.272,.038,angle).spiral_pad(rng)
        at(.272,.038,angle+1.03,.01224).pen('blue')
    elif place==(4,1):
        at(-.269,-.014,rng.uniform(.16,.33)).notebook(rng)
        at(-.314,.166,rng.uniform(-.17,.07)).pen('red')
        at(.448,-.047,rng.uniform(-.41,.86)).takeaway()
    elif place==(1,2):
        at(.256,.03,rng.uniform(.04,.19)).notebook(rng)
    elif place==(1,0):
        at(-.124,-.117,rng.uniform(-1.34,.94)).bottle('cap')
    if (row+2*col)%4==1:
        at(-.29,.02,rng.uniform(-.093,.093),-.1465).volume(
            rng.choice(('jade','ink','rust','textbook')),rng.uniform(.014,.026))


def _desk_tube(f,start,end,r,n=18,plug=False):
    """Smooth rolled steel with separate flat end normals, in the close room."""
    from mathutils import Vector
    p,q = Vector(f.pt(*start)),Vector(f.pt(*end))
    axis = (q-p).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    ring = [r*(u*cos(2*pi*i/n)+v*sin(2*pi*i/n)) for i in range(n)]
    quads = [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    if plug and hasattr(f.b,'print_uv'):
        # One favoured handhold per back. Round the wear over the top and
        # down the side facing the next row. The other tubes retain their
        # metric UVs, far outside this unit-radius patch.
        use = Random(f'grip/{p.x:.4f}/{p.y:.4f}/{p.z:.4f}')
        length = (q-p).length
        grip = use.choice((.25,.75))*length+use.uniform(-.113,.113)
        span = use.uniform(.092,.213)
        turn = use.uniform(.12,.92)
        shoulder = Vector((f.y*sin(turn),-f.x*sin(turn),cos(turn)))
        age = use.uniform(.06,.76)
        uv = [((s-grip)/span,age+1.24*(1.-d.dot(shoulder)/r))
              for s in (0.,length) for d in ring]
        for i,face in enumerate(quads):
            f.b.print_uv[len(f.b.f)+i] = [uv[j] for j in face]
    f.b.mesh([c+d for c in (p,q) for d in ring],quads,'room_desk_tube')
    # Keep the cap vertices apart from the barrel. Sharing them with a
    # smooth polygon would bend the highlights along the entire length.
    for c,sign in ((p,-1),(q,1)):
        edge = [c+d for d in ring]
        if sign<0:
            edge.reverse()
        if plug:
            lip = [a+sign*.001*axis for a in edge]
            cap = [c+.89*(a-c)+sign*.003*axis for a in edge]
            f.b.mesh(edge+lip+cap,quads+[tuple(i+n for i in face) for face in quads],
                     'room_gasket')
            edge = cap
        f.b.face(edge,'room_gasket' if plug else 'room_desk_tube')


def _rail_wear(f,u,y,z,rng):
    """A tapered scratch follows a short arc across the powder coat."""
    angle = rng.uniform(.11,1.28)
    turn = rng.uniform(-.39,.39)
    length = rng.uniform(.006,.031)
    width = rng.uniform(.019,.051)
    points = []
    for t,scale in ((0.,.09),(.28,.84),(.63,1.),(.87,.41),(1.,.15)):
        a = angle+t*turn+rng.uniform(-.014,.014)
        for side in (-1,1):
            theta = a+side*scale*width
            points.append(f.pt(u+t*length,y+.02104*cos(theta),z+.02104*sin(theta)))
    f.b.mesh(points,[(i,i+2,i+3,i+1) for i in range(0,len(points)-2,2)],'room_desk_nick')


def _rail_bolt(f,u,y,z,cover=0.):
    """Chamfered socket head or its fitted push-on cover."""
    n = 18
    r = cover or .009
    points = [f.pt(u+rad*cos(2*pi*i/n),y+dep,z+rad*sin(2*pi*i/n))
              for dep,rad in ((-.01,r),(-.0016,r),(0.,.82*r)) for i in range(n)]
    faces = [tuple(reversed(range(n))),tuple(range(2*n,3*n))]
    for start in (0,n):
        for i in range(n):
            a,b = start+i,start+(i+1)%n
            faces.append((a,b,b+n,a+n))
    f.b.mesh(points,faces,'room_gasket' if cover else 'room_latch')
    if not cover:
        f.b.face([f.pt(u+.0028*cos(i*pi/3),y+.0001,z+.0028*sin(i*pi/3))
                  for i in range(6)],'room_rail')


def _reading_desk(f,x,y,z,w,rng,row,col):
    """Two separately edged tops and a braced steel bench, in the close room."""
    cuts = rng.sample(range(4),2)
    for i,s in enumerate((-1,1)):
        u = x+s*w*.25
        _desk_leaf(f,u,y,z+.728,w*.5-.003,.423,.031,rng.uniform(.011,.037),'room_ash'+str(cuts[i]))
    f.box(x,y,z+.722,w-.065,.143,.016,'room_steel')
    f.box(x,y-.167,z+.574,w-.104,.021,.167,'room_edge')
    f.box(x,y+.012,z+.604,w-.073,.378,.017,'room_ash'+str(cuts[1]))
    f.box(x,y+.201,z+.604,w-.075,.006,.014,'room_edge')
    f.box(x,y+.007,z+.662,.014,.33,.123,'room_steel')
    f.box(x,y-.164,z+.48,w-.099,.041,.039,'room_steel')
    _desk_leaf(f,x,y+.412,z+.421,w-.09,.343,.033,.042,'room_edge')
    if hasattr(f.b,'print_uv'):
        # Upright grain follows the inclined back. A world projection would
        # give every row in a bank the same section of the same log.
        back = _veneer_cut(Random(f'back/{x:.4f}/{y:.4f}/{z:.4f}'))
        side = (w-.095)*.5
        rise = (.359**2+.067**2)**.5
        f.b.print_uv[len(f.b.f)] = [back(u,v-.24) for u,v in
                                    ((-side,0.),(side,0.),(side,rise),(-side,rise))]
    f.sheet(x,y+.642,z+.624,w-.095,.359,'room_ash'+str(cuts[0]),-.067)
    half = w*.5-.018
    _desk_tube(f,(x-half,y+.638,z+.807),(x+half,y+.638,z+.807),.021,32,plug=True)
    for s in (-1,0,1):
        u = x+s*(w*.5-.046)
        _desk_tube(f,(u,y+.563,z+.418),(u,y+.638,z+.802),.024,22)
    for s in (-1,1):
        u = x+s*(w*.5-.061)
        _desk_tube(f,(u,y-.019,z+.049),(u,y+.021,z+.728),.033)
        _desk_tube(f,(u,y+.404,z+.049),(u,y+.404,z+.432),.029)
        _desk_tube(f,(u,y+.017,z+.409),(u,y+.587,z+.409),.026,22)
        _desk_tube(f,(u,y-.151,z+.696),(u,y+.105,z+.696),.033,24)
        _desk_tube(f,(u,y-.193,z+.037),(u,y+.572,z+.037),.031)
        for dy in (-.187,.55):
            f.box(u,y+dy,z+.013,.079,.101,.026,'room_gasket')
            f.b.cylinder(f.pt(u,y+dy,z+.07),.014,.012,'room_latch',n=12)
        for dy,dz in ((.018,.699),(.396,.413)):
            f.line((u, y+dy,z+dz),(u+s*.038,y+dy,z+dz),.016,'room_latch',18)
    # Most of the melamine survives intact. Localised losses follow the
    # vertical flat of the edge band, 0.05 mm above it. Taper the wear down
    # to two points rather than drawing a row of rectangular chips.
    edge=Random(f'band/{row}/{col}')
    for _ in range(rng.randint(1,5)):
        sign=rng.choice((-1,1))
        u=x+sign*rng.uniform(.065,w*.5-.067)
        span=rng.uniform(.008,.043)
        h=z+rng.uniform(.738,.75)
        scale=rng.uniform(.001,.004)
        mat=rng.choice(('room_scuff','room_edgewear'))
        if edge.random()>.286:continue
        q=edge.uniform(-.003,.003)
        pts=[]
        for k in range(7):
            t=k/6
            center=h+q*t+edge.uniform(-.0007,.0007)
            r=scale*sin(pi*t)*edge.uniform(.13,.71)+.00003
            pts.extend(f.pt(u+span*(t-.5),y+.21155,center+s*r) for s in (-1,1))
        f.b.mesh(pts,[(i,i+2,i+3,i+1) for i in range(0,12,2)],mat)
    # Three distinct marks: a narrow arc, a scratch with a break, and an
    # abandoned pen test. The other tops carry no drawn marks. All ink
    # is contained in the flat area of one board, clear of the joint.
    if (row,col) in ((1,1),(2,0),(4,2)):
        u=x+(-.325 if col else .309)*w
        if col==1:
            path=[(.008+.032*cos(-1.47+i*.117),.109+.032*sin(-1.47+i*.117)) for i in range(26)]
        elif col==0:
            path=[(t*.063,.164-t*.021+.001*sin(t*4)) for t in (0,.13,.31,.33,.49,.72,.83,.97)]
        else:
            path=[(.0012*i+.0036*sin(i*.62),.162+.0051*cos(i*.62+.1)) for i in range(31)]
        for j,((x1,y1),(x2,y2)) in enumerate(zip(path,path[1:])):
            if col==0 and j in (2,3):continue
            dx,dy=x2-x1,y2-y1
            r=edge.uniform(.00014,.00036)/max(.0001,(dx*dx+dy*dy)**.5)
            a,b=dy*r,-dx*r
            f.b.face([f.pt(u+i,y+k,z+.75906) for i,k in
                      ((x1-a,y1-b),(x2-a,y2-b),(x2+a,y2+b),(x1+a,y1+b))],'room_pencil')
    wear = Random(f'rail/{row}/{col}')
    _rail_bolt(f,x,y+.666,z+.803)
    for s in (-1,1):
        cover = rng.uniform(.0096,.011) if rng.random()<.54 else 0.
        _rail_bolt(f,x+s*(w*.5-.046),y+.666,z+.803,cover)
        if rng.random()<.75:
            u = x+rng.uniform(.071,.401)*s
            if wear.random()<.52:
                _rail_wear(f,u,y+.638,z+.807,wear)
    _in_use(f,x,y,z+.759,row,col)


def _door_trim(f,x,y,z):
    """Recess the closed leaf between planted stops and a mitred architrave."""
    # The structural core is behind this door. Do not imply an open passage.
    f.box(x,y+.038,z+1.142,1.144,.083,2.284,'room_gasket')
    f.box(x,y+.094,z+1.102,.963,.043,2.182,'room_timber')
    for sign in (-1,1):
        u = x+sign*.527
        f.box(u,y+.081,z+1.126,.083,.142,2.252,'room_reveal')
        f.box(u,y+.154,z+1.126,.069,.014,2.252,'room_edge')
        f.box(u+sign*.038,y+.085,z+1.126,.013,.107,2.252,'room_oak')
        f.box(u-sign*.035,y+.144,z+1.126,.009,.024,2.25,'room_gasket')
    f.box(x,y+.085,z+2.239,1.12,.134,.08,'room_reveal')
    f.box(x,y+.155,z+2.239,1.127,.014,.072,'room_edge')
    f.box(x,y+.125,z+.089,.947,.017,.127,'steel')
    f.box(x,y+.119,z+1.633,.403,.019,.654,'room_latch')
    f.box(x,y+.131,z+1.633,.381,.009,.635,'room_rail')
    f.sheet(x,y+.138,z+1.633,.351,.597,'room_guide')
    f.sheet(x,y+.142,z+1.633,.351,.597,'glass_room2')
    for h in (.245,1.119,2.019):
        f.b.cylinder(f.pt(x-.48,y+.146,z+h),.014,.127,'room_latch',n=9)
    f.box(x+.389,y+.126,z+1.016,.061,.023,.162,'room_latch')
    f.line((x+.389,y+.121,z+1.052),(x+.389,y+.193,z+1.052),.021,'room_latch',10)
    f.line((x+.389,y+.193,z+1.052),(x+.253,y+.193,z+1.052),.016,'room_latch',10)
    f.line((x+.389,y+.135,z+.972),(x+.389,y+.143,z+.972),.013,'room_rail',8)
    f.box(x+.812,y+.018,z+1.283,.141,.037,.092,'room_ceiling')
    for j in (-1,0,1):
        f.box(x+.812+j*.039,y+.041,z+1.283,.035,.018,.065,'white')


def _media_wall(f,c,y,z,bw,depth):
    """Close classroom fittings, all in the local whiteboard plane."""
    from yibin_classroom import SPEAKER_OFFSET
    # Two recessed speaker grilles with a rim, a faint driver behind the
    # perforations and the short cable returning to a painted wireway. The
    # shallow enclosures leave the adjacent clock visible from the side.
    for s in (-1,1):
        u = c+s*bw*SPEAKER_OFFSET
        f.box(u,y+.1365,z+2.741,.261,.125,.317,'room_ceiling')
        f.sheet(u,y+.1995,z+2.741,.209,.252,'room_shade0')
        f.box(u,y+.2045,z+2.741,.215,.009,.256,'room_marker')
        for h,r in ((2.706,.075),(2.817,.028)):
            f.line((u,y+.209,z+h),(u,y+.212,z+h),r,'room_graphite',20)
            f.line((u,y+.211,z+h),(u,y+.213,z+h),r*.57,'room_marker',16)
        for j in range(25):
            f.sheet(u,y+.215,z+2.741+(j-12)*.0097,.207,.0046,'room_shade0')
        for sign in (-1,1):
            f.box(u+sign*.108,y+.209,z+2.741,.009,.017,.26,'room_ceiling')
        f.box(u,y+.214,z+2.623,.032,.009,.012,'room_rail')
        f.box(u,y+.13,z+3.014,.079,.112,.081,'room_chalk_rim')
        # Slide rail end stops, return channels, nylon bearings and fasteners.
        u = c+s*bw*.5
        for h in (1.103,2.348):
            f.box(u,y+.175,z+h,.056,.146,.062,'room_steel')
            f.line((u,y+.244,z+h),(u,y+.253,z+h),.008,'room_latch',7)
        u = c+s*bw*.25
        f.box(u,y+.208,z+1.714,.009,.006,1.214,'room_rail')
        for h in (1.148,2.301):
            f.box(u,y+.213,z+h,.045,.037,.036,'room_latch')
            f.line((u,y+.231,z+h),(u,y+.237,z+h),.007,'room_rail',7)
    f.box(c,y+.23,z+2.336,bw-.04,.021,.013,'room_rail')
    f.box(c,y+.249,z+1.121,bw-.02,.023,.011,'room_chalk_rim')
    # Short-throw unit, slotted inlet, controls and tilt joint.
    f.box(c,y+.113,z+2.61,.177,.081,.243,'room_chalk_rim')
    f.box(c,y+.421,z+2.622,.107,.337,.045,'room_ceiling')
    f.line((c-.062,y+.527,z+2.607),(c+.062,y+.527,z+2.607),.037,'steel',12)
    f.box(c,y+.55,z+2.566,.409,.333,.038,'room_ceiling')
    f.box(c,y+.711,z+2.498,.365,.007,.071,'room_chalk_rim')
    for j in range(17):
        f.box(c-.164+j*.011,y+.716,z+2.497,.004,.006,.051,'room_gasket')
    f.box(c+.105,y+.715,z+2.497,.115,.012,.066,'white')
    f.box(c+.121,y+.723,z+2.49,.023,.005,.011,'room_jade')
    for j in range(8):
        f.box(c-.197,y+.449+j*.023,z+2.501,.008,.013,.053,'room_steel')
    f.line((c+.104,y+.548,z+2.448),(c+.104,y+.548,z+2.424),.041,'room_steel',16)
    f.line((c+.104,y+.548,z+2.424),(c+.104,y+.548,z+2.422),.031,'room_ink',16)
    lead = [(c-.09,y+.391,z+2.539),(c-.126,y+.315,z+2.501),
            (c-.117,y+.202,z+2.498),(c-.056,y+.13,z+2.559)]
    for a,b in zip(lead,lead[1:]):
        f.line(a,b,.008,'room_rail',6)
    from yibin_classroom import notice
    notice(f,c+2.429,y,z+1.566)
    # Marker remains on the right-hand panel after a partially erased plot.
    # Piecewise strokes sit on the board, preserving the gap between leaves.
    def mark(points,mat='room_marker',r=.0033):
        for a,b in zip(points,points[1:]):
            f.line((c+a[0],y+.164,z+a[1]),(c+b[0],y+.164,z+b[1]),r,mat,4)
    mark([(1.153,1.48),(1.143,1.988),(1.122,1.95)])
    mark([(1.143,1.988),(1.168,1.95)])
    mark([(1.058,1.713),(1.873,1.718),(1.839,1.742)])
    mark([(1.873,1.718),(1.839,1.694)])
    mark([(1.15+k*.022,1.72+.204*sin(.226*k)*(.997-.012*k)) for k in range(31)],
         'room_ink',.0042)
    for k in range(5):
        mark([(1.30,1.75+k*.032),(1.30,1.764+k*.032)],'room_margins',.003)
    mark([(1.81,1.661),(1.85,1.614)])
    mark([(1.851,1.657),(1.808,1.617)])
    mark([(1.068,1.979),(1.091,1.939),(1.116,1.976),(1.079,1.903)])
    # Discontinuous residue on the left panel above the tray.
    rng = Random(55)
    for v in (1.492,1.663,1.915,2.061):
        for k in range(7):
            if rng.random()<.41:
                continue
            u = -1.837+.091*k
            mark([(u+j*.012,v+rng.uniform(-.009,.026)) for j in range(5)],
                 'room_trace',rng.uniform(.002,.004))


def _blind(f,floor,top):
    """A neighbouring roller, bottom bar, narrow fabric seams and pull chain."""
    # Between the two existing shades on the fourth floor Zaoqing A glazing.
    u = 5.88675
    bottom = floor+2.962
    f.sheet(u,-.514,(bottom+top)/2,2.112,top-bottom,'room_shade3')
    f.box(u,-.514,bottom,2.111,.044,.036,'room_guide')
    f.box(u,-.519,top-.093,2.136,.137,.125,'room_ceiling')
    for s in (-1,1):
        f.sheet(u+s*1.042,-.521,(bottom+top)/2,.008,top-bottom,'room_shade1')
        f.line((u+1.061+s*.013,-.548,top-.116),(u+1.061+s*.014,-.548,floor+1.486),
               .003,'room_shade1',5)
    f.box(u+1.061,-.548,floor+1.482,.037,.017,.057,'room_latch')


def _classroom(f,x,w,start,depth,floor,rng,detailed=False):
    """Rotate furnishings so daylight falls from the students' left.

    School photograph https://www.cdtu.edu.cn/info/1385/22140.htm and
    https://m.thepaper.cn/newsDetail_forward_9604330 show the board, short
    throw projector and fixed desks. Assignment to a wing is an estimate.
    """
    # Rotate the local wall frame one quarter turn. Aisles run parallel to
    # the glazing. The original door stays on the corridor wall near the front.
    front = -w*.5
    center = -f.r-start+depth*.5
    f = type(f)(f.b,depth,x,f.a+pi*.5)
    bw = min(depth*.643,4.55)
    f.box(center,front+.115,floor+1.718,bw,.081,1.263,'silver')
    for i in range(4):
        u = center+bw*((i+.5)/4-.5)
        d = front+(.2 if i in (1,2) else .16)
        f.sheet(u,d,floor+1.719,bw*.25-.039,1.19,'room_chalk')
    f.box(center,front+.174,floor+1.103,bw+.036,.171,.047,'silver')
    if not f.lod:
        for s in (-1,0,1):
            f.box(center+s*bw*.25,front+.181,floor+1.715,.027,.055,1.218,'silver')
        for s in (-1,1):
            f.box(center+s*.039,front+.225,floor+1.381,.016,.052,.193,'steel')
    if not f.lod:
        # Small wall-mounted speakers flank the board in the school photos.
        if not detailed:
            for s in (-1,1):
                u = center+s*depth*.385
                f.box(u,front+.171,floor+2.741,.261,.201,.317,'room_ceiling')
                f.sheet(u,front+.274,floor+2.741,.209,.252,'room_shade0')
        f.box(center,front+.107,floor+2.793,.034,.068,.458,'silver')
        f.box(center,front+.107,floor+3.017,bw+.352,.068,.047,'silver')
    f.box(center,front+.31,floor+2.591,.087,.483,.091,'silver')
    f.box(center,front+.549,floor+2.518,.393,.321,.125,'white')
    f.box(center+.104,front+.549,floor+2.451,.096,.081,.014,'room_rail')
    if w>5.8 and depth>4:
        u = center-.303*bw
        f.box(u,front+1.11,floor+.524,.813,.493,1.048,'room_chair')
        f.box(u,front+1.11,floor+1.026,1.03,.612,.264,'silver')
        f.box(u,front+1.422,floor+1.063,.562,.021,.144,'room_orange')
        f.box(u,front+1.11,floor+.049,.924,.555,.098,'room_base')
    if detailed:
        # The board floats a little proud of a painted partition. The rail
        # ends, holders and clips interrupt its contact shadow.
        f.sheet(center,front+.074,floor+1.996,depth-.03,3.94,'room_wash')
        _media_wall(f,center,front,floor,bw,depth)
        from yibin_classroom import front as fit_media_wall
        fit_media_wall(f,center,front,floor,depth,bw)
        for sign in (-1,1):
            u = center+sign*(bw*.5-.064)
            for v in (1.134,2.314):
                f.line((u,front+.146,floor+v),(u,front+.18,floor+v),.011,'room_latch',7)
            f.box(u,front+.117,floor+1.031,.068,.09,.091,'room_latch')
        if w>5.8 and depth>4:
            u = center-.303*bw
            f.box(u,front+1.363,floor+.518,.691,.015,.625,'room_gasket')
            f.box(u,front+1.379,floor+.518,.677,.022,.609,'room_chair')
            f.box(u+.258,front+1.397,floor+.711,.081,.018,.022,'room_latch')
            for k in range(6):
                f.sheet(u-.124,front+1.391,floor+.312+.024*k,.306,.008,'room_gasket')
            f.box(u,front+1.413,floor+.928,.813,.029,.041,'room_gasket')
            f.box(u,front+1.106,floor+1.168,1.045,.635,.039,'room_edge')
            f.b.cylinder(f.pt(u+.323,front+1.073,floor+1.191),.046,.012,'room_gasket',n=12)
        for i,cap in enumerate(('room_ink','room_red','room_rail')):
            u = center+bw*.254+i*.181
            f.line((u,front+.234,floor+1.137),(u+.11,front+.234,floor+1.137),.01,'white',8)
            f.line((u+.109,front+.234,floor+1.137),(u+.143,front+.234,floor+1.137),.012,cap,8)
        f.box(center-.51,front+.217,floor+1.149,.146,.069,.043,'room_shade2')
        f.box(center-.51,front+.217,floor+1.169,.147,.071,.016,'room_ink')
        f.box(center,front+.179,floor+2.352,bw+.033,.102,.024,'room_latch')
    cols = 3 if depth>5.77 else 2
    # The film mesh simplifies rows seen through glass at a distance.
    rows = max(1,min(5 if not f.lod else 3,int(w-2.7)))
    for i in range(rows):
        y = front+2.33+max(0.,w-3.85)*i/max(1,rows-1)
        for j in range(cols):
            tx = center+depth*.901*((j+.5)/cols-.5)
            span = min(depth*.653/cols,1.62)
            if detailed:
                _reading_desk(f,tx,y,floor,span,rng,i,j)
            else:
                _table(f,tx,y,floor,span,not f.lod,rng)


def _turned(f,x,y,angle):
    """Return a wall frame and its u coordinate at the pivot (x,y)."""
    c,s = cos(angle),sin(angle)
    v = f.r+y
    return type(f)(f.b,f.length,v*c-x*s,f.a-angle),x*c+v*s


def _link_door(f,x,w,rear,floor,top,angle):
    """Two thin walls enclose the existing core. Each leaf swings into its room."""
    door = x-w*.32
    # Keep the original jamb centres and stop the skirting at the opening.
    for a,b in ((x-w/2,door-.56),(door+.56,x+w/2)):
        f.box((a+b)/2,rear-.041,(floor+top)/2,b-a,.082,top-floor,'room_paint')
        f.box((a+b)/2,rear+.018,floor+.057,b-a,.036,.114,'room_base')
    f.box(door,rear-.041,(floor+2.27+top)/2,1.12,.082,top-floor-2.27,'room_paint')
    for sign in (-1,1):
        f.box(door+sign*.526,rear,floor+1.093,.068,.164,2.186,'room_base')
    f.box(door,rear,floor+2.228,1.12,.164,.084,'room_base')
    # A single pivot moves both sides of the hardware and the glazed light.
    leaf,u = _turned(f,door-.486,rear+.084,angle)
    if not f.lod:
        for h in (.24,1.11,1.97):
            leaf.line((u,0,floor+h-.064),(u,0,floor+h+.064),.011,'silver',8)
    for h,t in ((.664,1.30),(2.063,.222)):
        leaf.box(u+.4875,-.026,floor+h,.975,.052,t,'room_timber')
    for sign in (-1,1):
        leaf.box(u+.4875+sign*.343,-.026,floor+1.633,.289,.052,.638,'room_timber')
        leaf.box(u+.4875+sign*.191,-.026,floor+1.633,.015,.061,.638,'room_chair')
        leaf.box(u+.4875,-.026,floor+1.633+sign*.312,.367,.061,.014,'room_chair')
        if not f.lod:
            leaf.box(u+.874,-.026+sign*.037,floor+1.016,.064,.022,.175,'frame')
            leaf.box(u+.874,-.026+sign*.077,floor+1.05,.039,.068,.038,'silver')
            leaf.box(u+.818,-.026+sign*.118,floor+1.05,.138,.023,.024,'silver')
    leaf.sheet(u+.4875,-.026,floor+1.633,.367,.61,'glass_room2')


def _link_tables(f,x,w,start,depth,floor,rng):
    """Movable study tables on either side of the structural pier.

    The study use and orientation are estimates. Loose seat dimensions use
    the 400 x 360 mm example in Y46. The fixed classroom rows stay in place.
    """
    for sign in (-1,1):
        # Preserve the aisle in front of the filing shelves and the door arc.
        tx = x+sign*w*.247
        y = start-depth*.44
        table,u = _turned(f,tx,y,rng.choice((0,pi/2,pi,-pi/2)))
        table.box(u,0,floor+.737,1.30,.665,.028,'room_timber')
        for side in (-1,1):
            for end in (-1,1):
                table.box(u+.583*side,.271*end,floor+.3615,.046,.046,.723,'room_rail')
        if rng.random()<.42:
            table.box(u+rng.uniform(-.39,.39),.04,floor+.775,.304,.216,.048,'room_shade0')
        # Some seats have been pulled back or turned to face a neighbour.
        facing = rng.random()<.42
        for side in (-1,1):
            offset = -1 if side<0 and facing else 1
            pull = rng.uniform(.39,.685)
            turn = rng.uniform(-.35,.35) if pull>.49 else rng.uniform(-.09,.09)
            chair,c = _turned(table,u+side*.316,offset*pull,turn+(pi if offset<0 else 0))
            chair.box(c,0,floor+.391,.40,.36,.018,'room_timber')
            chair.box(c,.173,floor+.71,.40,.018,.17,'room_timber')
            for end in (-1,1):
                dx = c+end*.166
                chair.box(dx,.154,floor+.393,.027,.027,.786,'room_rail')
                chair.box(dx,-.147,floor+.191,.027,.027,.382,'room_rail')


def room(f,x,w,start,depth,z0,pitch,rng,office=False,detailed=False,study=False):
    """Set dressing in the actual space between windows and a recessed core."""
    rear = start-depth
    if w<1.45 or depth<1.24:
        return
    # The bridge caller supplies a .33 m slab centred on z0 and a shallower
    # reveal. Elsewhere the floor surface is .092 m above the level datum.
    floor = z0+(.165 if start>-.2 else .092)
    top = z0+pitch-.122
    # The teaching links have openings in their two corridor walls.
    if not study:
        f.box(x,rear+.018,floor+.057,w,.036,.114,'room_base')
    if not f.lod:
        for sign in (-1,1):
            f.box(x+sign*(w*.5-.083),start-depth*.5,floor+.057,.022,depth,.114,'room_base')
    f.box(x+w/2,rear+depth*.5,(floor+top)*.5,.146,depth+.053,top-floor,'room_paint')
    f.box(x,start-depth*.52,top-.107,w,.263,.225,'room_ceiling')
    on = rng.random()<(.625 if office else .403)
    lamp = 'room_led'+str(rng.randrange(2)) if on else 'room_shade0'
    # Pairs of linear luminaires hang from the exposed ceiling track.
    for j in ((-1,1) if office or f.lod else (-1,0,1)):
        for k in ((.265,.73) if depth>4 else (.5,)):
            u = x+j*.293*w
            y = start-depth*k
            length = min(w*.356,1.514)
            drop = min(.68,pitch*.159)
            if detailed and not f.lod and not office:
                from yibin_luminaires import pendant
                pendant(f,u,y,top,drop,length)
            else:
                f.box(u,y,top-drop,length,.213,.061,'room_ceiling')
                f.box(u,y,top-drop-.039,length-.05,.194,.021,lamp)
                for s in (-1,1):
                    f.sheet(u+s*length*.38,y,top-drop*.5,.02,drop,'silver')
    if not office and not f.lod:
        for k in (.265,.73):
            f.box(x,start-depth*k,top-.19,w-.08,.045,.037,'silver')
    if w<3.4 or depth<2.38:
        return
    door_x = x-w*.32
    if study:
        # The open timber door in the Y23 computer-room photo (674.jpg)
        # informs the finish. The angles and use of each bay are inferred.
        # Opening a door must not reshuffle the furniture or cabinet contents.
        hinge = Random(f'hinge/{f.length}/{f.a}/{z0:.3f}/{x:.3f}')
        angle = hinge.uniform(.72,1.55) if hinge.random()<(.59 if on else .16) else 0.
        _link_door(f,x,w,rear,floor,top,angle)
    elif detailed:
        _laminates(f.b)
        _study_finishes(f.b)
        _door_trim(f,door_x,rear,floor)
        _blind(f,floor,top)
        from yibin_classroom import windows
        windows(f,x,w,start,floor,top)
    else:
        f.box(door_x,rear+.053,floor+1.135,1.12,.137,2.27,'room_base')
        f.box(door_x,rear+.142,floor+1.127,.975,.063,2.16,'room_timber')
        f.box(door_x,rear+.179,floor+1.645,.422,.034,.669,'room_chair')
        f.sheet(door_x,rear+.197,floor+1.645,.373,.619,'room_guide')
        f.sheet(door_x,rear+.201,floor+1.645,.368,.614,'glass_room2')
        if not f.lod:
            f.box(door_x+.389,rear+.183,floor+1.016,.064,.023,.175,'frame')
            f.box(door_x+.389,rear+.221,floor+1.05,.039,.067,.038,'silver')
            f.box(door_x+.334,rear+.251,floor+1.05,.138,.027,.024,'silver')
            f.sheet(door_x,rear+.178,floor+.16,.95,.148,'silver')
    if not office and depth>3.86 and w>4.55:
        _classroom(f,x,w,start,depth,floor,rng,detailed)
        return
    xb,wb = x+w*.116,w*.482
    if not office:
        f.box(xb,rear+.055,floor+1.806,wb,.152,1.483,'room_chalk_rim')
        f.sheet(xb,rear+.142,floor+1.813,wb-.127,1.391,'room_chalk')
    else:
        f.box(xb,rear+.317,floor+.977,wb,.602,1.954,'room_pinboard')
        for j in range(3):
            f.box(xb,rear+.629,floor+.47*(1+j),wb,.103,.058,'room_timber')
        f.box(xb,rear+.621,floor+.974,.075,.123,1.941,'room_timber')
    # Stagger the storage height and set binders into the cabinet recesses.
    if office and wb>1.42:
        for shelf in (0,1,2):
            if rng.random()<.37:
                continue
            count = rng.randrange(3,8)
            start_x = xb+(-.4 if shelf%2 else .04)*wb
            for j in range(count):
                binder = rng.uniform(.26,.37)
                f.box(start_x+j*.082,rear+.666,floor+.09+.468*shelf+binder*.5,
                      .072,.157,binder,rng.choice(('room_chair','room_guide','room_shade1')))
    if depth<3.86:
        return
    if study:
        _link_tables(f,x,w,start,depth,floor,rng)
        return
    rows = 1 if office else 2
    cols = 2 if w<7.15 else 3
    for i in range(rows):
        for j in range(cols):
            if office and j==0 and rng.random()<.61:
                continue
            tx = x+w*.78*((j+.5)/cols-.5)
            y = start-depth*(.4 if office else .294+i*.324)
            _table(f,tx,y,floor,min(w*.62/cols,1.54),not f.lod,rng)


def floor_zone(f,side,z,pitch,depth,seed,*,start=-.35,office=False,gap=0.,study=False):
    """Trim side rooms so corners remain buildable and passages stay open."""
    border = max(.325,-start) if not side%2 else max(depth-start+.055,1.564)
    length = f.length-2*border
    if length<2.4 or depth<1.32:
        return
    if isinstance(gap,tuple):
        # An off-centre passage given as (centre, width).
        c,cw = gap
        zones = [((lo+hi)/2,hi-lo) for lo,hi in ((-length/2,c-cw/2),(c+cw/2,length/2))
                 if hi-lo>2.4]
    else:
        zones = [(0.,length)] if gap<=0 else [(s*(length+gap)/4,(length-gap)/2) for s in (-1,1)]
    for middle,section in zones:
        n = max(1,round(section/7.98))
        w = section/n
        f.box(middle-section*.5,start-depth*.5,z+pitch*.5,.137,depth,pitch-.134,'room_paint')
        for i in range(n):
            rng = Random(f'{seed}/{side}/{z}/{middle}/{i}')
            # Limit the furniture workshop detail to one representative
            # classroom in Zaoqing A, front wing, fourth storey (site seed 103).
            detailed = (f.lod==0 and not office and side==0 and seed==103 and
                        i==n//2 and abs(z-3*pitch)<.001)
            room(f,middle+w*(i+.5-n/2),w,start,depth,z,pitch,rng,office,detailed,study)


def frame_trim(f,x,dep,z,w,h):
    for s in (-1,1):
        f.box(x+s*w*.487,dep+.04,z,.049,.094,h,'room_gasket')
        f.box(x,dep+.047,z+s*(h*.5-.024),w,.091,.044,'frame')
    f.box(x,dep*.437,z-h*.5-.027,w+.091,-dep+.195,.074,'room_flash')
    f.box(x,.089,z-h*.5-.066,w+.105,.059,.077,'room_course')


def riser(f,x,height,pitch,*,drop=2.936):
    """Downpipe with stand-off anchors, elbows, clamp bands and cable raceway."""
    if f.lod>=2:
        return
    # At the open arcade, turn in under the soffit before dropping to grade.
    bottom = pitch+.147
    f.line((x,.143,bottom),(x,.143,height+.229),.069,'room_flash',8)
    f.line((x,.143,height+.21),(x,-.38,height+.261),.066,'steel',7)
    f.line((x,.143,bottom),(x,-.119,pitch-.178),.069,'room_flash',8)
    xc = max(-f.length*.5+3.399,min(f.length*.5-3.399,x))
    f.line((x,-.119,pitch-.178),(xc,-drop,pitch-.216),.069,'room_flash',8)
    f.line((xc,-drop,pitch-.216),(xc,-drop,.247),.069,'room_flash',8)
    f.line((xc,-drop,.252),(xc,.173-drop,.131),.068,'steel',8)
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


def _lake_palette(b):
    """Powder-coated perforated sheets and deeper solid folded returns."""
    b.define('lake_trim','#f2b953',.394,.21)
    b.define('lake_fascia','#394453',.427,.24)
    plate = b.define('lake_screen','#eab359',.49,.15)
    if b.lod>=2 or not getattr(plate,'node_tree',None):
        return
    p = next((n for n in plate.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not p or p.inputs['Alpha'].is_linked:
        return
    # A diagonal punched grid on a single sheet. The small holes, pitch
    # and open area are estimates from the close-up, not survey dimensions.
    from lookdev import Graph
    g = Graph(plate.node_tree)
    uv = g.node('TexCoord',-1290,250,'冲孔板米制坐标').outputs['UV']
    radius = []
    for sign in (-1,1):
        y = 198+sign*178
        axis = g.vec('DOT_PRODUCT',uv,(17.,sign*17.,0.),-1086,y)
        cell = g.op('FRACT',axis,0.,-873,y)
        delta = g.op('SUBTRACT',cell,.5,-682,y)
        radius.append(g.op('MULTIPLY',delta,delta,-497,y))
    d2 = g.op('ADD',*radius,-308,231)
    g.set(p.inputs['Alpha'],g.remap(d2,.036,.068,0.,1.,-113,238,'错列圆孔'))


def _lake_panel(f,u,width,z,height,out):
    """Single gold perforated panel, held between the folded metal jambs."""
    f.sheet(u,out,z,width-.042,height,'lake_screen')
    if not f.lod:
        for side in (-1,1):
            f.box(u+side*(width*.5-.041),out+.005,z,.043,.029,height,'lake_trim')
        f.box(u,out-.038,z-.19*height,width,.052,.037,'lake_trim')


def _lake_divisions(width,course,wide):
    # The straight end view shows narrow white piers interleaved with
    # windows of two widths and perforated screens, often in pairs.
    # Keep the same sequence in the sealed web mesh and both film meshes.
    sizes = {'p':.61,'w':1.08,'W':1.91,'s':1.21,'G':5.42}
    groups = ('wpwsw','swwps','wpWss','wspws','pwsW','sswsw')
    count = max(1,round(width/5.42))
    order = [groups[(i+course)%len(groups)] for i in range(count)]
    if wide is not None:
        order[int(count*wide)] = 'G'
    order = ''.join(order)
    scale = width/sum(sizes[key] for key in order)
    for key in order:
        yield key,sizes[key]*scale


def lake_band(f,x,width,z,step,rng,course=0,wide=None):
    """Dark perimeter reveals around the pale masonry and inset windows."""
    # Approximately 50 px of clear height per 70 px storey on the north end.
    hh = .777*step
    mid = z+step*.552
    clear = hh-.277
    f.box(x,-.069,z+.082*step,width,.538,.164*step,'cdtuf_panel')
    f.box(x,-.069,z+.97*step,width,.538,.06*step,'cdtuf_panel')
    for sign in (-1,1):
        f.box(x,-.054,mid+sign*hh*.5,width,.574,.275,'lake_fascia')
        f.box(x,.113,mid+sign*(clear*.5-.032),width,.39,.077,'lake_trim')
        f.box(x+sign*(width*.5-.076),-.061,mid,.152,.573,clear,'lake_fascia')
    a = x-width*.5+.155
    span = width-.31
    if f.lod>=2:
        f.sheet(x,-.267,mid,span,clear,'glass_dark')
    for key,pitch in _lake_divisions(span,course,wide):
        u = a+pitch*.5
        f.box(a,-.002,mid,.065,.641,clear,'lake_trim')
        a += pitch
        if key=='p':
            f.box(u,-.042,mid,pitch-.054,.559,clear,'cdtuf_panel')
            continue
        if key=='G':
            f.sheet(u,-.186,mid,pitch-.033,clear,'glass' if f.lod>=2 else 'glass_room2')
            f.grid(u,-.122,mid,pitch-.035,clear,5,1,'frame',.069)
            f.box(u,-.122,mid+clear*.327,pitch,.09,.061,'frame')
            continue
        if key=='s':
            _lake_panel(f,u,pitch,mid,clear,.275)
        if f.lod>=2:
            continue
        if key=='s':
            f.sheet(u,-.283,mid,pitch-.034,clear,'glass_room2')
        else:
            light(f,u,mid,pitch-.035,clear,-.283,rng)
            f.box(u,-.239,mid+clear*.232,pitch,.116,.064,'frame')
            f.box(u,-.245,mid-clear*.365,pitch,.121,.074,'frame')
            if key=='W':
                f.box(u,-.217,mid,.054,.138,clear,'frame')
    f.box(a,-.002,mid,.065,.641,clear,'lake_trim')


def _lake_base(f,step,opening=None):
    """Screen the end arcade only. Keep its existing recessed glazing."""
    span = f.length/7
    height = step-.327
    mid = .097+height*.5
    f.box(0,-.047,mid+height*.5+.034,f.length,.284,.132,'lake_trim')
    for i in range(7):
        x = span*(i-3)
        for offset in (-.33,.27):
            pitch = span*.197
            u = x+offset*span
            if opening and abs(u-opening[0])<opening[1]*.5+pitch*.5:
                # Leave the through-passage open (issue #4, photo 46).
                continue
            _lake_panel(f,u,pitch,mid,height,-.045)
            for sign in (-1,1):
                f.box(u+sign*pitch*.5,-.117,mid,.079,.281,height,'lake_trim')
            f.box(u,-.098,mid-height*.5,pitch,.248,.077,'lake_trim')


def _lake_curtain(f,x,width,bottom,height,rng):
    """The wider lights at the lake fold and its separate street return."""
    cols = max(3,round(width/1.29))
    rows = max(2,round(height/2.))
    f.grid(x,.143,bottom+height*.5,width,height,cols,rows,'room_guide',.084)
    for j in range(cols):
        u = x+width*((j+.5)/cols-.5)
        tint = 'glass' if f.lod>=2 else glass(rng.choice((0,1,1,2)))
        f.sheet(u,.066,bottom+height*.5,width/cols,height,tint)
    for sign in (-1,1):
        f.box(x+sign*width*.5,.047,bottom+height*.5,.251,.721,height,'cdtuf_panel')
        f.box(x,.05,bottom+height*(.5+sign*.5),width+.25,.731,.185,'cdtuf_panel')


def lakeside(f,side,z0,step,n,seed,exposed=None,opening=None,street_span=None):
    """Zhonghong, with one arrangement of openings across all three LODs."""
    _lake_palette(f.b)
    rng = Random(str(seed)+'lake'+str(side))
    length = f.length
    width,depth = (length,2*f.r) if side%2==0 else (2*f.r,length)
    north = min(width,depth)>30
    middle = not north and width>44
    south = not north and not middle
    tower = north and side==1 and n>=2
    end = north and side==2 and z0>1
    street = middle and side==2
    fascia = [(-length*.5,length*.5)]
    # The two-storey interruption in the long lake elevation is roughly
    # three fifths of the way from the south wing to the far corner (Y12/Y20).
    tower_x = -.157*length
    bay = length*.207
    for i in range(n):
        z = z0+i*step
        left,right = -length*.5,length*.5
        course = 2*i+side
        if tower and i<2:
            for a,c in ((left,tower_x-bay*.5),(tower_x+bay*.5,right)):
                wide = .94 if i==0 and c==right else None
                lake_band(f,(a+c)*.5,c-a,z,step,rng,course,wide)
            continue
        # At the near end of the south return the only solid corner
        # visible from across the water is on the left of the second floor.
        continuous = (tower or (middle and side in (0,2)) or
                      (north and side==3 and i<2) or
                      (south and (side==2 or (side==1 and i>0))))
        pieces = None
        if north and side==0 and not i:
            # Reserve both floors of the B entrance, including its stone jambs.
            from yibin_zhonghong import B_CENTRE, B_HALF
            pieces = [(left,B_CENTRE-B_HALF-.54),(B_CENTRE+B_HALF+.54,right)]
            fascia = pieces
        elif street and not i:
            # Y22: white reeded wall immediately left of the street glazing.
            # Keep the arcade and its entrance positions below this band.
            clear = length*.314
            solid = length*.214
            if street_span:
                # (solid start, solid end = glazing start, glazing end) in u.
                sa,sb,sc = street_span
                solid,clear = sb-sa,sc-sb
            else:
                sa,sb,sc = right-clear-solid,right-clear,right
            x = (sa+sb)*.5
            height = z+step-.11
            f.box(x,-.139,.11+height*.5,solid,.388,height,'cdtuf_panel')
            for j in range(8):
                f.box(x+solid*((j+.5)/8-.5),.061,.11+height*.5,.071,.137,height,'room_panel1')
            # The custom two-storey A curtain is installed after the shell.
            if not street_span:
                _lake_curtain(f,(sb+sc)*.5,clear,z+.007,step-.014,rng)
            elif f.lod<2:
                for _ in range(max(3,round(clear/1.29))):
                    rng.choice((0,1,1,2))  # retain the surrounding room sequence
            fascia = [(left,sa),(sc if street_span else sb,right)]
            pieces = [(lo,hi) for lo,hi in ((left,sa),(sc,right)) if hi-lo>1.]
        elif not continuous:
            closed = min(length*.222,9.46)
            direction = -1 if (i+side)%2==0 else 1
            if south and side==1:
                direction = -1
            center = direction*(length-closed)*.5
            f.box(center,-.139,z+step*.5,closed,.388,step,'cdtuf_panel')
            cladding(f,center,.064,z+step*.5,closed,step,(seed,i))
            if direction<0:
                left += closed
            else:
                right -= closed
        # Wider unscreened openings are visible in both street views and
        # on two successive floors over the lake terrace (Y12, Y22).
        wide = None
        if north and side==3 and i==1:
            wide = .307
        elif middle and side==0 and i>0:
            wide = .465
        for lo,hi in pieces or ((left,right),):
            lake_band(f,(lo+hi)*.5,hi-lo,z,step,rng,course,wide)
    if tower:
        _lake_curtain(f,tower_x,bay,z0,2*step,rng)
    if end:
        _lake_base(f,z0,opening)
    top = z0+n*step
    # The fascia stops at the roof re-entrant corners of the joined wings.
    for lo,hi in (((-length/2,length/2),) if exposed is None else exposed):
        u = (lo+hi)*.5
        f.box(u,.016,top+.164,hi-lo,.361,.328,'cdtuf_panel')
        f.box(u,.039,top+.355,hi-lo,.396,.106,'lake_fascia')
        if f.lod<2 and hi-lo>.3:
            # The clear guard above the coping ends at the joined wings.
            f.box(u,-.091,top+1.112,hi-lo,.048,.041,'room_flash')
            count = max(1,round((hi-lo)/1.422))
            for j in range(count):
                pitch = (hi-lo)/count
                a = lo+pitch*j
                f.sheet(a+pitch*.5,-.091,top+.954,pitch-.011,.303,'glass_room0')
                f.box(a+.015,-.089,top+.95,.029,.036,.339,'room_flash')
    for lo,hi in fascia:
        f.box((lo+hi)*.5,.043,z0-.022,hi-lo,.413,.271,'lake_fascia')
    if f.lod>=2:
        return
    if side%2==0 and length>27 and not end:
        for s in (-1,1):
            x = s*length*.305
            # Seats occupy the sheltered zone between the columns and the path.
            for j in range(4):
                f.box(x,.079+j*.117,.459,2.389,.109,.069,'wood')
            for j in range(3):
                f.box(x,.063,.622+j*.112,2.384,.067,.094,'wood')
            for j in (-1,1):
                f.box(x+j*.891,.241,.212,.104,.49,.412,'frame')
                f.box(x+j*.891,.038,.603,.07,.077,.59,'frame')
            x += s*1.872
            f.box(x,.033,.395,.599,.529,.786,'room_guide')
            f.box(x,.033,.831,.647,.577,.149,'room_flash')
            f.box(x,.302,.616,.472,.027,.203,'room_gasket')
        f.box(-length*.148,-1.322,1.688,2.474,.132,1.284,'room_pinboard')
        for j in range(6):
            u = -length*.148+.35*(j-2.5)
            f.sheet(u,-1.247,1.684+rng.uniform(-.21,.21),.305,.427,
                    rng.choice(('room_ceiling','room_shade0','room_shade3')))
    if side%2:
        # The +X return borders the through-passage in the lake wing.
        # Drop the pipe at the outside column line, not in the walking strip.
        edge = middle and side == 1 and abs(depth-14.5)<.01
        riser(f,-length*.451,top,step,drop=.56 if edge else 2.936)


def _aperture_trim(f,w,h):
    """Recessed continuous return around the curved cut-out seen in Y03.

    Follow the surveyed aperture in yibin_facades._activity_aperture. The
    inner metal jamb laps the faceted cut edge without changing its opening.
    """
    radius = min(h*.24,w*.071)
    n = 256 if not f.lod else 128
    rings = []
    for dr,out in ((.063,-.348),(.047,-.385),(-.043,-.385),(-.055,-.368),(-.055,-.047)):
        loop = []
        for j in range(n):
            a = j*2*pi/n
            r = radius*(1+.118*cos(3*a-.553))+dr
            loop.append(f.pt(-.071*w+r*1.395*cos(a),out,.642*h+r*sin(a)))
        rings.append(loop)
    for i,mat in enumerate(('room_gasket','room_rail','steel','room_gasket')):
        faces = [(k,(k+1)%n,n+(k+1)%n,n+k) for k in range(n)]
        f.b.mesh(rings[i]+rings[i+1],faces,mat)


def _partition(f,x,y,z,bay,seed):
    """A shallow glazed return with recessed jambs and closed paired doors."""
    width = bay-.36
    pitch = width/5
    # The solid core remains at the back of this reveal. Independent panes
    # angle by a few millimetres in their frames, breaking the long reflection.
    rng = Random('partition'+str(seed))
    f.box(x,y+.069,z+1.49,width,.021,2.98,'room_gasket')
    for i in range(5):
        u = x+(i-2)*pitch
        grade = rng.choice((0,1,1,2))
        f.sheet(u,y+.081,z+1.48,pitch-.076,2.918,
                rng.choice(('room_rail','room_gasket','room_lead')))
        f.sheet(u,y+.144,z+1.487,pitch-.034,2.912,'room_lobby_door'+str(grade),rng.uniform(-.008,.008))
        f.box(u,y+.166,z+.083,pitch-.039,.062,.112,'room_skirt')
        if not f.lod:
            f.sheet(u,y+.177,z+1.091,pitch-.072,.012,'room_flash')
            f.sheet(u,y+.177,z+1.116,pitch-.072,.005,'room_flash')
    f.grid(x,y+.156,z+1.49,width,2.98,5,1,'room_rail',.056)
    door = x+(-.5 if seed%2 else .5)*pitch
    for s in (-1,1):
        u = door+s*.121
        for k in (-1,1):
            f.line((u,y+.165,z+1.188+k*.247),(u,y+.264,z+1.188+k*.247),.019,'silver',7)
        f.line((u,y+.264,z+.864),(u,y+.264,z+1.512),.022,'silver',9)
    f.box(door,y+.167,z+2.632,pitch*2,.061,.054,'room_rail')


def _hall_lining(f,width,back,low,high,stair,fore):
    """Timber panels, shadow gaps, black framing and paired lights (Y03)."""
    from yibin_lobby import downlight
    y = -back+.30
    height = high-low
    edge = width*.5
    for j in range(8):
        x = width*((j+.5)/8-.5)
        bay = width/8
        f.box(x,y,low+height/2,bay-.009,.107,height,'room_veneer')
        if j in (0,2,5,7):
            # Metal reveals around the closed doors leading to the core.
            f.box(x,y+.11,low+1.262,1.575,.144,2.524,'silver')
            f.box(x,y+.192,low+1.227,1.424,.047,2.453,'room_chair')
            f.sheet(x,y+.217,low+1.228,.017,2.455,'room_gasket')
            for s in (-1,1):
                f.box(x+s*.091,y+.248,low+1.161,.031,.07,.615,'silver')
        else:
            _partition(f,x,y,low,bay,j)
    f.box(0,y+.098,low+.059,width,.081,.118,'silver')
    for j in range(1,12):
        f.sheet(0,y+.057,low+height*j/12,width,.009,'room_base')
    # Slats with a dark backing stop at the edge of the two stair openings.
    strips = ((-edge,stair[0]),(stair[1],fore[0]),(fore[1],edge))
    for a,c in strips:
        f.box((a+c)/2,-back*.5,high-.327,c-a,back,.033,'room_rail')
        for j in range(53):
            f.box((a+c)/2,-back*(j+.5)/53,high-.361,c-a,back/53-.022,.065,'room_veneer')
        for j in range(6):
            f.box((a+c)/2,-back*j/5,high-.408,c-a,.061,.101,'room_rail')
        n = max(1,round((c-a)/2.83))
        for j in range(n+1):
            x = a+(c-a)*j/n
            f.box(x,-back*.5,high-.428,.158,back,.162,'room_rail')
            if j==0:
                continue
            for k in range(5):
                for s in (-1,1):
                    downlight(f,x,-back*(k+.5)/5+s*.079,high)
    for a,c,k in ((*fore,.612),(*stair,.58)):
        f.box((a+c)/2,-back*(1+k)/2,high-.361,c-a,back*(1-k),.088,'room_veneer')
        f.box((a+c)/2,-back*k,high-.404,c-a,.142,.186,'room_rail')


def _stair_skin(f,a,b,z0,z1,y0,y1,low,high,mat):
    """Continuous folded fascia along a level landing or a pitched flight."""
    verts = [f.pt(x,y,z+dz) for dz in (low,high) for x,y,z in (
        (a,y0,z0),(b,y0,z1),(b,y1,z1),(a,y1,z0))]
    f.b.mesh(verts,[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),
                    (2,6,7,3),(3,7,4,0)],mat)


def _landing_rail(f,x0,y0,z0,x1,y1,z1,terminal=False):
    """Glass infill between stainless posts, including the landing returns."""
    if not f.lod:
        from yibin_stair import guard
        return guard(f,x0,y0,z0,x1,y1,z1,terminal)
    length = ((x1-x0)**2+(y1-y0)**2)**.5
    count = max(1,round(length/1.02))
    def pt(t,h=0):
        return (x0+(x1-x0)*t,y0+(y1-y0)*t,z0+(z1-z0)*t+h)
    f.line(pt(0,1.061),pt(1,1.061),.035,'silver',10)
    f.line(pt(0,.09),pt(1,.09),.022,'steel',7)
    for j in range(count):
        t = j/count
        f.line(pt(t,-.072),pt(t,1.061),.024,'silver',8)
        f.line(pt(t,-.01),pt(t,.097),.051,'steel',8)
        s,e = t+.03/length,(j+1)/count-.03/length
        f.b.face([f.pt(*pt(u,z)) for u,z in (
            (s,.124),(e,.124),(e,1.012),(s,1.012))],'glass_room0')


def _external_soffit(f,w,h,left,low,deck):
    """Match the slab and outer rail in yibin_facades._activity_aperture.

    The aperture photographs (Y03/Y04) show a planar inclined soffit and
    glazed guards. Keep the existing treads exposed only on their upper side.
    """
    from yibin_lake_section import GALLERY_END, upper_door
    radius = min(h*.24,w*.071)
    start = left+.75
    end = start+1.217*radius
    west = left-.916
    if not f.lod:
        from yibin_stair import cladding
        cladding(f,left,start,end,low,deck,h*.31)
    backing = 'room_ceiling' if f.lod else 'room_lobby_reveal'
    # A return along the lobby edge closes the exposed side of the landing.
    for a,b,z0,z1,offset in ((west,start,low,low,-.348),(start,end,low,deck,-.113)):
        _stair_skin(f,a,b,z0,z1,offset,1.912,-.765,-.322,backing)
        _stair_skin(f,a,b,z0,z1,offset-.071,offset+.075,-.762,.199,'room_panel0')
        if f.lod:
            _stair_skin(f,a,b,z0,z1,offset-.077,offset-.064,-.692,-.671,'room_course')
        _stair_skin(f,a,b,z0,z1,offset-.079,offset+.074,.176,.206,'room_flash')
    # The flat soffit continues as far as the returning flight.
    _stair_skin(f,west,start,low,low,-2.56,-.347,-.765,-.333,backing)
    _stair_skin(f,west,west+.133,low,low,-2.56,1.91,-.76,.143,'room_panel0')
    _stair_skin(f,start,start+.166,low,low,-2.56,-.055,-.753,.149,'room_panel0')
    _stair_skin(f,end,GALLERY_END,deck,deck,-.103,-.04,-.763,.131,'room_panel0')
    # Both branches of the returning handrail turn around the staggered
    # bottom landing. Keep the path onto the top and bottom treads clear.
    nodes = [(left-.894,-2.407,low),(left-.894,1.89,low)]
    _landing_rail(f,*nodes[0],*nodes[1],terminal=True)
    path = [(left+.894,-2.407,low),(left+.894,-.153,low),
            (end,-.153,deck),(upper_door(w,h)[0]-.12,-.153,deck)]
    for a,b in zip(path,path[1:]):
        _landing_rail(f,*a,*b,terminal=b==path[-1])


def _hall_column(f,x,y,low,tall,main):
    """A finer circular profile avoids broad bands on the cylindrical piers."""
    n = (160 if main else 48) if not f.lod else 24
    f.b.cylinder(f.pt(x,y,low+tall*.5),.241,tall,'room_column',n=n)
    f.b.cylinder(f.pt(x,y,low+.079),.247,.158,'room_skirt',n=n)
    if main and not f.lod:
        f.b.cylinder(f.pt(x,y,low+.014),.253,.027,'room_gasket',n=n)
        f.b.cylinder(f.pt(x,y,low+.156),.25,.009,'room_flash',n=n)
        for i in range(6):
            a = i*pi/3
            f.line((x+.244*cos(a),y+.244*sin(a),low+.12),
                   (x+.249*cos(a),y+.249*sin(a),low+.12),.006,'room_gasket',6)
    if main:
        f.b.cylinder(f.pt(x,y,low+.162),.244,.009,'room_gasket',n=n)
        f.b.cylinder(f.pt(x,y,low+tall-.501),.257,.068,'room_flash',n=n)
        f.b.cylinder(f.pt(x,y,low+tall-.452),.283,.032,'room_gasket',n=n)


def _terrace_beams(f,well,back,h,base):
    """Y03 shows sky and the auditorium screen between the cross beams.

    Leave the eight cells open. The box depths, panel joints and folded
    coping are inferred from the photographs looking along the deck.
    """
    from yibin_stair import _panel
    left,right,near,far = well
    span,run = right-left,far-near
    center = (left+right)*.5
    mid = -(near+far)*.5
    top = h+.156
    skin = 'cdtuf_panel' if f.lod else 'room_lobby_reveal'
    # The side soffits and the two roof upstands join the ends of all
    # nine beams. The lake-facing soffit shelters the outer stair landing.
    def underside(u,v,t):
        return u,v,h-.335-t
    for a,c,y in ((0.,near,near),(far,back,far)):
        f.box(center,-(a+c)*.5,h-.164,span,c-a,.342,skin)
        f.box(center,-y,base+.421,span+.526,.261,.908,'cdtuf_panel')
        f.box(center,-y,top+.014,span+.556,.308,.042,'room_flash')
        if not f.lod:
            n = max(1,round((c-a)/1.16))
            for j in range(16):
                x = left+span*j/16
                for k in range(n):
                    d = a+(c-a)*k/n
                    _panel(f,underside,x+.003,x+span/16-.003,-d-(c-a)/n+.003,-d-.003,
                           .009,'room_lobby_soffit')
    half = .254
    for i in range(9):
        x = left+i*span/8
        f.box(x,mid,(top+base)*.5,2*half,run-.228,top-base,skin)
        f.box(x,mid,top+.009,2*half+.034,run-.26,.024,'room_flash')
        if f.lod:
            continue
        # Four sheets wrap the soffit and both cheeks. A recessed joint
        # exposes the backing, with a small drip lip under the metal cap.
        def below(u,v,t,x=x):
            return x+v,-u,base-t
        step = (run-.262)/4
        panels = [(near+.134+step*k,near+.128+step*(k+1)) for k in range(4)]
        for a,c in panels:
            _panel(f,below,a,c,-half,half,.009,'room_lobby_soffit')
        for sign in (-1,1):
            def cheek(u,v,t,x=x,sign=sign):
                return x+sign*(half+t),-u,v
            for a,c in panels:
                _panel(f,cheek,a,c,base,top-.004,.009,'room_lobby_fascia',sign<0)
            f.box(x+sign*(half+.014),mid,top-.025,.009,run-.265,.049,'room_flash')


def activity_hall(f,w,h,back,well):
    """The Y03 lobby has a light timber raft, dark mullions and side stair."""
    b = f.b
    width = w*.76
    floor, deck = h*.31, h*.672
    # Full-height glazing can see these planes and the upper balcony recess.
    f.box(0,-back+.129,h*.5,width,.277,h,'room_paint')
    for sign in (-1,1):
        f.box(sign*(width*.5+.21),-back*.5,(h+floor)*.5,.514,back,h-floor,'cdtuf_panel')
    import yibin_lobby
    yibin_lobby.stonework(f,width,back,floor)
    # Two voids interrupt the deck. One is over the lobby stair, the
    # second follows the external stair through the opening in the facade.
    edge = width*.5
    fore = (-.168*w,-.019*w)
    stair = (-.278*w,-.177*w)
    import yibin_terrace
    finish = yibin_terrace.decking(b)
    def deck_plate(x1,x2,y1,y2):
        x,y = (x1+x2)*.5,(y1+y2)*.5
        f.box(x,y,deck-.152,x2-x1,y2-y1,.32,'room_ceiling')
        f.box(x,y,deck+.017,x2-x1,y2-y1,.044,finish)
    for x1,x2 in ((-edge,stair[0]),(stair[1],fore[0]),(fore[1],edge)):
        deck_plate(x1,x2,-back,0)
    deck_plate(*stair,-back,-back*.58)
    deck_plate(*stair,-back*.243,0)
    deck_plate(*fore,-back,-back*.612)
    # Deep reveal and upper rail remain visible behind the open stair.
    for x in (fore[0],fore[1]):
        f.box(x,-back*.302,deck+.573,.056,back*.603,.991,'glass_room0')
        f.box(x,-back*.302,deck+1.083,.069,back*.603,.064,'silver')
    for n in range(14):
        x = fore[0]+(fore[1]-fore[0])*(n+.5)/14
        f.box(x,-back*.612,deck+.544,.043,.054,1.063,'steel')
    f.box(sum(fore)*.5,-back*.612,deck+1.085,fore[1]-fore[0],.073,.067,'silver')
    # The two square posts beside the guard bear on the same grid as
    # the existing circular columns. Their heads stop at the beam soffit.
    south,north = well[:2]
    posts = ((south+north)*.5,north)
    beam_z = h-.704
    for x in posts:
        f.box(x,-back*.622,(deck+beam_z)*.5,.293,.318,beam_z-deck,'cdtuf_panel')
    # Return flight from the sheltered lower landing into the lobby.
    low = h*(.642-.624*.24)
    left = -.071*w-.706*.24*h
    _aperture_trim(f,w,h)
    _external_soffit(f,w,h,left,low,deck)
    yibin_lobby.fittings(f,width,back,floor,deck,left,low)
    risers = 16
    for j in range(risers):
        t = -2.407-3.982*(j+.5)/risers
        elevation = low-(low-floor)*(j+1)/risers
        f.box(left,t,elevation-.132,1.809,3.982/risers+.004,.265,'room_ceiling')
        f.box(left,t,elevation+.014,1.796,3.982/risers-.003,.028,'room_veneer')
        if not j%2:
            for sign in (-1,1):
                f.box(left+sign*.894,t,elevation+.568,.044,.044,1.124,'steel')
    for sign in (-1,1):
        u = left+sign*.894
        # Close the stair-side cut edge with a continuous stringer.
        f.b.face([f.pt(u+sign*.061,t,z+dz) for t,z,dz in (
            (-2.407,low,-.464),(-6.39,floor,-.464),
            (-6.39,floor,.076),(-2.407,low,.076))],'room_panel0' if f.lod else 'room_lobby_reveal')
        f.line((u+sign*.061,-2.407,low+.074),
               (u+sign*.061,-6.39,floor+.074),.024,'silver',8)
        if not f.lod:
            from yibin_stair import return_glass
            return_glass(f,u,low,floor)
            continue
        f.b.face([f.pt(u,t,z+dz) for t,z,dz in (
            (-2.407,low,-.186),(-6.39,floor,-.186),
            (-6.39,floor,1.066),(-2.407,low,1.066))],'glass_room0')
        f.line((left+sign*.894,-2.407,low+1.094),
               (left+sign*.894,-6.39,floor+1.094),.037,'silver')
    b.face([f.pt(left+dx,y,z-.464) for dx,y,z in (
        (-.955,-2.407,low),(.955,-2.407,low),(.955,-6.39,floor),(-.955,-6.39,floor))],
        'room_ceiling' if f.lod else 'room_lobby_reveal')
    for i in range(3):
        low = (0.,floor,deck)[i]
        high = (floor,deck,h)[i]
        tall = high-low
        if i==1:
            _hall_lining(f,width,back,low,high,stair,fore)
        else:
            for j in range(8):
                x = width*((j+.5)/8-.5)
                if j%3==1:
                    f.box(x,-back+.302,low+tall*.448,width*.11,.127,tall*.829,'room_guide')
                    f.grid(x,-back+.396,low+tall*.448,width*.11,tall*.829,4,2,'frame')
                else:
                    m = 'room_ceiling' if i==2 and j in (2,3,4) else 'room_timber'
                    f.box(x,-back+.345,low+tall*.489,width*.112,.37,tall*.909,m)
            if i==2:
                _terrace_beams(f,well,back,h,beam_z)
            for j in range(10):
                x = width*((j+.5)/10-.5)
                if i==2 and south<x<north:
                    continue
                f.box(x,-back*.5,high-.347,.133,back-.19,.182,'frame')
                if j%3!=2:
                    f.box(x,-back*.51,high-.454,.106,back*.517,.052,
                          'room_led0' if j%4 else 'room_led1')
            strips = ((-edge,south),(north,edge)) if i==2 else ((-edge,edge),)
            for a,c in strips:
                for j in range(32):
                    f.box((a+c)*.5,-back*(j+.5)/32,high-.288,c-a,back*.026,.095,'room_ceiling')
        # Regular columns and intermittent low rails along the promenade.
        for j in range(1,8):
            x = width*(j/8-.5)
            height = beam_z-low if i==2 and south<=x<=north else tall
            _hall_column(f,x,-back*.708,low,height,i==1)
            if i==2 and j not in (3,5):
                f.box(x,-1.577,low+.566,.047,.067,1.082,'steel')
        if i==2:
            from yibin_lake_section import upper_door
            jamb,right = upper_door(w,h)
            for a,c in ((-edge,fore[0]),(fore[1],jamb-.14),(right+.14,edge)):
                f.box((a+c)*.5,-1.58,low+1.091,c-a,.064,.053,'silver')
                f.box((a+c)*.5,-1.58,low+.129,c-a,.08,.133,'room_guide')
    # Interior link stair and ribbed timber side wall, visible through the left bay.
    for j in range(32):
        x = -width*.417+j*.282
        z = floor+(deck-floor)*(j+1)/32
        f.box(x,-back*.41,z-.099,.307,2.43,.233,'room_timber')
        if not j%3:
            f.box(x,-back*.41+1.207,z+.57,.04,.046,1.143,'steel')
    f.line((-width*.417,-back*.41+1.207,floor+1.134),
           (-width*.417+8.94,-back*.41+1.207,deck+1.134),.044,'frame')
    # Close the last half metre between the top tread and gallery edge.
    landing = -width*.417+31*.282+.1535
    f.box((landing+stair[1])*.5,-back*.41,deck-.081,stair[1]-landing,2.43,.236,'room_timber')
    yibin_terrace.furnish(f,w,back,deck,fore,stair,posts)
    # The lower lounge stops inside the recessed glazing, not on the apron.
    from yibin_lake_section import RECESS
    for x in (-.191*w,.116*w,.285*w):
        f.box(x,-RECESS-1.24,.512,3.61,1.17,1.023,'room_pinboard')
        f.box(x,-RECESS-1.24,1.061,3.829,1.24,.086,'room_timber')
    f.box(0,-(back+RECESS)*.5,-.03,width,back-RECESS,.06,'room_tile')

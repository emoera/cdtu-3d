"""Desk and gallery drinks for the close interiors.

Profiles below are (height, radius) in millimetres. The mouldings, colours
and printed designs are illustrative. The desk frame supplies the pose.
"""
from math import cos, sin, tau
from pathlib import Path

# sRGB, roughness, metallic fraction, coat weight.
_FINISH = {
    'jade':   ('#49797b', .302, .26, .42),
    'ivory':  ('#e3d6b8', .328, .16, .36),
    'trim':   ('#35484d', .335, .00, .18),
    'olive':  ('#827963', .365, .00, .13),
    'steel':  ('#c2c3bf', .242, .88, .12),
    'seal':   ('#1b2427', .660, .00, .00),
    'button': ('#687c7b', .281, .09, .26),
    'red':    ('#cb382e', .336, .00, .19),
    'water':  ('#e0f3f6', .046, .00, .54),
    'pet':    ('#f2f9f9', .074, .00, .18),
    'film':   ('#fbf8ed', .321, .00, .23),
    'board':  ('#f0e5ce', .658, .00, .03),
    'sleeve': ('#ad6945', .732, .00, .00),
    'rim':    ('#efece2', .341, .00, .14),
    'straw':  ('#35424e', .381, .00, .18),
}


def _finish(b, name):
    key = 'room_drink_'+name
    colour, rough, metal, coat = _FINISH[name]
    m = b.define(key, colour, rough, metal)
    if not getattr(m,'node_tree',None) or m.get('drink_finish'):
        return key
    import bpy

    from lookdev import Graph
    g = Graph(m.node_tree)
    p = next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    g.set(p.inputs['Coat Weight'],coat)
    g.set(p.inputs['Coat Roughness'],.062 if name in ('water','pet') else .172)
    enamel = name in ('jade','ivory')
    if enamel or name in ('film','sleeve'):
        filename = 'mark' if enamel else ('water' if name=='film' else 'sleeve')
        path = Path(__file__).resolve().parents[1]/'assets'/'stationery'/f'drink_{filename}.png'
        art = g.node('TexImage',-1110,564,'丝印 / 包装展开图')
        art.image = bpy.data.images.load(str(path), check_existing=True)
        art.extension = 'EXTEND'
        ink = art.outputs['Color']
        if enamel:
            dye = (.15,.115,.075,1.) if name=='ivory' else (.8,.78,.68,1.)
            ink = g.mix(m.diffuse_color,dye,art.outputs['Alpha'],-455,582)
        g.set(p.inputs['Base Color'],ink)
    if name in ('water','pet'):
        # The lower piece represents water behind thin PET in one optical
        # boundary. Only the empty shoulder needs two refracting surfaces.
        g.set(p.inputs['IOR'],1.336 if name=='water' else 1.566)
        g.set(p.inputs['Coat IOR'],1.566)
        g.set(p.inputs['Transmission Weight'],.982)
    elif name!='seal':
        pos = g.node('TexCoord',-1490,-61,'毫米级表面纹理').outputs['Object']
        card = name in ('sleeve','board')
        if name=='steel':
            pos = g.vec('MULTIPLY',pos,(.12,.12,4.6),-1250,-60)
        grain = g.noise(pos,675 if card else 912,2.,-992,-58,'纤维 / 表面颗粒')
        spread = .087 if card else .056
        g.set(p.inputs['Roughness'],g.remap(grain,.21,.78,rough-spread,rough+spread,-544,4))
        g.set(p.inputs['Normal'],g.bump(grain,.32,.00022 if card else .000067,-466,-217))
    m['soft_fabric'] = True  # Smooth material flag used by Kit.flush.
    m['drink_finish'] = True
    return key


def _turn(item, finish, profile, n=96, *, shape=None, caps=True, print_area=None):
    """Share the vertices around each ring, with the UV seam at the back.

    The frame reverses Y. Angle increases left to right on the front, so
    the resulting faces point outwards and the printing reads normally.
    """
    b = item.f.b
    mat = _finish(b,finish)
    points, faces = [], []
    for j,(z,r) in enumerate(profile):
        for i in range(n):
            a = tau*(i/n-.5)
            x,y,h = shape(z,r,a) if shape else (r*sin(a),r*cos(a),z)
            points.append(item.p(x*.001,y*.001,h*.001))
            if not j:
                continue
            k = n*(j-1)
            v = k+(i+1)%n
            if print_area and hasattr(b,'print_uv'):
                low,high,repeat = print_area
                u = .5+(i/n-.5)*repeat
                u1 = u+repeat/n
                t,t1 = (profile[j-1][0]-low)/(high-low),(z-low)/(high-low)
                b.print_uv[len(b.f)+len(faces)] = ((u,t),(u1,t),(u1,t1),(u,t1))
            faces.append((k+i,v,v+n,k+i+n))
    if caps:
        faces.extend((tuple(reversed(range(n))),tuple(range(len(points)-n,len(points)))))
    b.mesh(points,faces,mat)


def _flask(item, pale):
    trim = 'olive' if pale else 'trim'
    # A resilient foot touches the desk in a flat annulus. The steel
    # bottom is recessed above it. Both shoulders roll into the barrel.
    _turn(item,'seal',[(1.1,26),(.9,28),(.15,29),(0,30),(0,33.1),(.21,34.1),
                       (.74,34.8),(1.44,35.3),(2.35,35.5),(3.4,35.5),(3.9,34.8)])
    _turn(item,'ivory' if pale else 'jade',[
        (2.3,33),(2.55,34.8),(3.1,35.8),(4.2,36.6),(6,37),(9.2,37),
        (10.1,36.8),(11.5,36.8),(12.4,37),(19,37),(158,37),(162,36.9),
        (164,36.6),(165.6,35.9),(167.2,34.7),(168.8,33.4),(170.1,32.9),
        (171.5,32.8),(176,32.8)],print_area=(38,55,tau*37/17))
    _turn(item,'steel',[(10,36.73),(10.16,37.02),(10.41,37.11),
                        (11.23,37.11),(11.48,37.02),(11.64,36.73)],caps=False)
    _turn(item,'steel',[(167,34.61),(167.27,34.91),(167.58,34.89),(169.3,33.73),
                        (170.7,33.41),(174.5,33.41),(175,33.1),(175.3,32.5)])
    _turn(item,'seal',[(174.8,32.8),(175.2,33.2),(177.2,33.2),(177.6,32)])
    _turn(item,trim,[(176.7,32),(176.9,34),(177.4,35.7),(178.3,36.6),
                     (179.6,36.94),(183.1,36.94),(183.8,36.4),(184,35.2)])
    _turn(item,'seal',[(183.5,35.6),(184.97,35.6)])

    def grip(z,r,a):
        # Raised ribs fade into the moulding on either side of the clasp.
        if 187<=z<=210:
            r += .53*max(0,cos(84*a))**2*min(1.,max(0.,(abs(sin(a))-.48)*12))
        return r*sin(a),r*cos(a),z
    _turn(item,trim,[(184.45,35),(184.8,36.3),(185.7,36.92),(186.45,37),
                     (187,37),(210,37),(210.55,37),(211.6,36.8),(212.3,36.1),
                     (212.55,34.8)],336,shape=grip)
    _turn(item,'seal',[(212.2,35.5),(213.25,35.5)])
    _turn(item,trim,[(212.9,34.5),(213,36),(213.56,36.8),(214.7,37),
                     (216.5,36.9),(218.5,36.3),(220.1,35.3),(221.4,33.8),
                     (222.45,31.6),(223.1,28.2),(223.25,25),(223.1,24),
                     (222.25,23),(221.96,22),(221.96,20)])
    _turn(item,'steel',[(222,22.5),(222.38,22.93),(222.82,22.4),
                        (222.82,21.17),(222.2,20.8)],caps=False)
    _turn(item,trim,[(222,20.7),(222.4,21.3),(223,21.14),(223.45,20.2),
                     (223.83,17),(224,10)])

    # Rounded latch surround, inset rocker and a small safety indicator.
    def rocker(offset,aspect):
        def shape(depth,r,a):
            def rounded(t):
                return r*(1 if t>0 else -1)*abs(t)**.56
            return rounded(sin(a)),depth,offset-aspect*rounded(cos(a))
        return shape
    _turn(item,'seal',[(34,10.9),(37.5,10.9),(38,10.7),(38.6,10.1),(38.7,9.6)],
          40,shape=rocker(201,1.18))
    _turn(item,'steel',[(38,9.74),(38.9,9.72),(39.3,9.27),(39.4,8.83),
                        (39.4,8.26),(39,7.86)],40,shape=rocker(201,1.18),caps=False)
    _turn(item,'button',[(38.2,7.1),(39.9,7.1),(40.7,6.71),(41.18,5.8),
                         (41.38,3.8)],32,shape=rocker(199.1,1.02))
    _turn(item,'red',[(38.4,3.3),(39.03,3.3),(39.17,3.04)],24,shape=rocker(208.7,.24))
    def hinge(x,r,a):
        return x,-36.25+r*cos(a),211-r*sin(a)
    _turn(item,trim,[(-10,3.3),(-9.5,4.2),(-8.5,4.5),(8.5,4.5),(9.5,4.2),(10,3.3)],
          32,shape=hinge)
    _turn(item,'steel',[(-10.23,1.6),(10.23,1.6)],20,shape=hinge)


def _mineral_water(item):
    # Five feet and a pushed-in bottom, formed by the same mould as the
    # walls. The pad centres are level at z=0 and the channels rise clear.
    def mould(z,r,a):
        if z<17:
            gap = max(0.,(.5-.5*cos(5*a))**2-.025)*min(1.,(r-6)/11)*(1.-z/17)
            r -= 2.8*gap
            z += 8.5*gap
        elif 22<z<169 and not 76<z<136:
            z += .93*sin(3*a+.046*z)
        return r*sin(a),r*cos(a),z
    profile = [(8.8,6),(8.2,10),(5.2,14),(1.7,18),(.46,20),(0,22),
               (0,24.5),(.41,27),(1.7,29.4),(3.7,31.2),(6.6,32.5),
               (10,32.95),(15,33),(19,32.7),(22,32.95)]
    for z in (28,46,64,141,157):
        profile.extend((z+dz,r) for dz,r in (
            (-2,33),(0,32.82),(1.42,32.16),(2.2,31.46),(3.12,31.22),
            (4.13,31.5),(5.27,32.33),(6.6,32.9),(8.5,33)))
    profile.extend([(169,32.86),(172,32.55),(173.6,32.3),(173.73,31.96),
                    (173.23,31.46),(173,30.6),(172.97,29)])
    _turn(item,'water',profile,90,shape=mould)
    # Empty shoulder and neck with a 0.35 mm wall above the meniscus.
    outside = [(173.6,32.3),(176,31.77),(179,30.71),(182,29.16),(184.3,27.38),
               (186.4,25.08),(188.55,21.83),(191.4,16.75),(193.2,14.86),
               (194.8,14.05),(196.4,13.96),(197.3,14.8),(197.78,16.66),
               (198.2,17.17),(199.1,17.17),(199.56,16.66),(199.83,14),(204.7,14)]
    inside = [(204.7,13.1),(196.4,13.32),(194.65,13.56)]
    inside.extend((z,r-.35) for z,r in reversed(outside[:9]))
    _turn(item,'pet',outside+inside+[outside[0]],90,caps=False)
    # Heat-shrunk wrap sits tightly on the straight label panel.
    _turn(item,'film',[(83,33.02),(83.23,33.16),(129.8,33.16),(130,33.02)],
          shape=lambda z,r,a:(r*sin(a+.62),r*cos(a+.62),z),caps=False,print_area=(83,130,1.))

    # Tamper ring and raised vertical knurling on the screw cap.
    _turn(item,'red',[(201.1,13.8),(201.3,15.1),(201.74,15.56),(204.39,15.56),
                      (204.77,15.15),(205,14.5),(205.56,14.5),(205.67,14.35)],72)
    def knurl(z,r,a):
        if 206.65<=z<=219:
            r += .44*max(0.,cos(52*a))
        return r*sin(a),r*cos(a),z
    _turn(item,'red',[(205.28,14.2),(205.37,15.1),(205.71,15.6),(206.16,15.76),
                      (206.65,15.76),(219,15.76),(219.54,15.76),(220.45,15.42),
                      (221.09,14.72),(221.47,13.53),(221.47,12.78),(221.25,12.2),
                      (221.15,11.42)],208,shape=knurl)


def bottle(item,style):
    if style in ('tea','enameled'):
        _flask(item,style=='tea')
    else:
        _mineral_water(item)


def takeaway(item):
    # Folded base, rolled lip and a paperboard sleeve following the taper.
    _turn(item,'board',[(5.4,28.7),(5.1,29.7),(.66,29.8),(.19,30.09),(0,30.63),
                        (0,31.12),(.22,31.48),(.79,31.68),(4.3,32),(5.2,31.93),
                        (6,32.13),(131.2,44.65),(132.4,44.9),(133.2,45.92),
                        (134.2,46.3),(135,46.04),(135.6,45.4),(135.6,44.1),
                        (134.8,43.98),(126,43.25)])
    _turn(item,'sleeve',[(35,34.98),(35,35.8),(35.3,36.18),(88.66,41.52),
                         (89,41.27),(89,40.35)],caps=False,print_area=(35,89,1.))

    # The lid steps down into a shallow well. Its last rings form a real
    # punched hole around the off-centre straw, close to the tube diameter.
    def lid(z,r,a):
        return min(12.,(39-r)*.42 if r<39 else 0.)+r*sin(a),r*cos(a),z
    _turn(item,'rim',[(133.22,45.76),(132.25,45.6),(131.82,45.62),(131.62,46.58),(131.86,47.36),
                      (132.25,47.68),(132.81,47.58),(133.71,47.08),(135.3,47.1),
                      (136.58,46.73),(137.3,45.83),(137.52,44.6),(137.72,43.36),
                      (138.41,42.67),(140.83,42.03),(141.44,41.31),(141.68,40.39),
                      (141.68,38.86),(141.4,38.01),(140.92,37.52),(138.36,36.46),
                      (137.78,35.85),(137.53,34.95),(137.48,33.3),(137.45,8.3),
                      (137.6,7.1),(138.26,6.03),(138.28,5.44),(137.81,5.21),
                      (136.6,5.14)],shape=lid,caps=False)

    # Section planes remain normal to the tilted straw right up to the
    # cut edge, with a 0.46 mm tube wall and an open bore.
    from mathutils import Vector
    axis = Vector((14,5,85)).normalized()
    v = axis.cross(Vector((1,0,0))).normalized()
    u = v.cross(axis)
    def straw(z,r,a):
        return Vector((12.,0.,138.))+z*axis+r*(sin(a)*u+cos(a)*v)
    _turn(item,'straw',[(-22,4.93),(86,4.93),(86.16,4.82),(86.16,4.6),
                        (86,4.47),(-22,4.47)],40,shape=straw,caps=False)

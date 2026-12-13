"""Wind-driven atomising jets and impact wakes on Bocui Lake, in metres."""
from math import cos, sin, radians, tau, sqrt, hypot, ceil
from random import Random

import numpy as np
from campuskit import Kit, material

AERATORS = ((45, 116), (49, 163), (65, 197))
GRAVITY = 9.81
WATER = -1.58
NOZZLE = .21
WIND = (.17, .074)  # half the horizontal acceleration
MEAN_T2 = (2/GRAVITY)**2 * (4.27**2 + 4.27*6 + 6**2)/3
# Centres of the lobes of a radial spray head. The water shader also uses
# these landing positions for the outward waves and churn at the surface.
# (azimuth on the head, landing radius before drift, dominant wavelength)
LOBES = ((.18, 3.13, .27), (.92, 4.15, .39), (1.91, 2.97, .475),
         (2.5, 3.32, .288), (3.41, 3.92, .53), (4.02, 2.76, .346),
         (4.72, 3.87, .41), (5.54, 3.61, .55), (5.96, 3.51, .29))
RIM = sum(r for _, r, _ in LOBES)/len(LOBES)


def rotation(y):
    """Clock the three heads independently in the local lake frame."""
    return (y*.493) % tau


def _palette(level):
    # Air inclusions scatter white light. Clear strands and larger drops
    # retain more of the lake and sky colours through refraction.
    for name, rgb, rough, transmission in (
            ('yb_foam', '#f7f9f6', .31, .07),
            ('yb_spray', '#deeeea', .17, .38),
            ('yb_rill', '#dbeae9', .106, .88)):
        m = material(name, rgb, rough)
        if level == 2:
            continue
        p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        p.inputs['IOR'].default_value = 1.333
        p.inputs['Transmission Weight'].default_value = transmission
    if level == 2:
        material('yb_water_ring', '#739591', .29, .26)
        return
    # Air is entrained along each column. Use a short, rising field in
    # world metres for the contrast between clear and aerated patches.
    from lookdev import Graph
    m = material('yb_stream', '#e8f0eb', .19)
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if p.inputs['Transmission Weight'].is_linked:
        return
    g = Graph(m.node_tree)
    pos = g.node('NewGeometry', -1450, -210, '水柱位置').outputs['Position']
    seconds = g.node('Value', -1440, 60, '时间，秒').outputs[0]
    seconds.driver_add('default_value').driver.expression = '(frame-1)/24'
    lift = g.vec('SCALE', (0., 0., -1.05), seconds, -1230, 40)
    flow = g.vec('ADD', pos, lift, -1010, 20)
    air = g.noise(flow, 13.5, 1.7, -790, 60, '卷入空气')
    g.set(p.inputs['IOR'], 1.333)
    g.set(p.inputs['Transmission Weight'], g.remap(air, .34, .644, .88, .08, -510, 70))
    g.set(p.inputs['Roughness'], g.remap(air, .37, .67, .08, .31, -510, -220))
    g.set(p.inputs['Normal'], g.bump(air, .37, .017, -490, -510, '水流细纹'))


def _keys(obj, first, second, labels, centre=.125):
    """Two relative shape keys, with all animated weights clear of the stops.

    Blender snaps weights near the slider endpoints. Compensating the Basis
    for the driver midpoint keeps both oscillators centred on the column.
    The ballistic keys instead use their initial 1/8 bias.
    """
    mesh = obj.data
    xyz = np.empty(len(mesh.vertices)*3, dtype='f')
    mesh.vertices.foreach_get('co', xyz)
    u, v = (np.asarray(points, dtype='f').ravel() for points in (first, second))
    xyz -= (u+v)/(.75/centre)
    for name, data in zip(('Basis', *labels), (xyz, xyz+u/.75, xyz+v/.75)):
        block = obj.shape_key_add(name=name)
        block.data.foreach_set('co', data)
    return obj.data.shape_keys.key_blocks[1:]


# A closed, smooth bipyramid. The waist and both ends follow the velocity
# through the crest, including the change of sign of the vertical component.
_DROP = [(4, (i+1)%4, i) for i in range(4)] + [(5, i, (i+1)%4) for i in range(4)]


def _drop(b, chord, arch, start, duration, position, velocity, radius, stretch, mat):
    """Append one droplet to a shared ballistic animation.

    Position is quadratic and velocity linear in time, so even the moving
    tips can use the same two shape keys as the centre. The transverse
    direction stays fixed while the waist tilts with the trajectory.
    """
    x, y = position
    vx, vy, vz = velocity
    speed = hypot(vx, vy)
    u, v = vx/speed, vy/speed
    ax, ay = WIND
    width = radius/sqrt(speed**2 + .29*vz**2)

    def state(t):
        px = x + (vx+ax*t)*t
        py = y + (vy+ay*t)*t
        pz = WATER + (vz-.5*GRAVITY*t)*t
        z = vz-GRAVITY*t
        rx, ry, rz = stretch*(vx+2*ax*t), stretch*(vy+2*ay*t), stretch*z
        return ((px-v*radius, py+u*radius, pz),
                (px-u*z*width, py-v*z*width, pz+speed*width),
                (px+v*radius, py-u*radius, pz),
                (px+u*z*width, py+v*z*width, pz-speed*width),
                (px-rx, py-ry, pz-rz), (px+rx, py+ry, pz+rz))

    points = state(start)
    b.mesh(points, _DROP, mat)
    chord.extend((x1-x0, y1-y0, z1-z0)
                 for (x0, y0, z0), (x1, y1, z1) in zip(points, state(start+duration)))
    arch.extend([(-ax*duration**2/4, -ay*duration**2/4, GRAVITY*duration**2/8)]*6)


def _packet(b, place, chord, arch, phase, period):
    obj = b.flush()
    place(obj)
    if 'water' in obj.data.materials:
        # Lake UVs are surveyed world XY. Anchor the wind and algae near
        # mid-cycle, while the ridge is above the waterline.
        mesh = obj.data
        xyz = np.empty((len(mesh.vertices), 3), 'f')
        mesh.vertices.foreach_get('co', xyz.ravel())
        pose = np.asarray(obj.matrix_basis)
        uv = (xyz+.5*np.asarray(chord)) @ pose[:2, :3].T+pose[:2, 3]
        idx = np.empty(len(mesh.loops), 'i')
        mesh.loops.foreach_get('vertex_index', idx)
        mesh.uv_layers.new(name='UVMap').data.foreach_set('uv', uv[idx].astype('f').ravel())
    linear, bend = _keys(obj, chord, arch, ('水滴 · 飞行方向', '水滴 · 重力和横风'))
    f = f'(((frame-1)/{24*period:.9f}+{phase:.9f})%1.0)'
    linear.driver_add('value').driver.expression = f'0.125+0.75*{f}'
    bend.driver_add('value').driver.expression = f'0.125+3*{f}*(1-{f})'
    obj['cycle_s'] = period
    obj['starting_phase'] = phase


def _flight(col, level, x, y, paths, place):
    """Each nozzle has its own speed, direction and launch time.

    Varying the submerged part of the cycle staggers the drops in each
    packet. Reserve more than a frame below the surface at both ends so
    that the vector pass never sees a reset across the surface.
    """
    landings = []
    rng = Random(85173+y)
    breakup = Random(4263+y)
    shear = Random(7249+y)
    count = 31 if level else 38
    lead = .059  # one frame plus clearance for the longest droplet tip
    for j in range(count):
        b = Kit('博翠湖 · 飞行水滴', col, lod=level, uv=False)
        chord, arch = [], []
        period = rng.uniform(1.355, 1.555)
        phase = (j/count+y*.01637+rng.uniform(-.38, .38)/count) % 1
        hits = []
        for angle, run, speed in paths:
            a = angle+rng.gauss(0, .023)
            vz = min((period-2*lead)*GRAVITY/2, speed+rng.gauss(0, .13))
            flight = 2*vz/GRAVITY
            start = -rng.uniform(lead, period-flight-lead)
            horizontal = run*rng.uniform(.935, 1.065)/flight
            # A few large parcels carry most of the visible splash. Keep
            # the launch sequence independent of their breakup and impact.
            radius = .0028+.021*rng.triangular(0., 1., .31)**1.48
            # Size the parcel along the tangent independently of exposure.
            # The vector shutter already integrates the distance it travels.
            aspect = rng.uniform(.77, 1.34)
            if rng.random() < .096:
                aspect *= 2.1
            stretch = min(.008, radius*aspect/sqrt(horizontal**2+.54*vz**2))
            mat = rng.choice(('yb_spray', 'yb_rill', 'yb_foam', 'yb_spray'))
            if radius > .012 and mat == 'yb_foam':
                mat = 'yb_rill'
            if radius <= .014 and mat != 'yb_foam':
                # Clear beads mostly follow the core. Lighter spray is
                # dispersed into a wider fan by entrained air.
                spread = max(.12, (.010-radius)/.006)
                a = angle+(a-angle)*spread
                vz = min((period+start-lead)*GRAVITY/2, speed+(vz-speed)*spread)
                flight = 2*vz/GRAVITY
                core = run/flight
                horizontal = core+(horizontal-core)*spread
            origin = x+NOZZLE*cos(a), y+NOZZLE*sin(a)
            vx, vy = horizontal*cos(a), horizontal*sin(a)
            _drop(b, chord, arch, start, period, origin, (vx, vy, vz), radius, stretch, mat)
            if radius > .009:
                # A narrow ligament leaves a train of beads. Shear varies
                # between parcels. Stagger the launch along the same path,
                # keeping the full clearance before the next packet reset.
                spread = shear.uniform(.009, .088)
                delay = 0.
                for _ in range(breakup.randint(1, 3)):
                    delay += shear.uniform(.003, .017)
                    vx1, vy1 = vx+breakup.gauss(0, spread), vy+breakup.gauss(0, spread)
                    speed_z = vz-breakup.uniform(0., 1.4*spread)
                    child = max(start-delay, 2*speed_z/GRAVITY+lead-period)
                    _drop(b, chord, arch, child, period, origin, (vx1, vy1, speed_z),
                          radius*breakup.uniform(.18, .54), breakup.uniform(.0005, .0019),
                          breakup.choice(('yb_spray', 'yb_foam')))
            # Record each primary parcel once, in lake coordinates. The
            # surface shader uses this footprint, including smaller spray.
            px = origin[0]+(vx+WIND[0]*flight)*flight
            py = origin[1]+(vy+WIND[1]*flight)*flight
            landings.extend((px, py, radius))
            if radius > .014:
                hits.append((px, py, flight-start, a, radius))
        _packet(b, place, chord, arch, phase, period)
        if hits:
            _burst(col, level, hits, place, phase, period, breakup)
    return landings


def _crest(b, chord, arch, start, period, x, y, angle, rng):
    """A short breaking crest spreading from the same impact as the spray.

    The cross-section rises and sinks as a unit. Its edges and both tips
    stay submerged. A quadratic envelope shares the spray's shape keys.
    """
    life = rng.uniform(.27, .51)
    height = rng.uniform(.014, .041)
    speed = rng.uniform(.41, .72)
    width = rng.uniform(.03, .052)
    span = rng.uniform(.71, 2.43)
    rise = 4*height/life**2
    verts, faces = [], []
    for i in range(6):
        a = angle+span*(i/5-.5)
        u, v = cos(a), sin(a)
        r = .054+speed*start+rng.uniform(-.012, .012)
        z = WATER+rise*start*(life-start)
        tip = height*(sin(i*tau/10)*rng.uniform(.76, 1.)-1.)
        for offset, dz in ((-width, -height-.009), (0., tip), (width, -height-.009)):
            verts.append((x+(r+offset)*u, y+(r+offset)*v, z+dz))
            chord.append((speed*period*u, speed*period*v, rise*period*(life-2*start-period)))
            arch.append((0., 0., rise*period**2/4))
        if i:
            for k in (3*i-3, 3*i-2):
                faces.append((k, k+1, k+4, k+3))
    b.mesh(verts, faces, rng.choice(('yb_rill', 'yb_spray')))


def _wave(b, chord, arch, start, period, x, y, angle, radius):
    """Low, widening crest spreading from a large drop's contact line.

    A shallow arc of actual lake water reflects the bank and sky, sharing
    the burst clock but outliving the short, breaking tip. Keep one frame
    underwater on each side of the packet reset. Wavelength and lifetime
    are estimates for a single spreading crest.
    """
    # Deep-water phase speed including surface tension (sigma/rho).
    wavelength = 12*radius
    k = tau/wavelength
    speed = sqrt(GRAVITY/k + .000072*k)
    life = min(.72, start+period-.06)
    height = .47*radius
    rise = 4*height/life**2
    span = 2.8+80*radius
    steps = 16 if b.lod else 20
    verts, faces = [], []
    for i in range(steps+1):
        a = angle+span*(i/steps-.5)
        u, v = cos(a), sin(a)
        tip = height*(sin(tau*.5*i/steps)**.5-1.)
        # Radial dispersion widens the crest as the arc length grows.
        for q in (-1., -.5, 0., .5, 1.):
            rate = speed*(1+.21*q)
            r = radius*(1+.75*q)+rate*start
            z = WATER+rise*start*(life-start)+tip-1.25*height*q*q
            verts.append((x+r*u, y+r*v, z))
            chord.append((rate*period*u, rate*period*v, rise*period*(life-2*start-period)))
            arch.append((0., 0., rise*period**2/4))
        if i:
            for j in range(5*i-5, 5*i-1):
                faces.append((j, j+1, j+6, j+5))
    b.mesh(verts, faces, 'water')


def _burst(col, level, hits, place, phase, period, rng):
    """Delay the reset by half a cycle to leave room for the full rebound."""
    b = Kit('博翠湖 · 入水与回溅', col, lod=level, uv=False)
    chord, arch = [], []
    for x, y, hit, angle, radius in hits:
        start = .5*period-hit
        for _ in range(rng.randint(2, 5)):
            a = angle+rng.gauss(0., 1.34)
            vz = rng.triangular(.64, 2.09, 1.11)
            speed = rng.uniform(.44, 1.65)
            _drop(b, chord, arch, start, period, (x, y),
                  (speed*cos(a), speed*sin(a), vz), radius*rng.uniform(.24, .69),
                  rng.uniform(.004, .016), rng.choice(('yb_foam', 'yb_spray')))
        if radius > .016:
            _crest(b, chord, arch, start, period, x, y, angle+rng.gauss(0., .8), rng)
        _wave(b, chord, arch, start, period, x, y, angle, radius)
    _packet(b, place, chord, arch, (phase-.5) % 1, period)


def _stem(b, sway, x, y, angle, run, speed, rng, omega):
    """Sweep a shared ring along the tangent of the unbroken water column."""
    flight = 2*speed/GRAVITY
    u, v = cos(angle), sin(angle)
    vx, vy = u*run/flight, v*run/flight
    ax, ay = WIND
    end = flight*rng.triangular(.087, .347, .171)
    # Sagitta of a parabolic interval is g*dt**2/8. Limit it to about
    # half a millimetre near the camera. Rings share vertices and normals.
    n = max(5, ceil(end/(.021, .024, .053)[b.lod]))
    sides = (5, 4, 3)[b.lod]
    phase = rng.uniform(0, tau)
    radius = rng.uniform(.009, .018)
    verts, faces = [], [tuple(reversed(range(sides)))]
    for j in range(n+1):
        s = j/n
        t = s*end
        px = x+NOZZLE*u+(vx+ax*t)*t
        py = y+NOZZLE*v+(vy+ay*t)*t
        pz = WATER+(speed-.5*GRAVITY*t)*t
        dx, dy, dz = vx+2*ax*t, vy+2*ay*t, speed-GRAVITY*t
        h = hypot(dx, dy)
        length = hypot(h, dz)
        a, c = dx/h, dy/h
        # Thin the column as parcels peel away at the free end.
        if b.lod == 2:
            r = radius*(1-.92*s**2.18)*(1+.19*sin(phase+29*t))
        else:
            r = radius*(1-.84*s**1.72)
        for i in range(sides):
            w = tau*i/sides
            m, k = r*cos(w), r*sin(w)
            verts.append((px-c*m-a*dz/length*k, py+a*m-c*dz/length*k, pz+h/length*k))
            if j:
                p, q = (j-1)*sides+i, (j-1)*sides+(i+1)%sides
                faces.append((p, q, q+sides, p+sides))
        if b.lod != 2:
            # The sine/cosine pair depends on (seconds-t), so each
            # constriction travels away from the pump with its parcel.
            # Move the tip along the local tangent (<= 1.5 mm vertical error).
            for i, key in enumerate(sway):
                w = phase+omega*t+i*tau/4
                k = .087*s**1.63
                drift = min(.034, .22*end)*s*s*cos(w+phase)
                bx = dx*drift-c*k*sin(w)
                by = dy*drift+a*k*sin(w)
                bz = dz*drift+.75*k*cos(w)
                pulse = (.26+1.57*s**.77)*sin(w+1.2)
                key.extend((bx+pulse*(xx-px), by+pulse*(yy-py), bz+pulse*(zz-pz))
                           for xx, yy, zz in verts[-sides:])
    faces.append(tuple(range(n*sides, (n+1)*sides)))
    b.mesh(verts, faces, 'yb_stream' if b.lod != 2 else 'yb_spray')


def _web_wakes(col, rng, x, y, place):
    b = Kit('博翠湖 · 喷淋扰动', col, lod=2, uv=False)
    for _ in range(9):
        r = rng.uniform(1.9, 6.9)
        a = rng.uniform(0, tau)
        length = rng.uniform(.06, 1.15)
        # A short strip sharing both edges, with a single vertex at each
        # tip. No zero-width quads in the static glTF fallback.
        verts, faces = [], []
        for i in range(16):
            t = a+length*i/15
            rad = r+.032*sin(18*t)+.018*sin(31*t)
            widths = (0., .021*sin(i*tau/30)) if 0 < i < 15 else (0.,)
            for width in widths:
                verts.append((x+(rad+width)*cos(t)+.14, y+(rad+width)*sin(t),
                              WATER+.009+sin(t*47.)*.006))
            if i == 1:
                faces.append((0, 2, 1))
            elif i == 15:
                faces.append((27, 28, 29))
            elif i > 1:
                a0 = 2*i-3
                faces.append((a0, a0+1, a0+3, a0+2))
        b.mesh(verts, faces, 'yb_water_ring')
    place(b.flush())


def build(plan, col, level):
    _palette(level)
    def place(obj):
        obj.location = (*plan['origin'], 0)
        obj.rotation_euler.z = radians(plan['yaw'])
        obj.data.polygons.foreach_set('use_smooth', np.ones(len(obj.data.polygons), bool))

    for x, y in AERATORS:
        omega = 17.+4.2*sin(rotation(y))
        paths = []
        b = Kit('博翠湖 · 曝气水花', col, lod=level, uv=False)
        rng = Random(y+1913)
        b.cylinder((x, y, WATER+.036), .32, .112, 'steel', 16)
        b.cylinder((x, y, WATER+.092), .24, .031, 'black', 16)
        sway = [[(0., 0., 0.)]*len(b.v) for _ in range(2)]
        for j in range((132, 112, 34)[level]):
            a, r, _ = LOBES[j % len(LOBES)]
            a += rotation(y)+rng.gauss(0, .17 if j % 4 else .42)
            run = max(2.05, min(4.78, r-NOZZLE+rng.gauss(0, .41)))
            speed = rng.uniform(4.27, 6.)
            paths.append((a, run, speed))
            _stem(b, sway, x, y, a, run, speed, rng, omega)
        obj = b.flush()
        place(obj)
        if level == 2:
            _web_wakes(col, rng, x, y, place)
            continue
        for j, key in enumerate(_keys(obj, *sway, ('水柱起伏 1', '水柱起伏 2'), centre=.5)):
            key.driver_add('value').driver.expression = f'0.5+0.368*sin((frame-1)*{omega/24}+{y+j*tau/4})'
        obj['nozzle_xy'] = (x, y)
        obj['landing_xy_radius'] = _flight(col, level, x, y, paths, place)

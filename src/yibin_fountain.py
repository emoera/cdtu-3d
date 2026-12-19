"""Wind-driven atomising jets and impact wakes on Bocui Lake, in metres."""
from math import atan2, cos, sin, radians, tau, sqrt, hypot, ceil
from random import Random

import numpy as np
from campuskit import Kit, material

AERATORS = ((45, 116), (49, 163), (65, 197))
GRAVITY = 9.81
WATER = -1.58
NOZZLE = .21
WIND = (.17, .074)  # half the horizontal acceleration
# The fan in Y20 spans roughly three times its height at the waterline.
# This constrains the ratio of throw to lift, not the actual pump speed.
# (azimuth on the head, landing radius before drift, dominant wavelength)
LOBES = ((.18, 2.32, .27), (.92, 2.72, .39), (1.91, 2.26, .475),
         (2.5, 2.47, .288), (3.41, 2.64, .53), (4.02, 2.16, .346),
         (4.72, 2.68, .41), (5.54, 2.52, .55), (5.96, 2.36, .29))


def rotation(y):
    """Clock the three heads independently in the local lake frame."""
    return (y*.493) % tau


def _light_through_spray(m, tint):
    """Approximate light passing through layers of subpixel water drops.

    With caustics disabled a stack of refractive droplets casts the shadow
    of a solid block. Attenuate the direct beam on each interface while
    retaining the full dielectric shader in the image and reflections.
    """
    from lookdev import Graph
    out = next(n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL')
    surface = out.inputs['Surface']
    shader = surface.links[0].from_socket
    if shader.node.type == 'MIX_SHADER':
        return
    g = Graph(m.node_tree)
    ray = g.node('LightPath', 130, 660, '入射光路')
    through = g.node('BsdfTransparent', 130, 290, '水滴透光')
    g.set(through.inputs['Color'], (tint*.97, tint, tint, 1.))
    mix = g.node('MixShader', 380, 160, '水雾透射近似')
    g.set(mix.inputs[0], ray.outputs['Is Shadow Ray'])
    g.set(mix.inputs[1], shader)
    g.set(mix.inputs[2], through.outputs[0])
    out.location.x = 650
    g.set(surface, mix.outputs[0])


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
        _light_through_spray(m, .53+.43*transmission)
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
    _light_through_spray(m, .84)
    pos = g.node('NewGeometry', -1450, -210, '水柱位置').outputs['Position']
    seconds = g.node('Value', -1440, 60, '时间，秒').outputs[0]
    seconds.driver_add('default_value').driver.expression = '(frame-1)/24'
    lift = g.vec('SCALE', (0., 0., -1.05), seconds, -1230, 40)
    flow = g.vec('ADD', pos, lift, -1010, 20)
    air = g.noise(flow, 13.5, 1.7, -790, 60, '卷入空气')
    g.set(p.inputs['IOR'], 1.333)
    g.set(p.inputs['Transmission Weight'], g.remap(air, .34, .644, .74, .045, -510, 70))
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


def _drop(b, chord, arch, start, duration, position, velocity, radius, stretch, mat,
          drift=WIND):
    """Append one droplet to a shared ballistic animation.

    Position is quadratic and velocity linear in time, so even the moving
    tips can use the same two shape keys as the centre. The transverse
    direction stays fixed while the waist tilts with the trajectory.
    """
    x, y = position
    vx, vy, vz = velocity
    speed = hypot(vx, vy)
    u, v = vx/speed, vy/speed
    ax, ay = drift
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
    if not duration:  # glTF snapshot
        return
    chord.extend((x1-x0, y1-y0, z1-z0)
                 for (x0, y0, z0), (x1, y1, z1) in zip(points, state(start+duration)))
    arch.extend([(-ax*duration**2/4, -ay*duration**2/4, GRAVITY*duration**2/8)]*6)


def _spindrift(b, chord, arch, start, period, origin, velocity, lead, rng):
    """A small group stripped off the same jet by a passing eddy.

    Keep the group together on the rise. The smallest beads lose more
    lateral momentum on the way down. Approximate horizontal drag by its
    initial value so that every bead still needs just two shape keys.
    """
    vx, vy, vz = velocity
    shear = rng.uniform(.055, .31)
    ux, uy = vx+rng.gauss(0., shear), vy+rng.gauss(0., shear)
    for _ in range(rng.randint(1, 3)):
        radius = rng.triangular(.0024, .011, .0078)
        drag = .0011/radius
        dx, dy = ux+rng.gauss(0., .075), uy+rng.gauss(0., .075)
        dz = min(vz+rng.gauss(-.06, .16), (period-2*lead)*GRAVITY/2)
        t = max(2*dz/GRAVITY+lead-period, min(-lead, start+rng.gauss(0., .022)))
        drift = (WIND[0]-drag*dx/2, WIND[1]-drag*dy/2)
        stretch = radius*rng.uniform(.88, 1.47)/sqrt(dx*dx+dy*dy+.42*dz*dz)
        _drop(b, chord, arch, t, period, origin, (dx, dy, dz), radius, stretch,
              rng.choice(('yb_spray', 'yb_foam')), drift)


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
    mist = Random(6193+y)
    count = 31 if level else 38
    lead = .059  # one frame plus clearance for the longest droplet tip
    for j in range(count):
        b = Kit('博翠湖 · 飞行水滴', col, lod=level, uv=False)
        chord, arch = [], []
        period = rng.uniform(1.355, 1.555)
        phase = (j/count+y*.01637+rng.uniform(-.38, .38)/count) % 1
        hits = []
        for angle, run, speed in paths:
            a = angle+rng.gauss(0, .047)
            vz = min((period-2*lead)*GRAVITY/2, speed+rng.gauss(0, .13))
            flight = 2*vz/GRAVITY
            start = -rng.uniform(lead, period-flight-lead)
            horizontal = run*rng.uniform(.914, 1.086)/flight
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
                spread = max(.35, (.012-radius)/.006)
                a = angle+(a-angle)*spread
                vz = min((period+start-lead)*GRAVITY/2, speed+(vz-speed)*spread)
                flight = 2*vz/GRAVITY
                core = run/flight
                horizontal = core+(horizontal-core)*spread
            origin = x+NOZZLE*cos(a), y+NOZZLE*sin(a)
            vx, vy = horizontal*cos(a), horizontal*sin(a)
            _drop(b, chord, arch, start, period, origin, (vx, vy, vz), radius, stretch, mat)
            _spindrift(b, chord, arch, start, period, origin, (vx, vy, vz), lead, mist)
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
                # Align the asymmetric crown with the impact velocity. Wind
                # has turned the trajectory away from its launch bearing.
                heading = atan2(vy+2*WIND[1]*flight, vx+2*WIND[0]*flight)
                hits.append((px, py, flight-start, heading, radius))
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
        half = width*(.82+.18*sin(4*a+height*181))
        for offset, dz in ((-half, -height-.009), (0., tip), (half, -height-.009)):
            verts.append((x+(r+offset)*u, y+(r+offset)*v, z+dz))
            chord.append((speed*period*u, speed*period*v, rise*period*(life-2*start-period)))
            arch.append((0., 0., rise*period**2/4))
        if i:
            for k in (3*i-3, 3*i-2):
                faces.append((k, k+1, k+4, k+3))
    b.mesh(verts, faces, rng.choice(('yb_foam', 'yb_spray')))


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
        # Shorter side lobes of a breaking crest disappear first. Keep
        # the peak on the central bearing so its emergence time is exact.
        offset = i/steps-.5
        edge = 1.-abs(offset)*(.56+.41*sin(5*a+radius*600))
        tip = height*(edge*sin(tau*.5*i/steps)**.5-1.)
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
    end = flight*rng.triangular(.067, .265, .137)
    # Sagitta of a parabolic interval is g*dt**2/8. Limit it to about
    # half a millimetre near the camera. Rings share vertices and normals.
    n = max(5, ceil(end/(.021, .024, .053)[b.lod]))
    sides = (5, 4, 3)[b.lod]
    phase = rng.uniform(0, tau)
    radius = rng.uniform(.009, .019)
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
        # Distort the cross-section progressively where the core pinches
        # into ligaments. Leave the nozzle itself round and stationary.
        eddy = sin(phase+53*t)
        r = radius*(1-.84*s**1.72)*(1+.24*s*eddy)
        aspect = 1+.21*s*cos(phase+39*t)
        for i in range(sides):
            w = tau*i/sides
            m, k = r*cos(w)*aspect, r*sin(w)/aspect
            verts.append((px-c*m-a*dz/length*k, py+a*m-c*dz/length*k, pz+h/length*k))
            if j:
                p, q = (j-1)*sides+i, (j-1)*sides+(i+1)%sides
                faces.append((p, q, q+sides, p+sides))
        if b.lod != 2:
            # The sine/cosine pair depends on (seconds-t), so each
            # constriction travels away from the pump with its parcel.
            # Move the tip along the local tangent (<= 1.5 mm vertical error).
            for i, key in enumerate(sway):
                w = phase+omega*t+.13*eddy+i*tau/4
                k = .068*s**1.63*(1+.32*eddy)
                drift = min(.028, .16*end)*s*s*cos(w+phase)
                bx = dx*drift-c*k*sin(w)
                by = dy*drift+a*k*sin(w)
                bz = dz*drift+.75*k*cos(w)
                pulse = (.26+1.54*s**.77)*sin(w+1.2)
                key.extend((bx+pulse*(xx-px), by+pulse*(yy-py), bz+pulse*(zz-pz))
                           for xx, yy, zz in verts[-sides:])
    faces.append(tuple(range(n*sides, (n+1)*sides)))
    b.mesh(verts, faces, 'yb_stream' if b.lod != 2 else 'yb_spray')


def _mist(col, level, x, y, place, paths):
    """Unresolved spray scatters light around the mean ballistic path."""
    from lookdev import Graph
    name = f'yb_mist_{y}'
    mat = material(name, '#e3f3ff')
    tree = mat.node_tree
    tree.nodes.clear()
    g = Graph(tree)
    # Invert the mean trajectory in the local lake frame. Estimate t² for
    # wind drift from the observed radius, then recover the flight time
    # from the corrected distance to the nozzle lip.
    span, height = 3.4, 2.12
    uvw = g.node('TexCoord', -2950, 0, '雾滴范围').outputs['Generated']
    pos = g.vec('MULTIPLY', uvw, (2*span, 2*span, height), -2700, 0)
    local = g.vec('SUBTRACT', pos, (span, span, 0.), -2500, 0)
    z = g.vec('DOT_PRODUCT', local, (0., 0., 1.), -2280, 130)
    xy = g.vec('MULTIPLY', local, (1., 1., 0.), -2280, -70)
    vx = sum(r*GRAVITY/(2*v) for _, r, v in paths)/len(paths)
    vz = sum(v for _, _, v in paths)/len(paths)
    r2 = g.vec('DOT_PRODUCT', xy, xy, -2060, -180)
    drift = g.vec('SCALE', (-WIND[0]/vx**2, -WIND[1]/vx**2, 0.), r2, -1860, -150)
    shifted = g.vec('ADD', xy, drift, -1650, -80)
    radius = g.node('VectorMath', -1440, -120, '径向距离')
    radius.operation = 'LENGTH'
    g.set(radius.inputs[0], shifted)
    r = radius.outputs['Value']
    s = g.op('SUBTRACT', r, NOZZLE, -1250, -120)
    t = g.op('DIVIDE', s, vx, -1060, -80)
    fall = g.op('MULTIPLY', t, -GRAVITY/2, -840, -290)
    rate = g.op('ADD', fall, vz, -640, -290)
    peak = g.op('MULTIPLY', rate, t, -440, -130)
    delta = g.op('SUBTRACT', z, peak, -220, -100)
    # Advect a noisy concentration along the flow. Larger ballistic
    # droplets are animated separately and still produce all impacts.
    now = g.node('Value', -1420, -640, '雾滴时间').outputs[0]
    now.driver_add('default_value').driver.expression = f'(frame-1)/24+{rotation(y)}'
    trail = g.op('SUBTRACT', t, now, -1060, -610)
    travel = g.vec('SCALE', (0., 0., vx), trail, -840, -650)
    flow = g.vec('ADD', travel, xy, -640, -650)
    cloud = g.noise(flow, 2.71, 1.68, -440, -650, '雾滴湍流', .013)
    spread = g.remap(r, .32, 2.56, .114, .65, 0, -310, '展宽')
    d = g.op('ABSOLUTE', delta, 0., 0, -100)
    d = g.op('DIVIDE', d, spread, 200, -100)
    weight = g.remap(d, .0, 1.2, 1., 0., 420, -140, '雾滴厚度')
    weight.node.interpolation_type = 'SMOOTHERSTEP'
    live = g.remap(z, .03, .38, 0., 1., 420, -420, '落水稀释')
    thin = g.remap(t, .22, 1.1, .126, .012, 420, -660, '扩散')
    noise = g.remap(cloud, .22, .73, .043, 1.91, 420, -900, '浓度起伏')
    den = g.op('MULTIPLY', weight, live, 670, -200)
    den = g.op('MULTIPLY', den, thin, 880, -340)
    den = g.op('MULTIPLY', den, noise, 1090, -450)
    scatter = g.node('VolumeScatter', 1300, -240, '雾滴散射')
    g.set(scatter.inputs['Density'], den)
    g.set(scatter.inputs['Color'], (.88, .948, .991, 1.))
    g.set(scatter.inputs['Anisotropy'], .31)
    out = g.node('OutputMaterial', 1540, -160)
    g.set(out.inputs['Volume'], scatter.outputs[0])
    mat.cycles.volume_step_rate = .56
    b = Kit('博翠湖 · 喷淋扰动 · 极细雾滴', col, lod=level, uv=False)
    b.cylinder((x, y, WATER+height/2+.005), span, height, name, 20)
    obj = b.flush()
    obj.display_type = 'WIRE'
    place(obj)


def _web_wakes(col, rng, x, y, paths, place):
    """A sparse 3D snapshot. Keep the static fallback in a single mesh."""
    b = Kit('博翠湖 · 喷淋扰动', col, lod=2, uv=False)
    for j, (angle, run, speed) in enumerate(paths):
        flight = 2*speed/GRAVITY
        u, v = cos(angle), sin(angle)
        origin = x+NOZZLE*u, y+NOZZLE*v
        velocity = u*run/flight, v*run/flight, speed
        for _ in range(rng.randint(2, 5)):
            t = flight*rng.uniform(.14, .99)
            _drop(b, None, None, t, 0, origin, velocity, rng.uniform(.008, .022),
                  rng.uniform(.004, .013), 'yb_spray')
        if j % 2:
            continue
        # The short streak of foam and its wake start at the same landing.
        px = origin[0]+run*u+WIND[0]*flight**2
        py = origin[1]+run*v+WIND[1]*flight**2
        r = rng.uniform(.09, .48)
        a = angle+rng.uniform(-1.8, .3)
        length = rng.uniform(1.1, 3.83)
        _drop(b, None, None, 0., 0., (px, py), (u, v, .08),
              rng.uniform(.023, .052), rng.uniform(.053, .117), 'yb_foam')
        # A short strip sharing both edges, with a single vertex at each
        # tip. No zero-width quads in the static glTF fallback.
        verts, faces = [], []
        steps = 7
        for i in range(steps+1):
            t = a+length*i/steps
            rad = r+.018*sin(6*t)+.008*sin(11*t)
            widths = (0., .021*sin(i*tau/(2*steps))) if 0 < i < steps else (0.,)
            for width in widths:
                verts.append((px+(rad+width)*cos(t), py+(rad+width)*sin(t),
                              WATER+.009+sin(t*47.)*.006))
            if i == 1:
                faces.append((0, 2, 1))
            elif i == steps:
                faces.append((2*i-3, 2*i-2, 2*i-1))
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
            # The outlets share a pump. Nearby jets have similar pressure,
            # with small variations in direction and tip height.
            pressure = .14*sin(3*a+y)+.07*cos(y)
            run = max(1.58, min(2.95, r-NOZZLE+.33*pressure+rng.gauss(0, .196)))
            speed = 5.24+pressure+rng.triangular(-.46, .42, .081)
            paths.append((a, run, speed))
            _stem(b, sway, x, y, a, run, speed, rng, omega)
        obj = b.flush()
        place(obj)
        if level == 2:
            _web_wakes(col, rng, x, y, paths, place)
            continue
        for j, key in enumerate(_keys(obj, *sway, ('水柱起伏 1', '水柱起伏 2'), centre=.5)):
            key.driver_add('value').driver.expression = f'0.5+0.368*sin((frame-1)*{omega/24}+{y+j*tau/4})'
        obj['nozzle_xy'] = (x, y)
        obj['landing_xy_radius'] = _flight(col, level, x, y, paths, place)
        _mist(col, level, x, y, place, paths)

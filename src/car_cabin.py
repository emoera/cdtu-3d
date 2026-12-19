"""Visible portions of the moving cars' interiors, in the body frame."""
from math import copysign, cos, sin, tau

from car_detail import _bead, _mix, _surface
from yibin_vehicles import _finish


def film_glass(mesh, scene):
    """Keep the glass of shared moving bodies independent of parked cars."""
    import bpy

    # The optics pass is normally built before traffic. Tag these late
    # windows and lamp covers for the same edge-aware mist filtering.
    tag = 'PD' if scene.get('campus') == 'pidu' else 'YB'
    mask = tag + ' glazing'
    suffix = '_road_' + tag
    for i, original in enumerate(mesh.materials):
        if not original.name.startswith('yb_autoglass_') or original.name.endswith(suffix):
            continue
        name = original.name + suffix
        mat = bpy.data.materials.get(name)
        if mat is None:
            mat = original.copy()
            mat.name = name
            tree = mat.node_tree
            # A single surface represents both faces of a laminated pane.
            # Either direction starts in air. Cycles inverts IOR on a back
            # face, so compensate before the existing 2F/(1+F) calculation.
            fresnel = next(n for n in tree.nodes if n.type == 'FRESNEL')
            ior = fresnel.inputs['IOR'].default_value
            face = tree.nodes.new('ShaderNodeNewGeometry')
            face.location = (-1360, 430)
            ratio = tree.nodes.new('ShaderNodeMath')
            ratio.location = (-1100, 310)
            ratio.label = '薄玻璃双面折射率'
            ratio.operation = 'MULTIPLY_ADD'
            ratio.inputs[1].default_value = 1./ior-ior
            ratio.inputs[2].default_value = ior
            tree.links.new(face.outputs['Backfacing'], ratio.inputs[0])
            tree.links.new(ratio.outputs[0], fresnel.inputs['IOR'])
            coverage = tree.nodes.new('ShaderNodeOutputAOV')
            coverage.location = (160, -465)
            coverage.aov_name = mask
            coverage.label = '车窗与灯罩覆盖率'
            coverage.inputs['Value'].default_value = 1.
        mesh.materials[i] = mat


def _pad(b, x, y, z, sections, fabric, edge, n):
    """Upholstered panel with a rolled top edge and raised side bolsters."""
    def soften(t):
        return copysign(abs(t)**.61, t)

    sides = []
    for j in range(n):
        u, v = soften(cos(tau*j/n)), soften(sin(tau*j/n))
        sides.append([(x+w*u, y+dy+d*v+bolster*(u*u)*min(0., v), z+dz)
                      for dz, dy, w, d, bolster in sections])

    def seam(j, i):
        return edge if abs(cos(tau*(j+.5)/n)) > .64 else fabric

    _surface(b, sides, seam, closed=True)
    b.face([row[0] for row in sides][::-1], edge)
    b.face([row[-1] for row in sides], fabric)


def _seats(b, f, fabric, piping):
    c = f.body
    z = c.belt
    near = b.lod < 2
    n = 16 if near else 8
    # The shoulders in _driver sit 320 mm aft of the header. Keep the
    # centre panel in contact with the upper back and clear of the head.
    front = c.header+.504
    second = min(1.028, c.roof_end+.084)
    for y in (front, second):
        rear = y == second
        for s in (-1, 1):
            x = .219*c.width*s
            shape = [(-.045, -.031, .227, .077, .032),
                     (.055, -.01, .227, .079, .055),
                     (.129, .008, .219, .073, .052),
                     (.152, .016, .201, .066, .037),
                     (.176, .022, .149, .055, .016),
                     (.18, .024, .121, .036, 0.)]
            if near:
                shape[:0] = [(-.329, -.073, .206, .084, .016),
                             (-.206, -.055, .222, .091, .036)]
                _pad(b, x, y-.237, z, [(-.378, .0, .212, .199, 0.),
                                       (-.333, .0, .231, .225, 0.),
                                       (-.299, .0, .218, .205, 0.),
                                       (-.288, .0, .164, .183, 0.)], fabric, piping, n)
            else:
                shape = [shape[k] for k in (0, 2, 4)]
            _pad(b, x, y, z, shape, fabric, piping, n)
            h = z+(.197 if rear else .219)
            for dx in (-.072, .072):
                b.rod((x+dx, y+.025, z+.151), (x+dx, y+.042, h+.025),
                      .0064, 'steel', n=8 if near else 4)
            shape = [(-.011, -.009, .088, .046, 0.), (.004, -.007, .117, .063, 0.),
                     (.055, .001, .123, .067, .01), (.112, .013, .116, .062, 0.),
                     (.141, .017, .088, .041, 0.), (.144, .017, .063, .03, 0.)]
            if not near:
                shape = [shape[k] for k in (0, 1, 3, 4)]
            _pad(b, x, y+.04, h, shape, fabric, piping, n)
    # Lower middle section of the rear bench and its two shoulder straps.
    _pad(b, 0., second, z, [(-.04, -.024, .188, .058, 0.),
                            (.099, 0., .186, .062, 0.),
                            (.15, .018, .163, .044, 0.)], fabric, piping, n)
    if near:
        for s in (-1, 1):
            strap = [(s*(.219*c.width+.142), second+.054, z+.168),
                     (s*(.219*c.width+.137), second-.011, z+.181),
                     (s*(.219*c.width+.121), second-.077, z+.125),
                     (s*(.219*c.width+.078), second-.109, z+.025)]
            _surface(b, [[(x+dx, y, k) for dx in (-.021, .021)] for x, y, k in strap],
                     'black')


def _dash(b, c, trim, vinyl):
    w, z, p = c.width*.5, c.belt, c.header
    near = b.lod < 2
    rows = []
    for u in (-1., -.87, -.63, -.42, 0., .42, .63, .87, 1.):
        sweep = u*u
        front = c.cowl+.092+.122*sweep
        aft = p-.19-.043*sweep
        rows.append([(.824*w*u, y, z+dk-.02*sweep) for y, dk in
                     ((front, -.023), (front+.068, .034), (aft-.135, .073),
                      (aft-.056, .075), (aft-.021, .068), (aft, .038), (aft, -.045))])
    _surface(b, rows, vinyl)
    # Soft instrument binnacle with an overhanging lip and dark gauge face.
    x = .219*c.width
    panel = _finish(b, '23333d', .24, .18, .26)
    strips = []
    for u in (-1., -.88, -.71, -.44, 0., .44, .71, .88, 1.):
        top = z+.073+.073*(1.-u*u)**.56
        strips.append([(x+.189*u, p-.413, z+.059), (x+.188*u, p-.289, top-.007),
                       (x+.188*u, p-.209, top), (x+.186*u, p-.195, top-.007),
                       (x+.179*u, p-.214, top-.018), (x+.176*u, p-.215, z+.058)])
    _surface(b, strips, lambda j, i: panel if i == 4 else vinyl)
    if near:
        for dx in (-.069, .069):
            b.rod((x+dx, p-.216, z+.092), (x+dx, p-.212, z+.092),
                  .032, trim, n=20)
            b.rod((x+dx-.015, p-.211, z+.111), (x+dx, p-.211, z+.092),
                  .0012, 'silver', n=5)
        # Defroster vents visible through the windscreen.
        for s in (-1, 1):
            for offset in (0., .015, .03):
                start = (s*.067, c.cowl+.234+offset, z+.058+.1*offset)
                end = (s*.49, c.cowl+.274+offset, z+.052+.1*offset)
                b.rod(start, end, .0045, trim, n=6)
    # Centre display, seat-facing and attached to a padded shroud.
    b.box((0., p-.251, z+.091), (.241, .022, .117), trim)
    b.box((0., p-.239, z+.094), (.223, .003, .098), panel)


def cabin(b, f, trim, skin, rear_wiper):
    """Use actual roof stations as mounts for the mirror and hatch wiper."""
    c = f.body
    w, z, h = c.width*.5, c.belt, c.height
    near = b.lod < 2
    fabric = (b.define('auto_oat_seats', '#968774', .82) if f.electric else
              b.define('auto_cloth', '#454549', .87))
    piping = (b.define('auto_oat_bolsters', '#7b6d60', .69) if f.electric else
              b.define('auto_bolsters', '#303032', .74))
    vinyl = b.define('auto_dash', '#25272a', .78)
    # The parcel shelf ends at the rear seat. A shallower browser cabin
    # retains a flat opaque lower insert between the seats.
    start = min(1.06, c.roof_end+.1) if near else c.cowl+.225
    _surface(b, [[(x, y, z+.026*y+.009) for y in (start, c.sill-.166)]
                 for x in (-.84*w, .84*w)], vinyl)
    if near:
        # Arm rest, console and matching door caps in the recessed cabin.
        _pad(b, 0., -.178, z, [(-.363, 0., .128, .435, 0.),
                               (-.191, 0., .119, .414, 0.),
                               (-.166, 0., .113, .397, 0.)], vinyl, trim, 14)
        _pad(b, 0., .019, z, [(-.169, 0., .112, .154, 0.),
                              (-.114, 0., .115, .154, 0.),
                              (-.104, 0., .102, .14, 0.)], piping, piping, 12)
        for side in (-1, 1):
            x = side*.803*w
            b.box((x, .016, z-.118), (.057, 1.45, .109), vinyl)
            for y in (-.417, .464):
                b.rod((x-side*.032, y, z-.089), (x-side*.039, y+.118, z-.081),
                      .009, 'steel', n=6)
    _seats(b, f, fabric, piping)
    _dash(b, c, trim, vinyl)
    mid = len(skin[0])//2
    base = skin[4][mid]
    centre = (0., c.header+.073, h-.164)
    b.rod(base, centre, .018, trim, n=8, r2=.011)
    b.sphere(centre, (.129, .031, .044), trim, n=14 if near else 8, rings=6 if near else 4)
    if near:
        b.sphere((0., centre[1]+.012, centre[2]), (.116, .023, .036),
                 _finish(b, '75838a', .125, .82, .22), n=14, rings=6)
    if rear_wiper:
        step = 1 if near else 2
        path = []
        for j in range(mid//2, mid+mid//3+1, step):
            x, y, k = _mix(skin[14][j], skin[13][j], .22)
            path.append((x, y+.009, k+.006))
        _bead(b, path, .008, .005, trim, n=6 if near else 4)
        x, y, k = skin[14][mid]
        pivot = (x, y+.029, k+.016)
        b.rod((x, y, k), pivot, .016, trim, n=8)
        b.rod(pivot, path[len(path)//2], .009, trim, n=6)

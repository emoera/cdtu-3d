"""Long windows and projecting stairs of S11 and S12, in facade metres.

The reverse lake photograph in docs/yibin/facades.md shows blue-grey lights
of unequal brightness between pale stair towers. Y21 shows the narrow end
wall. The recess depths, blind positions and finish are estimates. The far
tower was partly screened during construction in the reverse view.
"""

from yibin_rooms import glass


def _paint(b):
    """The narrow returns and the front face share continuous runoff marks."""
    from lookdev import Graph
    m = b.define('cdtuf_staircoat', '#d8d5cd', .8)
    shader = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if shader.inputs['Base Color'].is_linked:
        return
    g = Graph(m.node_tree)
    xyz = g.node('NewGeometry', -1500, 180, '两楼共用的世界坐标').outputs['Position']
    vertical = g.vec('MULTIPLY', xyz, (1., 1., .105), -1280, 340)
    wet = g.noise(vertical, 1.57, 3., -1050, 340, '浅色粉刷雨痕')
    dry = g.noise(xyz, .176, 3.8, -1050, -15, '粉刷色差')
    runoff = g.remap(wet, .32, .68, .887, 1., -830, 340)
    finish = g.remap(dry, .32, .69, .91, 1.055, -830, -15)
    tone = g.op('MULTIPLY', runoff, finish, -595, 220)
    base = g.vec('SCALE', tuple(m.diffuse_color)[:3], tone, -360, 220)
    g.set(shader.inputs['Base Color'], base)


def window(f, x, z, width, height, rng):
    """Keep the centre mullion and transom. The cavity ends at out = -.23."""
    # Short opaque backing just ahead of the solid building. Set the blinds
    # behind the two lights so they share the actual reflection of the sky.
    f.sheet(x, -.218, z, width, height, rng.choice(('cdtuf_shadow', 'room_lead')))
    grade = rng.choice((1, 1, 2, 2, 3))
    if rng.random() < .32:
        span = width * rng.uniform(.29, .93)
        side = rng.choice((-1, 1))
        centre = x + side * (width - span) / 2
        drop = height * rng.uniform(.48, .97)
        f.sheet(centre, -.181, z + (height - drop) / 2, span, drop,
                rng.choice(('cdtuf_curtain', 'room_filter', 'room_shade2')))
    for side in (-1, 1):
        tint = grade + rng.choice((-1, 0, 0, 0, 1))
        f.sheet(x + side * width / 4, -.109, z, width / 2, height, glass(tint))


def stairs(f, x, width, height, floors):
    """Recess the two stacks of lights within the existing stair envelope."""
    _paint(f.b)
    pitch = height / floors
    top = height + 5.28
    front, depth = 1.173, .38
    pane, rise = .83, 1.32
    offset = width * .313
    # Keep the rear of the stair enclosure closed above the roof deck.
    rear = 1.96 - depth
    f.box(x, front - depth - rear / 2, top / 2, width, rear, top, 'cdtuf_staircoat')

    def wall(u, span, low, high):
        f.box(u, front - depth / 2, (low + high) / 2, span, depth, high - low,
              'cdtuf_staircoat')

    wall(x, 2 * offset - pane, 0, top)
    edge = width / 2 - offset - pane / 2
    for side in (-1, 1):
        wall(x + side * (width - edge) / 2, edge, 0, top)
        u = x + side * offset
        low = 0.
        for i in range(floors + 1):
            z = (i + .5) * pitch
            wall(u, pane, low, z - rise / 2)
            f.sheet(u, front - .32, z, pane, rise, 'cdtuf_shadow')
            f.sheet(u, front - .14, z, pane, rise, glass(2))
            low = z + rise / 2
        wall(u, pane, low, top)

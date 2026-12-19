"""The raised, traditional wordmark on the splayed wall at Zhongxin Avenue.

The university's recruitment film BV1YM4y1E7S6 at 02:20.5 and 02:24.5
shows the same brush forms at both campuses. The Pidu letters sit on
distinct dark stone slabs. Use the measured strokes in yibin_landmarks,
never a font fallback. Both the joints and lettering follow the batter.
"""
from math import hypot


class _Face:
    def __init__(self, kit, centre, depths, heights):
        self.kit = kit
        self.b = self
        self.lod = kit.lod
        self.y0 = centre - depths[0]
        self.z0 = heights[0]
        self.slope = (depths[0] - depths[1]) / (heights[1] - self.z0)
        self.c = 1. / hypot(1., self.slope)

    def pt(self, x, depth, z):
        y = self.y0 + (z - self.z0) * self.slope
        return x, y + depth * self.c, z - depth * self.c * self.slope

    def mesh(self, verts, faces, material):
        assert material == 'yb_brass'
        self.kit.mesh(verts, faces, 'pd_gate_leaf_gold')


def install(kit, yc, widths, depths, heights):
    from yibin_landmarks import _brush, _NAME
    face = _Face(kit, yc, depths, heights)
    kit.define('pd_gate_leaf_gold', '#f4d277', .223, .63)
    for i, tone in enumerate(('#30343d', '#323741', '#2c3039')):
        kit.define(f'pd_mirror_stone{i}', tone, .174 + i*.028, .073)
    z0, z1 = heights
    bw, tw = widths
    # The slab joints in the front view fall midway between neighbouring
    # strokes. Use one slightly bevelled outer arris at every reveal. The
    # structural backing remains unbroken, including the back and ends.
    pitch = 1.53
    spans = list(range(-3, 4))
    layout = [(None, -3), *zip(spans, spans[1:]), (3, None)]
    for i, (l, r) in enumerate(layout):
        tone = (2, 1, 2, 0, 1, 0, 1, 2)[i]
        v, f = [], []
        for depth, inset in ((.001, .0025), (-.019, .0025), (-.022, .0055)):
            for top, left in ((False, True), (False, False), (True, False), (True, True)):
                z = z1-inset if top else z0+inset
                w = bw - (bw-tw)*(z-z0)/(z1-z0)
                x = ((-w if l is None else pitch*l) + inset if left
                     else (w if r is None else pitch*r) - inset)
                v.append(face.pt(x, depth, z))
        f.extend([(3, 2, 1, 0), (8, 9, 10, 11)])
        for k in (0, 4):
            for j in range(4):
                a, b = k+j, k+(j+1)%4
                f.append((a, b, b+4, a+4))
        kit.mesh(v, f, f'pd_mirror_stone{tone}')
    # Bounding heights and baselines from the visible 6-letter run. Short
    # 工 and the taller descender of 都 share the same optical centre.
    for i, strokes in enumerate(_NAME):
        z = 1.589 + (0., .012, -.007, .018, -.008, -.015)[i]
        size = (1.137, 1.108, 1.055, 1.109, 1.124, 1.131)[i]
        _brush(face, (i-2.5)*pitch, z, size, strokes, bevel=True)

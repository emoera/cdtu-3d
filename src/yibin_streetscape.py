"""Campus streetscape, wayfinding totems and civic furniture for Yibin campus.

All placements are in world survey metres, verified against data/yibin/site.json
for paving/asphalt grounding, building clearance, water clearance and prop
separation. New materials use the `ybs_` prefix. Web LOD (lod=2) keeps only
major landmarks and shelters lightweight.
"""
from collections import Counter
from math import atan2, cos, hypot, pi, sin, tau

from campuskit import Kit
import yibin_curb_detail

_COLOURS = {
    'totem_dark': ('#363e46', .42, .38),
    'totem_bronze': ('#8d6546', .38, .56),
    'totem_map': ('#b9beb8', .56, .05),
    'totem_red': ('#96322c', .46, .12),
    'map_green': ('#6f8769', .58, .02),
    'map_water': ('#5b7e8d', .48, .06),
    'map_ink': ('#4b535b', .52, .12),
    'bin_blue': ('#25629a', .42, .15),
    'bin_green': ('#2f7a4b', .42, .15),
    'bin_red': ('#b2362d', .42, .15),
    'bin_grey': ('#5d6469', .48, .18),
    'canopy_glass': ('#89a6b5', .18, .28),
    'wood': ('#9c6b43', .64, .02),
    'iron': ('#3d4245', .58, .66),
    'buoy_red': ('#d43726', .38, .06),
    'buoy_white': ('#f0efe8', .42, .02),
    'steel': ('#b2b7bc', .28, .82),
    'granite': ('#aba79e', .72, .02),
    'kiosk_blue': ('#2e5575', .36, .26),
    'charge_box': ('#e2e5e8', .42, .18),
    'globe_white': ('#f0ede5', .22, .02),
    'booth_blue': ('#286299', .38, .22),
    'booth_white': ('#e8eae8', .46, .06),
    'banner_red': ('#b8322c', .64, .02),
    'banner_blue': ('#235a96', .64, .02),
    'dock_timber': ('#5c3e2b', .68, .02),
    'safety_yellow': ('#e5b82e', .42, .08),
    'white_granite': ('#dcdad3', .62, .02),
    'gravel_dark': ('#4a4e54', .92, .0),
    'bamboo_cane': ('#6a8844', .54, .0),
    'bamboo_leaf': ('#386634', .68, .0),
    'composite_wood': ('#d68054', .58, .04),
    'limestone': ('#cbc9c2', .82, .02),
    'pav_terracotta': ('#c86c40', .54, .10),
    'pav_grass': ('#4d7d3d', .86, .0),
    'pav_glass': ('#26343e', .12, .38),
}


def _palette(b):
    for name, (colour, rough, metal) in _COLOURS.items():
        b.define('ybs_' + name, colour, rough, metal)
    mg = b.define('ybs_totem_glow', '#fff7e8', .18, .02)
    if getattr(mg, 'node_tree', None):
        p = next((n for n in mg.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if p:
            p.inputs['Emission Color'].default_value = (1.0, .96, .86, 1.0)
            p.inputs['Emission Strength'].default_value = 4.2


class _Local:
    """Local metric frame anchored at (x, y, z) with yaw rotation around Z."""
    def __init__(self, b, x, y, z, angle):
        self.b, self.lod = b, b.lod
        self.x, self.y, self.z = x, y, z
        self.a = angle
        self.c, self.s = cos(angle), sin(angle)

    def pt(self, u, v, w):
        return (self.x + self.c * u - self.s * v,
                self.y + self.s * u + self.c * v,
                self.z + w)

    def box(self, u, v, w, sx, sy, sz, mat, rot=0.):
        self.b.box(self.pt(u, v, w), (sx, sy, sz), mat, self.a + rot)

    def cylinder(self, u, v, w, r, h, mat, n=10, r2=None):
        self.b.cylinder(self.pt(u, v, w), r, h, mat, n=n, r2=r2)

    def rod(self, p, q, r, mat, n=8, r2=None):
        self.b.rod(self.pt(*p), self.pt(*q), r, mat, n=n, r2=r2)

    def face(self, pts, mat):
        self.b.face([self.pt(*p) for p in pts], mat)


# Verified collision-free paving/promenade anchor points from site.json.
# (x, y, z, angle_rad)
WAYFINDING_TOTEMS = (
    (320.0, -58.0, .134, 1.21),     # Gate-emblem east promenade (clear of tree line)
    (240.0, -50.0, .134, 1.21),     # Zaoqing / Pengbing crossroads
    (155.0, -18.0, .134, 1.21),     # Library south plaza
    (74.5, 61.5, .134, 2.15),       # Library north / lake approach
    (203.0, 131.0, .134, 1.21),     # Cuizhu canteen plaza
    (85.5, 198.0, .134, 2.70),      # Zhixing dorm avenue fork
    (-171.0, 138.0, .134, -.76),    # Activity centre / sports junction
    (-25.0, -21.0, .134, .81),      # Yuebin / Zhonghong crossroads
    (-284.0, 65.0, .134, .81),      # Phase-2 dorm / canteen junction
)

WASTE_CLUSTERS = (
    (217.0, -127.0, .134, 1.21),    # Zaoqing teaching plaza
    (266.0, 16.5, .134, 1.21),      # Pengbing teaching plaza
    (183.0, 160.0, .134, 1.21),     # Cuizhu canteen east flank
    (78.0, 220.5, .134, 2.75),      # Zhixing north dorm court
    (-233.0, -6.0, .134, .81),      # Phase-2 canteen approach
    (-182.0, 152.0, .134, -.76),    # West sports complex plaza
)

DRINKING_VENDING_KIOSKS = (
    (135.0, -35.0, .134, 1.21),     # Library south terrace
    (260.0, 122.5, .134, 1.21),     # East basketball/badminton approach
    (-227.5, 189.0, .134, -.76),    # West stadium / gym plaza
    (-203.0, 41.0, .134, .81),      # Phase-2 canteen plaza
)

EBIKE_CHARGING_SHEDS = (
    (124.0, 184.0, .134, 2.70),     # Zhixing east/west dorm court
    (43.0, 222.0, .134, 2.76),      # Zhixing north dorm court
    (-324.5, 103.0, .134, .81),     # Phase-2 dorm S03 apron
    (-366.0, 27.0, .134, 1.05),     # Phase-2 dorm S04 apron
)

SHUTTLE_SHELTERS = (
    (297.0, -129.0, .134, -.36),    # Gate ring road stop
    (61.0, -37.5, .134, 2.15),      # Library west ring stop
    (-196.5, 110.0, .134, -.76),    # Sports / activity ring stop
    (120.0, 123.0, .134, 2.70),     # Dorm avenue north stop
)

LAKESIDE_PROMENADE = (
    (-208.89, -21.58, .0, .942),
    (-161.70, 42.63, .0, .672),
    (-77.41, 166.44, .0, .378),
    (-16.70, 128.44, .0, -.591),
    (58.82, 123.03, .0, -.370),
    (36.43, 65.99, .0, -2.063),
    (-15.26, 65.55, .0, 3.083),
    (-173.82, -80.42, .0, -2.702),
)

# 5-globe lotus classical courtyard lamps along University Rd / Main Gate front strip (Y21).
LOTUS_LAMPS = (
    (360.2, -141.1, .0, 1.21),
    (364.4, -129.9, .134, 1.21),
    (368.6, -118.6, .134, 1.21),
    (372.2, -109.3, .134, 1.21),
    (382.0, -83.1, .134, 1.21),
    (385.5, -73.7, .134, 1.21),
    (389.7, -62.5, .134, 1.21),
    (394.0, -51.2, .0, 1.21),
)

# Blue/white security guard booth & red/blue vertical avenue lamp banners along Phase-2 avenue (Y44).
GUARD_BOOTHS = (
    (-274.0, 106.0, .134, .81),     # Phase-2 dorm / canteen main avenue junction
)

LAMP_BANNERS = (
    (-262.0, 106.0, .134, .81),
    (-262.0, 82.0, .134, .81),
    (-250.0, 70.0, .134, .81),
    (-286.0, 78.0, .0, .81),
    (-298.0, 56.0, .0, .81),
    (-235.0, 88.0, .0, .81),
)


def _wayfinding_totem(f):
    """Brushed-slate and satin-bronze campus directional wayfinding monolith."""
    # Dressed granite plinth and recessed steel base collar.
    f.box(0, 0, .09, .86, .42, .18, 'ybs_granite')
    f.box(0, 0, .21, .76, .20, .06, 'ybs_steel')
    f.box(0, 0, 1.38, .72, .16, 2.34, 'ybs_totem_dark')
    # Warm satin-bronze vertical side fins and chamfered top cap.
    for s in (-1, 1):
        f.box(s * .39, 0, 1.38, .062, .20, 2.38, 'ybs_totem_bronze')
    f.box(0, 0, 2.59, .86, .22, .065, 'ybs_totem_bronze')
    # Muted red header accent band, upper schematic map window & lower fine legend.
    for side in (-1, 1):
        f.box(0, side * .085, 2.34, .64, .016, .24, 'ybs_totem_red')
        f.box(0, side * .085, 1.82, .60, .014, .62, 'ybs_totem_map')
        f.box(0, side * .085, 1.18, .60, .014, .54, 'ybs_totem_dark')
        if f.lod < 2:
            # Upper schematic campus map blocks (green hills/lawns, Bocui Lake, wings).
            f.box(-.08, side * .094, 1.86, .34, .006, .42, 'ybs_map_green')
            f.box(.12, side * .095, 1.88, .18, .006, .20, 'ybs_map_water')
            for bx, bz, bw, bh in ((-.16, 1.72, .12, .07), (-.02, 1.78, .11, .09),
                                   (.14, 1.70, .13, .08), (-.12, 1.94, .10, .08)):
                f.box(bx, side * .096, bz, bw, .006, bh, 'ybs_totem_map')
            # Thin bronze divider bezel between map and directional legend.
            f.box(0, side * .093, 1.48, .62, .012, .024, 'ybs_totem_bronze')
            # Fine recessed directional rules & subtle bronze arrow tabs (not thick stripes).
            for k in range(4):
                z = 1.38 - k * .12
                f.box(-.04, side * .095, z, .42, .006, .012, 'ybs_map_ink')
                f.box(.22, side * .095, z, .055, .006, .016, 'ybs_totem_bronze')
            # Brushed steel lower kick-bezel (no harsh daytime self-illumination).
            f.box(0, side * .092, .88, .60, .012, .026, 'ybs_steel')


def _waste_cluster(f):
    """Four-bin sorted recycling station under a sloped timber-and-steel canopy."""
    # Concrete pad and four colour-coded sorting bins.
    f.box(0, 0, .04, 2.55, .96, .08, 'concrete')
    bins = ('ybs_bin_blue', 'ybs_bin_green', 'ybs_bin_red', 'ybs_bin_grey')
    for i, mat in enumerate(bins):
        ux = (i - 1.5) * .56
        f.box(ux, .02, .52, .48, .50, .88, mat)
        f.box(ux, .02, .98, .50, .52, .06, 'ybs_totem_dark')
        if f.lod < 2:
            # Front disposal chute aperture & stainless trim plate.
            f.box(ux, -.24, .78, .34, .03, .16, 'black')
            f.box(ux, -.24, .46, .26, .02, .18, 'ybs_buoy_white')
    # Slim weather canopy on rear twin posts.
    for s in (-1, 1):
        f.box(s * 1.18, .34, 1.12, .08, .08, 2.16, 'ybs_totem_dark')
        f.rod((s * 1.18, .34, 2.16), (s * 1.18, -.48, 2.28), .036, 'ybs_totem_dark', n=6)
    f.face([(-1.32, -.52, 2.30), (1.32, -.52, 2.30),
            (1.32, .46, 2.16), (-1.32, .46, 2.16)], 'ybs_totem_dark')
    if f.lod < 2:
        # Slatted timber rear modesty screen & header fascia.
        for k in range(5):
            f.box(0, .38, 1.18 + k * .18, 2.28, .035, .11, 'ybs_wood')
        f.box(0, -.52, 2.24, 2.64, .05, .14, 'ybs_totem_bronze')


def _drinking_vending_kiosk(f):
    """Combined stainless drinking-water station and self-service vending kiosk."""
    f.box(0, 0, .04, 3.35, 1.38, .08, 'concrete')
    # Dual-height stainless outdoor drinking fountain on left side.
    fx = -1.05
    f.box(fx, .05, .50, .86, .58, .92, 'ybs_steel')
    f.box(fx - .20, -.04, .98, .36, .36, .08, 'ybs_steel')  # adult basin
    f.box(fx + .22, -.04, .76, .34, .34, .08, 'ybs_steel')  # lower basin
    if f.lod < 2:
        f.box(fx - .20, -.04, 1.04, .28, .28, .02, 'ybs_totem_dark')
        f.rod((fx - .20, .08, 1.02), (fx - .20, .04, 1.16), .012, 'ybs_steel', n=6)
        f.rod((fx + .22, .08, .80), (fx + .22, .04, .94), .012, 'ybs_steel', n=6)
    # Self-service beverage/snack vending machine on right side.
    vx = .68
    f.box(vx, .06, 1.00, 1.24, .82, 1.92, 'ybs_kiosk_blue')
    f.box(vx - .10, -.36, 1.18, .84, .03, 1.16, 'glass_light')
    f.box(vx - .10, -.33, 1.18, .78, .03, 1.10, 'ybs_totem_dark')
    if f.lod < 2:
        row_mats = ('ybs_bin_blue', 'ybs_buoy_white', 'ybs_bin_green', 'ybs_bin_red')
        for r_i in range(4):
            rz = .76 + r_i * .26
            f.box(vx - .10, -.34, rz, .74, .035, .018, 'ybs_steel')
            for c_i in range(4):
                cx = vx - .36 + c_i * .17
                f.box(cx, -.34, rz + .075, .085, .025, .12, row_mats[(r_i + c_i) % 4])
    f.box(vx + .44, -.36, 1.12, .18, .04, .56, 'ybs_totem_dark')
    f.box(vx - .10, -.36, .36, .76, .06, .24, 'black')
    # Protective steel & polycarbonate canopy over both units.
    for s in (-1, 1):
        f.box(s * 1.56, .48, 1.24, .09, .09, 2.40, 'ybs_totem_dark')
        f.rod((s * 1.56, .48, 2.38), (s * 1.56, -.66, 2.52), .042, 'ybs_totem_dark', n=6)
    f.face([(-1.72, -.70, 2.54), (1.72, -.70, 2.54),
            (1.72, .58, 2.38), (-1.72, .58, 2.38)], 'ybs_canopy_glass')
    f.box(0, -.70, 2.52, 3.44, .06, .10, 'ybs_totem_dark')


def _ebike_charging_shed(f):
    """Covered modular e-bike parking & smart charging shed near dormitories."""
    length = 7.6
    depth = 2.65
    h = 2.48
    f.box(0, 0, .035, length + .4, depth + .4, .07, 'concrete')
    bays = 4
    for i in range(bays + 1):
        u = (i / bays - .5) * length
        f.box(u, depth * .36, h * .5, .10, .10, h, 'ybs_totem_dark')
        f.box(u, depth * .36, .10, .24, .24, .20, 'concrete')
        # Curved/sloped cantilevered steel roof rib.
        f.rod((u, depth * .48, h - .14), (u, -depth * .52, h + .22), .046, 'ybs_totem_dark', n=6)
        if f.lod < 2:
            f.rod((u, depth * .36, h * .64), (u, -depth * .16, h + .08), .028, 'ybs_steel', n=6)
    # Translucent polycarbonate sloped roof shell and purlins.
    f.face([(-length * .52, -depth * .54, h + .25), (length * .52, -depth * .54, h + .25),
            (length * .52, depth * .50, h - .12), (-length * .52, depth * .50, h - .12)],
           'ybs_canopy_glass')
    for vy, vz in ((-depth * .50, h + .22), (0., h + .06), (depth * .46, h - .12)):
        f.box(0, vy, vz, length + .3, .06, .06, 'ybs_totem_dark')
    # Rear smart charging power rail, socket boxes & steel wheel-stop bar.
    f.box(0, depth * .30, 1.12, length - .2, .08, .16, 'ybs_charge_box')
    f.box(0, depth * .18, .12, length - .3, .06, .08, 'ybs_steel')
    if f.lod < 2:
        for i in range(8):
            ux = (i - 3.5) * (length / 8.5)
            f.box(ux, depth * .24, 1.12, .16, .06, .20, 'ybs_totem_dark')
            f.box(ux, depth * .20, 1.16, .08, .02, .05, 'ybs_bin_green')
        # Red fire-extinguisher cabinet at one end post.
        f.box(length * .5 + .22, depth * .32, .42, .32, .26, .74, 'ybs_buoy_red')


def _shuttle_shelter(f):
    """Campus electric shuttle stop shelter with waiting bench & route lightbox."""
    length = 4.6
    depth = 1.65
    h = 2.52
    f.box(0, 0, .04, length + .4, depth + .4, .08, 'concrete')
    # Twin dark-steel rear stanchions & cantilevered roof canopy.
    for s in (-1, 1):
        f.box(s * 1.95, .62, h * .5, .12, .12, h, 'ybs_totem_dark')
        f.rod((s * 1.95, .62, h - .06), (s * 1.95, -.95, h + .04), .055, 'ybs_totem_dark', n=6)
    f.box(0, -.16, h + .04, length + .45, depth + .35, .11, 'ybs_totem_dark')
    if f.lod < 2:
        f.box(0, -.16, h - .02, length + .25, depth + .15, .02, 'ybs_canopy_glass')
        # Rear laminated wind-screen glazing.
        f.box(0, .62, 1.32, 3.75, .025, 1.95, 'glass_light')
        f.box(0, .62, 2.32, 3.85, .06, .06, 'ybs_steel')
        f.box(0, .62, .34, 3.85, .06, .06, 'ybs_steel')
    # Campus shuttle route-map display box on right side.
    f.box(1.52, .56, 1.34, .96, .16, 1.56, 'ybs_totem_dark')
    for s in (-1, 1):
        f.box(1.52, .56 + s * .085, 1.36, .82, .016, 1.34, 'ybs_totem_map')
        if f.lod < 2:
            f.box(1.52, .56 + s * .095, 1.40, .64, .006, .024, 'ybs_totem_bronze')
            for stop_i in range(4):
                sx = 1.26 + stop_i * .17
                f.box(sx, .56 + s * .097, 1.40, .042, .008, .042, 'ybs_totem_red')
            for row_i in range(3):
                f.box(1.52, .56 + s * .095, 1.14 - row_i * .14, .56, .006, .014, 'ybs_map_ink')
    f.box(1.52, .47, 1.94, .82, .02, .18, 'ybs_totem_red')
    # Slatted timber waiting bench.
    f.box(-.58, .32, .45, 2.45, .44, .055, 'ybs_wood')
    for ux in (-1.58, -.58, .42):
        f.box(ux, .32, .22, .07, .38, .44, 'ybs_totem_dark')


def _lakeside_bench(f):
    """Dressed granite lakeside promenade block bench with timber seat slats."""
    # Two monolithic granite pedestals + broad granite/timber seat deck.
    for s in (-1, 1):
        f.box(s * .68, 0, .20, .32, .50, .40, 'ybs_granite')
    f.box(0, 0, .44, 1.92, .56, .10, 'ybs_granite')
    if f.lod < 2:
        for k in range(3):
            f.box(0, (k - 1) * .15, .505, 1.84, .11, .032, 'ybs_wood')


def _lifebuoy_post(f):
    """Lakeside emergency safety lifebuoy ring on red-and-white post."""
    f.box(0, 0, .06, .34, .34, .12, 'concrete')
    f.cylinder(0, 0, .82, .048, 1.56, 'ybs_buoy_white', n=10)
    f.cylinder(0, 0, 1.48, .052, .22, 'ybs_buoy_red', n=10)
    f.cylinder(0, 0, 1.62, .064, .05, 'ybs_totem_dark', n=10)
    # Angled protective cap hood & hanging red/white segmented lifebuoy ring.
    f.box(0, -.06, 1.54, .68, .24, .04, 'ybs_buoy_red')
    cz = 1.12
    segs = 12 if f.lod < 2 else 8
    r_ring = .27
    for i in range(segs):
        a0, a1 = tau * i / segs, tau * (i + 1) / segs
        p0 = (r_ring * cos(a0), -.08, cz + r_ring * sin(a0))
        p1 = (r_ring * cos(a1), -.08, cz + r_ring * sin(a1))
        mat = 'ybs_buoy_white' if i % 3 == 0 else 'ybs_buoy_red'
        f.rod(p0, p1, .052, mat, n=6)


def _lotus_lamp(f):
    """Classical five-globe lotus courtyard streetlamp along University Rd front (Y21)."""
    # Granite base plinth & fluted dark-iron tapered column.
    f.box(0, 0, .14, .44, .44, .28, 'ybs_granite')
    f.cylinder(0, 0, .52, .14, .52, 'ybs_totem_dark', n=10, r2=.10)
    f.cylinder(0, 0, 2.38, .072, 3.35, 'ybs_totem_dark', n=10, r2=.048)
    f.cylinder(0, 0, 4.02, .095, .10, 'ybs_totem_bronze', n=10)
    # Central top lotus frosted globe.
    n_g = 12 if f.lod == 0 else 8 if f.lod == 1 else 6
    f.b.sphere(f.pt(0, 0, 4.28), .21, 'ybs_globe_white', n=n_g, rings=max(4, n_g // 2))
    # Four symmetric curved scroll arms carrying four outer lotus globes.
    for k in range(4):
        ang = k * pi * .5 + pi * .25
        ca, sa = cos(ang), sin(ang)
        p0 = (.05 * ca, .05 * sa, 3.56)
        pm = (.36 * ca, .36 * sa, 3.68)
        p1 = (.56 * ca, .56 * sa, 3.92)
        f.rod(p0, pm, .022, 'ybs_totem_dark', n=6)
        f.rod(pm, p1, .020, 'ybs_totem_dark', n=6)
        f.cylinder(.56 * ca, .56 * sa, 3.95, .058, .06, 'ybs_totem_bronze', n=8)
        f.b.sphere(f.pt(.56 * ca, .56 * sa, 4.13), .165, 'ybs_globe_white', n=n_g, rings=max(4, n_g // 2))


def _guard_booth(f):
    """Blue-and-white campus security guard booth along Phase-2 avenue (Y44)."""
    w, d, h = 2.35, 1.85, 2.65
    f.box(0, 0, .05, w + .32, d + .32, .10, 'concrete')
    # White insulated lower cabin with blue accent base band.
    f.box(0, 0, .58, w, d, 1.04, 'ybs_booth_white')
    f.box(0, 0, .18, w + .04, d + .04, .22, 'ybs_booth_blue')
    # Wrap-around tinted security observation glazing & dark mullions.
    f.box(0, 0, 1.62, w - .08, d - .08, 1.02, 'glass_dark')
    for sx in (-1, 1):
        for sy in (-1, 1):
            f.box(sx * (w * .5 - .07), sy * (d * .5 - .07), 1.38, .14, .14, 2.52, 'ybs_booth_white')
    if f.lod < 2:
        f.box(0, -d * .5 - .02, 1.12, .72, .22, .05, 'ybs_steel')  # service counter sill
        f.box(0, -d * .5 - .01, 1.62, .05, .06, 1.02, 'ybs_totem_dark')
    # Overhanging blue fascia canopy & pitched weather cap.
    f.box(0, 0, 2.30, w + .38, d + .38, .32, 'ybs_booth_blue')
    f.box(0, 0, 2.50, w + .18, d + .18, .14, 'ybs_booth_white')
    if f.lod < 2:
        f.box(0, -d * .5 - .20, 2.30, 1.25, .03, .14, 'ybs_booth_white')  # white signage band


def _lamp_banner(f):
    """Phase-2 avenue light pole with twin red-and-blue campus vertical pennant banners (Y44)."""
    f.box(0, 0, .10, .34, .34, .20, 'concrete')
    f.cylinder(0, 0, 2.85, .065, 5.60, 'ybs_totem_dark', n=10, r2=.045)
    f.rod((0, 0, 5.45), (.72, 0, 5.65), .032, 'ybs_totem_dark', n=6)
    f.box(.76, 0, 5.63, .42, .18, .08, 'ybs_steel')
    # Twin cantilevered cross-bars holding red (left) and blue (right) vertical banners.
    for s, mat in ((-1, 'ybs_banner_red'), (1, 'ybs_banner_blue')):
        for bz in (2.65, 4.15):
            f.rod((0, 0, bz), (s * .68, 0, bz), .016, 'ybs_steel', n=5)
        f.box(s * .38, 0, 3.40, .54, .016, 1.44, mat)
        if f.lod < 2:
            f.box(s * .38, 0, 3.40, .32, .022, .22, 'ybs_buoy_white')


def _dark_slatted_bench(f):
    """Modern dark-charcoal metal slatted backrest bench along lakeside path (Y03 fig 004/012)."""
    for s in (-1, 1):
        f.box(s * .76, 0, .21, .065, .48, .42, 'ybs_totem_dark')
        f.rod((s * .76, .20, .42), (s * .76, .28, .82), .028, 'ybs_totem_dark', n=6)
    slats = 4 if f.lod < 2 else 2
    for k in range(slats):
        vy = -.18 + .36 * k / max(1, slats - 1)
        f.box(0, vy, .44, 1.82, .065, .028, 'ybs_iron')
    for k in range(3 if f.lod < 2 else 2):
        vz = .56 + k * .11
        f.box(0, .23 + k * .025, vz, 1.82, .026, .062, 'ybs_iron')


def _steel_bollard_light(f):
    """Brushed-steel cylindrical lakeside lawn bollard light (Y03 fig 004/012)."""
    f.cylinder(0, 0, .03, .10, .06, 'concrete', n=10)
    f.cylinder(0, 0, .34, .062, .60, 'ybs_steel', n=10)
    f.cylinder(0, 0, .68, .058, .12, 'ybs_globe_white', n=10)
    f.cylinder(0, 0, .76, .066, .045, 'ybs_totem_dark', n=10)


def _activity_courtyard_and_dock(b, plan):
    """Y03 TJAD Activity Centre exterior & Bocui Lake SW cove details (figs 004/009-012).

    Anchored in the Activity Centre's local survey frame (pose = [-129.425, 125.187, 91.7 deg])
    with verified clearances to all buildings, water shoreline, bikes, trees and cameras:
      1. SW cove dark-timber rectangular floating music dock & shore gangway (fig 004)
      2. West smooth-jointed sloped granite retaining wall + ancient Huangjue tree curb (fig 004)
      3. North sunken underground/service ramp between granite retaining walls (fig 009)
      4. East white-striped perpendicular parking apron facing white precast fins (fig 010)
      5. East wide granite terrace steps w/ frameless glass balustrade, lakeside dark-metal
         slatted benches & brushed-steel cylindrical lawn bollard lights (fig 012)
    """
    act = next((item for item in plan['buildings'] if item['kind'] == 'activity'), None)
    if not act:
        return
    ax, ay, aa = act['pose']
    f = _Local(b, ax, ay, 0.0, aa * pi / 180.0)
    water_z = -1.58

    # 1. SW cove dark-timber rectangular waterside floating music dock (Y03 fig 004).
    dx, dy = -48.0, -30.5
    dw, dd = 7.6, 4.6
    deck_z = water_z + .22  # 22 cm freeboard above water (-1.36 m)
    # Submerged pontoon float cradle & perimeter dark-steel rub-rail.
    f.box(dx, dy, water_z - .14, dw - .35, dd - .35, .44, 'ybs_totem_dark')
    f.box(dx, dy, deck_z - .07, dw + .08, dd + .08, .12, 'ybs_iron')
    if b.lod == 2:
        f.box(dx, dy, deck_z, dw, dd, .055, 'ybs_dock_timber')
    else:
        planks = 20 if b.lod == 0 else 12
        pw = dd / planks
        for k in range(planks):
            py = dy - dd * .5 + (k + .5) * pw
            f.box(dx, py, deck_z, dw - .04, pw - .022, .052, 'ybs_dock_timber')
        # Four brushed-steel corner mooring cleats & flush warm-opal edge markers.
        for sx in (-1, 1):
            for sy in (-1, 1):
                f.box(dx + sx * (dw * .5 - .28), dy + sy * (dd * .5 - .24), deck_z + .06,
                      .24, .08, .07, 'ybs_steel')
                if not b.lod:
                    f.cylinder(dx + sx * (dw * .5 - .65), dy + sy * (dd * .5 - .12),
                               deck_z + .04, .045, .035, 'ybs_globe_white', n=8)
    # Short timber-slatted shore gangway linking dock edge back to SW bank.
    f.box(-45.4, -27.2, deck_z + .24, 1.85, 2.85, .10, 'ybs_dock_timber', rot=.28)
    if b.lod < 2:
        for s in (-1, 1):
            f.rod((-45.4 + s * .86, -28.4, deck_z + 1.05),
                  (-45.0 + s * .86, -25.9, deck_z + 1.48), .024, 'ybs_steel', n=6)

    # 2. West smooth-jointed light-grey sloped granite retaining wall & ancient Huangjue
    # tree stone terrace curb around the existing 1.39x camphor at (-42.9, -7.6) (Y03 fig 004).
    wx = -35.8
    segs = 10 if b.lod < 2 else 5
    y_lo, y_hi = -18.0, 14.0
    seg_l = (y_hi - y_lo) / segs
    for k in range(segs):
        ym = y_lo + (k + .5) * seg_l
        t = (k + .5) / segs
        wh = .28 + 1.42 * t  # slopes smoothly from 0.28 m near cove up to 1.70 m at road terrace
        f.box(wx, ym, wh * .5, .44, seg_l - .025, wh, 'ybs_granite')
        f.box(wx, ym, wh + .04, .50, seg_l, .075, 'ybs_totem_dark')
        if b.lod < 2 and k % 2 == 0:
            f.cylinder(wx, ym, wh + .52, .022, .96, 'ybs_steel', n=6)
    if b.lod < 2:
        f.rod((wx, y_lo, .28 + 1.00), (wx, y_hi, 1.70 + 1.00), .026, 'ybs_steel', n=6)
    # Circular 3-tier stepped white-granite planter framing the 300-year ancient Huangjue tree
    # at (-42.9, -7.6) (tightened to r <= 3.15 m so it cleanly clears the stone walkway), plus
    # dark-grey crushed gravel zen courtyard bed, stepping stones, bamboo clumps & twin glowing
    # white LED light totems placed squarely on the adjacent lawn (Y08 08 & Y03 033).
    tx, ty = -42.9, -7.6
    ring_n = 20 if b.lod < 2 else 10
    for tier_i, (r_tree, th, zw) in enumerate(((3.15, .24, .42), (2.72, .50, .40), (2.28, .76, .38))):
        for k in range(ring_n):
            a0 = tau * k / ring_n
            a1 = tau * (k + 1) / ring_n
            am = (a0 + a1) * .5
            sl = r_tree * (a1 - a0) * 1.004
            f.box(tx + r_tree * cos(am), ty + r_tree * sin(am), th * .5,
                  sl, zw, th, 'ybs_white_granite', rot=am - pi * .5)
    # Dark-grey crushed gravel zen courtyard bed & pale stepping stones between retaining wall & planter.
    f.box(-37.8, -6.2, .035, 3.2, 16.4, .07, 'ybs_gravel_dark')
    f.box(-39.42, -6.2, .065, .14, 16.5, .13, 'ybs_white_granite')
    if b.lod < 2:
        for step_k in range(9):
            sy_z = -13.4 + step_k * 1.80
            sx_z = -38.15 + (.22 if step_k % 2 else -.22)
            f.box(sx_z, sy_z, .085, .86, .44, .06, 'ybs_white_granite')
        # Delicate slender arched bamboo culms with thin crossed lanceolate leaf fan clusters
        # (zero spheres, fixing #91 audit note; Y03 fig 033).
        for by_b in (-13.0, -9.6, -5.8, -2.0, 1.4):
            for ci, (ox, oy, bh, lean_x, lean_y) in enumerate((
                (.0, .0, 3.6, -.36, .18), (-.22, .24, 3.1, -.28, .26),
                (.18, -.20, 3.3, -.42, -.16), (-.14, -.26, 2.7, -.24, -.24),
                (.08, .28, 2.9, -.30, .20),
            )):
                bx_c, by_c = -36.55 + ox, by_b + oy
                p0 = (bx_c, by_c, .06)
                p1 = (bx_c + lean_x * .35, by_c + lean_y * .35, bh * .48)
                p2 = (bx_c + lean_x * .78, by_c + lean_y * .78, bh * .84)
                p3 = (bx_c + lean_x, by_c + lean_y, bh)
                f.rod(p0, p1, .022, 'ybs_bamboo_cane', n=6, r2=.018)
                f.rod(p1, p2, .018, 'ybs_bamboo_cane', n=5, r2=.013)
                f.rod(p2, p3, .013, 'ybs_bamboo_cane', n=5, r2=.008)
                # Thin crossed lanceolate bamboo-leaf fan blades springing from upper nodes.
                for node_p, scale_l in ((p2, .38), (p3, .46)):
                    nx, ny, nz = node_p
                    for la in (.2, 1.25, 2.35, 3.5, 4.7):
                        dx_l, dy_l = cos(la) * scale_l, sin(la) * scale_l
                        px_l, py_l = -sin(la) * .055, cos(la) * .055
                        f.face([
                            (nx, ny, nz),
                            (nx + dx_l * .45 + px_l, ny + dy_l * .45 + py_l, nz + .05),
                            (nx + dx_l, ny + dy_l, nz - .10),
                            (nx + dx_l * .45 - px_l, ny + dy_l * .45 - py_l, nz + .05),
                        ], 'ybs_bamboo_leaf')
    # Twin slim silver architectural light totems with glowing white LED faces on the grass lawn
    # (shifted cleanly off the stone footpath onto the lawn slope; Y03 033).
    for lx, ly in ((-42.2, -13.0), (-39.5, -13.8)):
        f.box(lx, ly, .08, .32, .32, .16, 'ybs_white_granite')
        f.box(lx, ly, 1.95, .18, .10, 3.74, 'ybs_steel')
        if b.lod < 2:
            f.box(lx, ly - .055, 2.15, .08, .02, 2.65, 'ybs_totem_glow')
            f.box(lx, ly + .055, 2.15, .08, .02, 2.65, 'ybs_totem_glow')
    # Ground uplights washing the ancient Huangjue tree trunk from inside the planter rim.
    if b.lod < 2:
        for ua in (-pi * .35, -pi * .65):
            ux_u, uy_u = tx + 1.85 * cos(ua), ty + 1.85 * sin(ua)
            f.cylinder(ux_u, uy_u, .12, .12, .10, 'ybs_iron', n=8)
            f.cylinder(ux_u, uy_u, .18, .09, .02, 'ybs_totem_glow', n=8)
    # Yellow lakeside safety sign standing cleanly beside SW cove floating dock entrance (Y08 06/07).
    f.cylinder(-43.6, -25.8, .65, .026, 1.30, 'ybs_steel', n=8)
    f.box(-43.6, -25.8, 1.15, .52, .04, .38, 'ybs_safety_yellow', rot=.35)

    # 3. North sunken underground/service ramp between granite retaining walls (Y03 fig 009).
    rx, ry0, ry1 = 37.2, 4.5, 19.5
    rw = 4.4
    for s in (-1, 1):
        ux = rx + s * (rw * .5 + .22)
        for k in range(6):
            ym = ry0 + (k + .5) * (ry1 - ry0) / 6
            wh = 1.28 - .92 * (k + .5) / 6
            f.box(ux, ym, wh * .5, .42, (ry1 - ry0) / 6 - .02, wh, 'ybs_granite')
        if b.lod < 2:
            f.rod((ux, ry0, 1.32 + .92), (ux, ry1, .40 + .92), .024, 'ybs_steel', n=6)
    # Recessed dark-steel service portal frame at deep south end of ramp + drainage trench grate.
    f.box(rx, ry0 + .15, 1.35, rw + .3, .28, 2.55, 'ybs_totem_dark')
    f.box(rx, ry0 + .28, 1.28, rw - .35, .12, 2.30, 'ybs_iron')
    f.box(rx, ry1 - .6, .08, rw, .36, .04, 'ybs_iron')

    # 4. East perpendicular white-striped parking apron facing white precast fins (Y03 fig 010).
    # Spans x in [+20.0, +31.5], y in [-26.8, -22.2] (clear of bikes at x <= +16.8).
    px0, py_c = 20.0, -24.5
    stalls = 5
    stall_w = 2.30
    f.box(px0 + stalls * stall_w * .5, py_c, .09, stalls * stall_w + .6, 4.8, .08, 'concrete')
    for k in range(stalls + 1):
        sx = px0 + k * stall_w
        f.box(sx, py_c, .138, .11, 4.55, .008, 'ybs_buoy_white')
    for k in range(stalls):
        sx = px0 + (k + .5) * stall_w
        f.box(sx, py_c + 1.85, .185, 1.65, .16, .11, 'ybs_iron')  # rubber wheel-stop curb

    # 5. East wide granite terrace steps w/ frameless glass balustrade + lakeside benches
    # & brushed-steel cylindrical lawn bollard lights (Y03 figs 004/012).
    ex, ey = 17.5, -29.6
    ew = 14.0
    for step_i in range(4):
        sy = ey + (1.5 - step_i) * .52
        sz = .134 - step_i * .035
        f.box(ex, sy, sz * .5, ew, .54, max(.06, sz), 'ybs_granite')
    if b.lod < 2:
        for s in (-1, 1):
            gx = ex + s * (ew * .5 - .12)
            for vy in (ey + .85, ey, ey - .85):
                f.cylinder(gx, vy, .62, .024, 1.06, 'ybs_steel', n=8)
            f.rod((gx, ey + .90, 1.14), (gx, ey - .90, 1.02), .028, 'ybs_steel', n=6)
            f.face([(gx, ey + .88, .16), (gx, ey - .88, .06),
                    (gx, ey - .88, .98), (gx, ey + .88, 1.08)], 'glass_light')
    # Dark-metal slatted benches along curved lakeside path.
    for bx, by, ba in ((-34.0, -30.5, .42), (12.0, -33.0, -.06), (26.0, -32.0, -.14)):
        wx_b, wy_b = f.pt(bx, by, 0.0)[:2]
        _dark_slatted_bench(_Local(b, wx_b, wy_b, .134, f.a + ba))
    # Brushed-steel cylindrical lawn bollard lights lining the SW-to-East lakeside path.
    if b.lod < 2:
        for bx, by in ((-38.0, -28.0), (-30.5, -31.8), (6.5, -33.2), (11.5, -33.4),
                       (16.5, -33.4), (21.5, -33.2), (26.5, -32.8), (31.0, -31.8)):
            wx_l, wy_l = f.pt(bx, by, 0.0)[:2]
            _steel_bollard_light(_Local(b, wx_l, wy_l, .0, f.a))


def _central_lawn_landmark(b):
    """Pure-white 3D sculptural landmark 'I ♥ CDTU' (crimson heart) on low white plinth
    at Central Lawn axis (204.6, -33.5, z=0.0, d_prop=30.5m, d_cam=31.4m; Y08 fig 23).
    """
    f = _Local(b, 204.6, -33.5, 0.0, 1.21)
    # Low white architectural stone plinth base + front bronze inscription bar + uplight slot.
    f.box(0., 0., .17, 6.40, 1.12, .34, 'ybs_booth_white')
    f.box(0., -.565, .18, 2.85, .02, .12, 'ybs_totem_bronze')
    if f.lod < 2:
        f.box(0., -.42, .345, 5.80, .06, .02, 'ybs_globe_white')
    # Sculpted 3D pure-white block letters 'I', dark-crimson heart '♥', and 'C D T U'.
    z0 = .34
    h = 1.56
    t = .24
    # 'I'
    f.box(-2.55, 0., z0 + h * .5, .24, t, h, 'ybs_booth_white')
    f.box(-2.55, 0., z0 + .10, .62, t, .20, 'ybs_booth_white')
    f.box(-2.55, 0., z0 + h - .10, .62, t, .20, 'ybs_booth_white')
    # Smooth extruded 3D dark-crimson parametric heart '♥' with crisp pointed V-bottom.
    hx = -1.48
    n_h = 28 if f.lod < 2 else 16
    front_v, back_v = [], []
    # Parametric heart curve normalized to width ~1.12 m, height ~1.18 m, standing on plinth z0.
    for k in range(n_h):
        ang_h = tau * k / n_h
        xh = 16.0 * (sin(ang_h) ** 3)
        zh = 13.0 * cos(ang_h) - 5.0 * cos(2 * ang_h) - 2.0 * cos(3 * ang_h) - cos(4 * ang_h)
        ux_h = hx + xh * .035
        uz_h = z0 + .68 + zh * .037
        front_v.append(f.pt(ux_h, -t * .54, uz_h))
        back_v.append(f.pt(ux_h, t * .54, uz_h))
    h_verts = front_v + back_v
    h_faces = [tuple(range(n_h)), tuple(reversed(range(n_h, 2 * n_h)))]
    for k in range(n_h):
        kn = (k + 1) % n_h
        h_faces.append((k, kn, n_h + kn, n_h + k))
    f.b.mesh(h_verts, h_faces, 'ybs_totem_red')
    # 'C'
    cx = -.28
    f.box(cx - .30, 0., z0 + h * .5, .22, t, h, 'ybs_booth_white')
    f.box(cx + .04, 0., z0 + h - .11, .76, t, .22, 'ybs_booth_white')
    f.box(cx + .04, 0., z0 + .11, .76, t, .22, 'ybs_booth_white')
    # 'D'
    dx = .72
    f.box(dx - .30, 0., z0 + h * .5, .22, t, h, 'ybs_booth_white')
    f.box(dx + .30, 0., z0 + h * .5, .22, t, h - .28, 'ybs_booth_white')
    f.box(dx, 0., z0 + h - .11, .70, t, .22, 'ybs_booth_white')
    f.box(dx, 0., z0 + .11, .70, t, .22, 'ybs_booth_white')
    # 'T'
    tx = 1.66
    f.box(tx, 0., z0 + h - .11, .84, t, .22, 'ybs_booth_white')
    f.box(tx, 0., z0 + h * .5, .22, t, h, 'ybs_booth_white')
    # 'U'
    ux = 2.58
    f.box(ux - .30, 0., z0 + h * .5, .22, t, h, 'ybs_booth_white')
    f.box(ux + .30, 0., z0 + h * .5, .22, t, h, 'ybs_booth_white')
    f.box(ux, 0., z0 + .11, .82, t, .22, 'ybs_booth_white')


def _pengbing_sunken_garden(b):
    """Outdoor Pengbing A - Annex (S14/S15) stepped terracotta-wood & white-stone
    sunken garden amphitheater inlaid with Xingwen pale-grey limestone boulders
    (centered at 331.5, 18.2, verified >= 5 m clear of buildings and >= 8 m clear
    of all props; Y23 figs 676-678).
    """
    f = _Local(b, 331.5, 18.2, 0.0, -.35)
    # 3-tier white-stone & terracotta-orange composite-timber seating terrace steps.
    for tier in range(3):
        ty = -1.4 + tier * .85
        th = .32 + tier * .32
        f.box(0., ty, th * .5, 8.4 - tier * .6, .84, th, 'ybs_white_granite')
        f.box(0., ty, th + .03, 8.2 - tier * .6, .78, .06, 'ybs_composite_wood')
    # Zigzag terracotta-wood footpath + square white stepping stones descending to lawn.
    f.box(-1.6, -2.55, .04, 3.8, 1.15, .08, 'ybs_composite_wood', rot=.28)
    f.box(1.8, -2.55, .04, 3.6, 1.15, .08, 'ybs_composite_wood', rot=-.28)
    if f.lod < 2:
        for sx in (-3.2, -1.6, 0., 1.6, 3.2):
            f.box(sx, -3.55, .04, .76, .76, .08, 'ybs_white_granite')
        # Pale-grey Xingwen limestone landscape boulders flanking the amphitheater steps.
        for bx, by, sr in ((-4.3, -.4, (.88, .68, .54)), (-3.8, .6, (.56, .46, .38)),
                           (4.2, -.2, (.94, .72, .58)), (3.6, .8, (.62, .48, .40))):
            f.b.sphere(f.pt(bx, by, sr[2] * .72), sr, 'ybs_limestone', n=8, rings=5)


def _library_lakeside_pavilions(b, plan):
    """Library rear twin sculpted green-roof lakeside pavilions (Y_lake_lib_back).

    Anchored strictly clear of verify_yibin_atrium/landmarks probes & camera paths
    (left: world ~(69.1, -1.8), d_prop=14.2m, d_cam=111m; right: ~(81.8, 31.9),
    d_prop=32.8m, d_cam=132m) facing Bocui Lake:
      - Left pavilion: diagonal-folded cantilevered pure-white concrete shell over
        dark-charcoal glazing topped with a sloped emerald-green grass roof.
      - Right pavilion: L-shaped pure-white cantilevered portal with warm
        terracotta-orange right end wall (#C86C40) & sloped green grass roof.
    """
    lib = next((x for x in plan['buildings'] if str(x['id']) == '1280204336'), None)
    if not lib:
        return
    cx, cy, rot_deg = lib['pose']
    lib_f = _Local(b, cx, cy, 0.0, rot_deg * pi / 180.0)

    # 1. Left Pavilion: diagonal-folded cantilevered white shell + sloped green grass roof.
    # Placed strictly outside Library's rear wing (X in [-50,-10], Y<=29.1; d_prop=21.5m).
    lx, ly = lib_f.pt(-34.0, 37.0, 0.0)[:2]
    fl = _Local(b, lx, ly, 0.0, lib_f.a)
    pw, pd, ph = 11.2, 7.2, 4.15
    # Dressed granite plinth terrace & rear lakeside steps.
    fl.box(0., 0., .16, pw + 1.2, pd + 1.4, .32, 'ybs_granite')
    # Recessed dark-charcoal full-height curtain-wall glazing + mullions.
    fl.box(0., .25, ph * .48, pw - 1.8, pd - 1.8, ph - .55, 'ybs_pav_glass')
    if b.lod < 2:
        for mx in (-3.6, -1.8, 0., 1.8, 3.6):
            fl.box(mx, pd * .5 - .64, ph * .48, .08, .12, ph - .55, 'ybs_iron')
            fl.box(mx, -pd * .5 + 1.14, ph * .48, .08, .12, ph - .55, 'ybs_iron')
        fl.box(0., pd * .5 - .64, 2.55, pw - 1.8, .12, .08, 'ybs_iron')
    # Diagonal-folded cantilevered pure-white concrete shell (thick angled roof + folded side fins).
    fl.box(0., .45, ph - .14, pw + .8, pd + 1.2, .36, 'ybs_booth_white')
    # Folded angled wing walls cantilevering outward toward Bocui Lake (+Y).
    for sx in (-1, 1):
        fl.box(sx * (pw * .5 + .05), -.25, ph * .48, .48, pd - .4, ph - .10, 'ybs_booth_white')
        # Diagonal folded cantilevered blade rising from rear plinth to projecting eave.
        x0 = sx * (pw * .5 + .05)
        fl.face([
            (x0, pd * .5 - .45, .32),
            (x0, pd * .5 + 1.05, ph),
            (x0, pd * .5 + 1.05, ph - .46),
            (x0, pd * .5 - .95, .32),
        ], 'ybs_booth_white')
    # Earth-bermed sloped emerald-green grass roof perched cleanly atop the concrete shell.
    fl.box(0., -.15, ph + .38, pw + .2, pd + .4, .68, 'ybs_pav_grass')
    fl.box(0., -pd * .45, ph + .18, pw + .2, 1.4, .42, 'ybs_pav_grass')

    # 2. Right Pavilion: L-shaped pure-white cantilevered portal + warm terracotta-orange right wall (#C86C40).
    # Placed strictly outside Library's east rear wing (X<=30 for Y>25.2; d_prop=22.0m).
    rx, ry = lib_f.pt(38.5, 35.0, 0.0)[:2]
    fr = _Local(b, rx, ry, 0.0, lib_f.a)
    fr.box(0., 0., .16, pw + 1.2, pd + 1.4, .32, 'ybs_granite')
    fr.box(-.35, .15, ph * .48, pw - 2.0, pd - 1.8, ph - .55, 'ybs_pav_glass')
    if b.lod < 2:
        for mx in (-3.8, -2.0, -.2, 1.6, 3.4):
            fr.box(mx, pd * .5 - .74, ph * .48, .08, .12, ph - .55, 'ybs_iron')
        # Double glass lakeside doors w/ stainless pull handles.
        for ds in (-.14, .14):
            fr.cylinder(ds - .2, pd * .5 - .68, 1.22, .020, 1.10, 'ybs_steel', n=6)
    # L-shaped pure-white cantilevered portal slab & left cheek wall.
    fr.box(0., .38, ph - .14, pw + .9, pd + 1.1, .38, 'ybs_booth_white')
    fr.box(-pw * .5 - .12, .25, ph * .48, .54, pd + .8, ph - .06, 'ybs_booth_white')
    # Signature warm terracotta-orange right end wall (#C86C40) tucked beneath white cantilever.
    fr.box(pw * .5 - .10, .10, ph * .46, .52, pd - .4, ph - .24, 'ybs_pav_terracotta')
    fr.box(pw * .5 + .18, .10, ph * .46, .08, pd - .6, ph - .34, 'ybs_pav_terracotta')
    # Sloped green grass roof cap.
    fr.box(0., -.10, ph + .36, pw + .2, pd + .3, .64, 'ybs_pav_grass')


def _road_utilities(b, plan):
    """Place flush cast-iron manhole covers and curb stormwater grates along
    the surveyed asphalt road edges (车行路, z = 0.074).
    """
    if b.lod >= 2:
        return
    road = next((s for s in plan['surfaces'] if s['label'] == '车行路'), None)
    if not road:
        return
    verts = road['v']
    faces = road['f']
    # Extract boundary edges (shared by exactly 1 triangle) and find inward normal.
    edge_count = Counter()
    edge_face = {}
    for fi, face in enumerate(faces):
        n = len(face)
        for i in range(n):
            u, v = face[i], face[(i + 1) % n]
            key = (u, v) if u < v else (v, u)
            edge_count[key] += 1
            edge_face[key] = (u, v, face[(i + 2) % n])
    grates, manholes = [], []
    z_road = road['z']
    for key, cnt in edge_count.items():
        if cnt != 1:
            continue
        u, v, w_opp = edge_face[key]
        x0, y0 = verts[u]
        x1, y1 = verts[v]
        L = hypot(x1 - x0, y1 - y0)
        if L < 3.5:
            continue
        tx, ty = (x1 - x0) / L, (y1 - y0) / L
        # Determine inward normal pointing toward the third triangle vertex w_opp.
        ox, oy = verts[w_opp]
        nx, ny = -ty, tx
        if (ox - x0) * nx + (oy - y0) * ny < 0:
            nx, ny = -nx, -ny
        mx, my = (x0 + x1) * .5, (y0 + y1) * .5
        # Keep within active campus road area.
        if hypot(mx - 60., my - 20.) > 480.:
            continue
        gx, gy = mx + nx * .34, my + ny * .34
        if not any(hypot(gx - px, gy - py) < 16.0 for px, py in grates):
            grates.append((gx, gy))
            ang = atan2(ty, tx)
            f = _Local(b, gx, gy, z_road, ang)
            # Rectangular cast-iron stormwater curb grate with slotted bars.
            f.box(0, 0, .004, .68, .38, .012, 'ybs_iron')
            f.box(0, 0, .008, .60, .30, .006, 'black')
            bars = 7 if b.lod == 0 else 4
            for k in range(bars):
                ux = (k / (bars - 1) - .5) * .54
                f.box(ux, 0, .010, .028, .30, .006, 'ybs_iron')
        # Place inspection manhole cover further inside road lane every ~34 m.
        if L >= 6.0:
            hx, hy = mx + nx * 2.1, my + ny * 2.1
            if not any(hypot(hx - px, hy - py) < 34.0 for px, py in manholes):
                manholes.append((hx, hy))
                b.cylinder((hx, hy, z_road + .004), .38, .012, 'ybs_iron', n=18 if b.lod == 0 else 12)
                b.cylinder((hx, hy, z_road + .009), .33, .006, 'ybs_totem_dark', n=18 if b.lod == 0 else 12)
                if not b.lod:
                    for k in range(3):
                        a = k * pi / 3
                        b.box((hx, hy, z_road + .012), (.60, .018, .005), 'ybs_iron', a)


def build(plan, col, lod):
    """Build all campus streetscape, wayfinding & drainage details in col."""
    b = Kit('校园生活 · 导视与市政设施', col, lod=lod, uv=False)
    _palette(b)
    for x, y, z, a in WAYFINDING_TOTEMS:
        _wayfinding_totem(_Local(b, x, y, z, a))
    for x, y, z, a in WASTE_CLUSTERS:
        _waste_cluster(_Local(b, x, y, z, a))
    for x, y, z, a in DRINKING_VENDING_KIOSKS:
        _drinking_vending_kiosk(_Local(b, x, y, z, a))
    for x, y, z, a in EBIKE_CHARGING_SHEDS:
        _ebike_charging_shed(_Local(b, x, y, z, a))
    for x, y, z, a in SHUTTLE_SHELTERS:
        _shuttle_shelter(_Local(b, x, y, z, a))
    for idx, (x, y, z, a) in enumerate(LAKESIDE_PROMENADE):
        _lakeside_bench(_Local(b, x, y, z, a))
        # Pair every second lakeside bench zone with a safety lifebuoy post 2.4 m along shore.
        if idx % 2 == 0:
            lx = x + cos(a) * 2.4
            ly = y + sin(a) * 2.4
            _lifebuoy_post(_Local(b, lx, ly, z, a))
    for x, y, z, a in LOTUS_LAMPS:
        _lotus_lamp(_Local(b, x, y, z, a))
    for x, y, z, a in GUARD_BOOTHS:
        _guard_booth(_Local(b, x, y, z, a))
    for x, y, z, a in LAMP_BANNERS:
        _lamp_banner(_Local(b, x, y, z, a))
    _activity_courtyard_and_dock(b, plan)
    _central_lawn_landmark(b)
    _pengbing_sunken_garden(b)
    _library_lakeside_pavilions(b, plan)
    _road_utilities(b, plan)
    yibin_curb_detail.build(b, plan, _Local)
    return b.flush()

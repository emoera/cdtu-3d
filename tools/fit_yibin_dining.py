"""Estimate table proportions in Y05, the fourth photo, credited to Gao Xuebing.

Article https://sc.cri.cn/20201013/4d5c6aae-b21e-2194-d199-5cb48ef1e86f.html
Image https://p2.cri.cn/M00/08/52/rBABCV-FX_GAC0CvAAAAAAAAAAA576.600x374.jpg
SHA-256 a07a7d505371771457a724fa9972ed6f69c71cafe95134e49ab5fb70b948bc15

Run python tools/fit_yibin_dining.py with NumPy and SciPy installed.
No photo download required. Coordinates are in pixels from the upper left of the 600 x 374 original. The camera is
pinhole with square pixels. Lens distortion, cropping, and slight differences
in furniture placement remain possible. The image gives no absolute scale.
"""

import argparse
from itertools import product
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation


# Tables on the left and right of the visible aisle, plus the adjoining
# table on the right. Each row records left/right, left/right, left edges.
# Rows run away from the camera. F and B refer to near and far tabletop
# edges. The leftmost far corner B1a blends into adjacent furniture.
FRONT = [
    [(38, 257), (195, 256), (358, 254), (513, 253), None],
    [(135, 224.5), (237, 224), (334, 222.5), (436, 220.5), (490, 220.5)],
    [(178, 209), (254, 208), (322, 206.5), (399, 205), (435, 205)],
    [(205, 199), (266, 198), (319, 197), (378, 196), (407, 196)],
    [(224, 193), (270, 192), (315, 191), (365, 190), None],
]
BACK = [
    [(66, 244), (210, 243.5), (348, 241), (486, 240.5), None],
    [None, (243, 217), (330, 216), (423, 215), None],
    [None, (257, 204), None, None, None],
]
# Two floor tiles in the aisle, starting at the near dark band.
TILES = [
    [(220, 353), (326, 351.5)],
    [(233, 320), (321, 319.5)],
    [(244, 296), (317.5, 295)],
]
POINTS = {
    f"{kind}{row+1}{'abcde'[edge]}": (kind, row, edge, xy)
    for kind, rows in (("F", FRONT), ("B", BACK), ("T", TILES))
    for row, entries in enumerate(rows)
    for edge, xy in enumerate(entries)
    if xy is not None
}
KIND, ROW, EDGE, PIXELS = map(np.asarray, zip(*POINTS.values()))
TILE = KIND == "T"
OLD = (1.414, 2.17, 0.735)  # width, row pitch, depth in metres
PROPOSED = (1.414, 2.50, 0.640)


def pinhole(coords, p, principal):
    camera = Rotation.from_rotvec(p[1:4]).as_matrix() @ coords
    return principal + p[0] * (camera[:2] / camera[2]).T


def project(p, principal, aspect):
    """World axes point right, down, and forward. The two parallel planes
    have independent origins and scales. Only the orientation is shared.
    """
    x, h, z, aisle, gap, pitch, depth, tx, th, tz = p[4:]
    # The width of a table is one. Aisle and gap measure clear distances
    # between tabletop edges, not between legs, backrests, or people.
    edges = np.array([0, 1, 1 + aisle, 2 + aisle, 2 + aisle + gap])
    coords = np.array([
        x + edges[EDGE],
        np.full(len(PIXELS), h),
        z + ROW * pitch + (KIND == "B") * depth,
    ])
    # Use one tile width as the independent unit on the floor.
    coords[:, TILE] = [tx + EDGE[TILE], np.full(TILE.sum(), th), tz + ROW[TILE] * aspect]
    return pinhole(coords, p, principal)


def fit(principal=(300, 187), aspect=1.0, *, omit=(), ratio=None, dimensions=None):
    """Free fit, fixed pitch/depth, or fixed (width, pitch, depth) proportions.
    Return parameters and signed, unweighted image residuals for all points.
    """
    if ratio is not None and dimensions is not None:
        raise ValueError("choose one set of constraints")
    keep = ~np.isin(list(POINTS), omit)
    start = np.array([500., .04, 0., -.01, -1.6, .6, 3., 1., .5, 1.7, .5, -.7, 1.8, 5.])
    free = np.ones(len(start), dtype=bool)
    if dimensions is not None:
        width, pitch, depth = dimensions
        start[9:11] = pitch / width, depth / width
        free[9:11] = False
    elif ratio is not None:
        free[9] = False

    def expand(values):
        p = start.copy()
        p[free] = values
        if ratio is not None:
            p[9] = ratio * p[10]
        return p

    def residual(values):
        return (project(expand(values), principal, aspect) - PIXELS)[keep].ravel()

    # Down-weight large coordinate errors smoothly. All RMS reports below
    # use the original errors in pixels, including outliers unless omitted.
    solution = least_squares(residual, start[free], loss="soft_l1", f_scale=1.8)
    if not solution.success:
        raise RuntimeError(solution.message)
    p = expand(solution.x)
    return p, project(p, principal, aspect) - PIXELS


def rms(errors):
    return np.sqrt(np.mean(np.sum(errors**2, axis=1)))


def backrests(p, principal):
    """Fit the nearest pair of tables' cylindrical backrests after fixing
    the camera and tabletops. Measure all lengths in tabletop widths.
    """
    # Near and far backrests of each table. Picks are the two ends and
    # the dark central band. The leftmost endpoint falls outside the photo.
    marks = [
        [[None, (88, 271), (179, 270)], [(371, 269), (460, 268), (550, 267)]],
        [[(96, 237), (157, 236), (218, 235)], [(344, 236), (404, 235), (465, 234)]],
    ]
    data = np.array([
        (i, j, k, *xy) for i, pair in enumerate(marks) for j, bar in enumerate(pair)
        for k, xy in enumerate(bar) if xy is not None
    ])
    side, table, mark, _, _ = data.T
    x, h, z, aisle, _, _, depth = p[4:11]

    def residual(values):
        width, span, rise = values
        coords = np.array([
            x + 0.5 + table * (1 + aisle) + (mark - 1) * width / 2,
            np.full(len(data), h - rise),
            z + depth / 2 + (side - .5) * span,
        ])
        return (pinhole(coords, p, principal) - data[:, 3:]).ravel()

    solution = least_squares(residual, [1., 1., 0.], loss="soft_l1", f_scale=1.8)
    if not solution.success:
        raise RuntimeError(solution.message)
    return solution.x, rms(solution.fun.reshape(-1, 2))


def cross_ratios():
    """Take four corners along each line parallel to the row direction.

    A, B, C, D lie at world distances 0, depth, pitch, 2*pitch. Project the
    pixel picks onto AD to suppress transverse jitter. Their cross ratio
    (AC * BD) / (BC * AD) = 1 + 1 / (2 * (pitch/depth - 1)).
    """
    for picks in zip(FRONT[0], BACK[0], FRONT[1], FRONT[2]):
        if None in picks:
            continue
        xy = np.asarray(picks)
        a, b, c, d = (xy - xy[0]) @ (xy[-1] - xy[0])
        cross = (c - a) * (d - b) / ((c - b) * (d - a))
        yield 1 + 0.5 / (cross - 1)


def report(principal, aspect, proposed):
    def show(label, center=principal, tile=aspect, omit=(), **kw):
        p, errors = fit(center, tile, omit=omit, **kw)
        kept = errors[~np.isin(list(POINTS), omit)]
        print(f"{label:<25} {p[0]:7.2f}", *(f"{x:7.3f}" for x in
              (*p[7:11], p[9] / p[10], rms(kept))))
        return p, errors

    print(f"Principal point {tuple(principal)} px, tile depth/width {aspect:g}")
    print(f"Model (width, pitch, depth) in metres. Old {OLD}, proposed {tuple(proposed)}")
    print("All lengths in table widths. RMS uses Euclidean point errors.")
    print("Fit                         f px   aisle     gap   pitch   depth     P/D  RMS px")
    free, err = show("free")
    show("omit B1a", omit=("B1a",))
    show("first 3 rows", omit=tuple(k for k in POINTS if k[1] in "45"))
    for name, dims in (("old", OLD), ("proposed", proposed)):
        show(f"{name} fixed P/D", ratio=dims[1] / dims[2])
        show(f"{name} fixed P/W,D/W", dimensions=dims)
    for dx, dy in product((-40, 40), (-45, 45)):
        center = (principal[0] + dx, principal[1] + dy)
        show(f"principal {center}", center)
    cases = [(aspect, free)]
    for scale in (0.9, 1.1):
        p, _ = show(f"tile aspect {aspect*scale:.3f}", tile=aspect * scale)
        cases.append((aspect * scale, p))

    print("Raw residuals, free fit. Predicted minus picked, in pixels.")
    print("ID        x      y      dx      dy   norm     * over 3 px")
    for key, (x, y), (dx, dy) in zip(POINTS, PIXELS, err):
        norm = np.hypot(dx, dy)
        print(f"{key}  {x:6.1f} {y:6.1f} {dx:7.2f} {dy:7.2f} {norm:6.2f}",
              "*" if norm > 3 else "")
    print("Leave one point out. Extremes measure sensitivity, not confidence bounds.")
    ratios = {}
    for key in POINTS:
        p, _ = fit(principal, aspect, omit=(key,))
        ratios[key] = p[9] / p[10]
    for key in (min(ratios, key=ratios.get), max(ratios, key=ratios.get)):
        print(f"omit {key}  pitch/depth {ratios[key]:.3f}")
    check = list(cross_ratios())
    print("Cross-ratio check, independent of tile and camera assumptions")
    print("pitch/depth along a,b,c,d", np.round(check, 3), "median", round(np.median(check), 3))
    print("11 backrest marks. Width, axis separation, axis rise above top in table widths.")
    for tile, p in cases:
        lengths, error = backrests(p, principal)
        print(f"tile aspect {tile:.3f}", lengths.round(3), f"RMS {error:.3f} px")


def write_svg(path):
    """Review all 37 manual picks without redistributing the reference photo."""
    principal = (300, 187)
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1196 560" width="1196" height="560" '
        'font-family="Noto Sans CJK SC, Microsoft YaHei, sans-serif" fill="#183449">',
        '<title>Y05 一期食堂，餐桌比例复核</title>',
        '<desc>五排桌角与地砖交点。由左至右比较修改前后两组比例，图像仅展示局部。</desc>',
        '<rect width="1196" height="560" fill="#f6f5ef"/>',
        '<text x="36" y="48" font-size="25" font-weight="bold">宜宾 · 一期食堂</text>',
        '<text x="36" y="78" font-size="15">2020 年交付照片　/　桌角 31 点　地砖 6 点</text>',
        '<circle cx="860" cy="62" r="4" fill="#be4227"/>',
        '<text x="873" y="67" font-size="15">照片读点</text>',
        '<path d="M 993 62 h28" stroke-width="2.2" stroke="#007469"/>',
        '<text x="1030" y="67" font-size="15">拟合模型</text>',
    ]
    for start, label, dims in ((36, '调整前', OLD), (614, '调整后', PROPOSED)):
        p, err = fit(principal, 1., dimensions=dims)
        rms = np.mean((err**2).sum(axis=1))**.5
        x, h, z, aisle, gap, pitch, depth, tx, th, tz = p[4:]
        svg += [
            f'<g transform="translate({start},112)">',
            '<rect width="546" height="372" rx="8" fill="white" stroke="#d9dfde"/>',
            f'<text x="18" y="34" font-size="18" font-weight="bold">{label}　排距 / 桌深　{pitch/depth:.2f}</text>',
            f'<text x="528" y="34" text-anchor="end" font-size="16">投影均方根误差　{rms:.2f} px</text>',
            '<svg x="10" y="52" width="526" height="309" viewBox="22 173 518 190" preserveAspectRatio="xMidYMid meet">',
        ]

        def plane(x0, y0, z0, w, d, floor=False):
            pts = pinhole(np.array([[x0, x0+w, x0+w, x0], [y0]*4, [z0, z0, z0+d, z0+d]]), p, principal)
            xy = ' '.join(f'{u:.2f},{v:.2f}' for u, v in pts)
            color = '#f1eee5' if floor else '#d8ede6'
            svg.append(f'<polygon points="{xy}" fill="{color}" stroke="#007469" stroke-width="1.2"/>')

        for row in range(2):
            plane(tx, th, tz+row, 1, 1, floor=True)
        for row in range(5):
            for step in (0, 1+aisle):
                plane(x+step, h, z+row*pitch, 1, depth)
            # Only three left-hand corners are visible in the next column.
            if FRONT[row][4] is not None:
                plane(x+2+aisle+gap, h, z+row*pitch, .20, depth)
        for (u, v), (du, dv) in zip(PIXELS, err):
            svg.append(f'<path d="M {u} {v} l {du:.2f} {dv:.2f}" stroke="#be4227" stroke-width="1.35"/>')
            svg.append(f'<circle cx="{u}" cy="{v}" r="2.55" fill="#be4227" stroke="white" stroke-width=".72"/>')
        svg.append('</svg></g>')
    svg += [
        '<text x="36" y="526" font-size="15">Y05 · 国际在线四川，高学兵摄　/　两组各自重拟合相机。误差按 600 × 374 原图计算，照片不能独立确定米制尺寸。</text>',
        '</svg>',
    ]
    with open(path, 'w', encoding='utf-8') as output:
        output.write('\n'.join(svg)+'\n')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--principal", type=float, nargs=2, default=(300, 187), metavar=("X", "Y"))
    parser.add_argument("--tile-aspect", type=float, default=1., help="tile depth / width")
    parser.add_argument("--proposed", type=float, nargs=3, default=PROPOSED,
                        metavar=("WIDTH", "PITCH", "DEPTH"), help="model dimensions in metres")
    parser.add_argument("--compare-svg", help="save the reference old/default-proposal comparison SVG")
    args = parser.parse_args()
    if not np.all(np.isfinite(args.principal)):
        parser.error("principal point coordinates must be finite")
    if not all(np.isfinite(x) and x > 0 for x in (*args.proposed, args.tile_aspect)):
        parser.error("dimensions and tile aspect must be positive finite numbers")
    if args.compare_svg:
        if tuple(args.principal) != (300, 187) or args.tile_aspect != 1. or tuple(args.proposed) != PROPOSED:
            parser.error("the comparison sheet requires the published defaults")
        write_svg(args.compare_svg)
    report(args.principal, args.tile_aspect, args.proposed)

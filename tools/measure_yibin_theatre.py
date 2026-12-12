"""Measure curved chair rows on the TJAD student centre plan, Y03 image 002.

python tools/measure_yibin_theatre.py 002.jpg --first 001.jpg
python tools/measure_yibin_theatre.py 002.jpg --write data/yibin/theatre.json

Requires Pillow and NumPy. The first floor is a separate cross-check only.
Sources and reference width are in docs/yibin/{public-works,lake-photo}.md.
Pixel (u,v) maps to local (x,y) = (v0-v, u0-u) * metres_per_pixel.
For a seat at signed arc distance s and radius r, the displacement from
centre_xy is r * (-cos(s/r), sin(s/r)). The audience faces the centre.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


SCALE = 66.3 / 664
ORIGIN = (885 - 21 / SCALE, 381)  # Lake glazing at y = -21 m.
SEED = (628.5, 80)  # Approximate centre in 002 for initial row separation.


def chair_centres(image, offset, threshold):
    """Four-connected white islands inside the printed seat symbols."""
    # Shift 001 up to 002's column grid. The first drawing ends at a cut.
    pixels = image.load()
    white = {(u, v) for v in range(295, 436 if offset else 556)
             for u in range(490, 767) if pixels[u, v + offset] > threshold}
    while white:
        blob = [white.pop()]
        for u, v in blob:
            for p in ((u-1, v), (u+1, v), (u, v-1), (u, v+1)):
                if p in white:
                    white.remove(p)
                    blob.append(p)
        if 7 <= len(blob) <= 20:
            us, vs = zip(*blob)
            # Chair interiors span 3-5 pixels each way. Aisle and wall
            # outlines enclose long slivers of similar area.
            if 2 <= max(us)-min(us) <= 4 and 2 <= max(vs)-min(vs) <= 4:
                yield sum(us)/len(blob), sum(vs)/len(blob)


def separate_rows(image, offset, threshold):
    points = np.array(list(chair_centres(image, offset, threshold)))
    if not len(points):
        raise ValueError("No chair symbols found")
    radii = np.linalg.norm(points - SEED, axis=1)
    order = radii.argsort()
    cuts = np.flatnonzero(np.diff(radii[order]) > 5) + 1  # ~10 px row pitch
    rows = []
    for row in np.split(points[order], cuts):
        # Reject isolated marks. Neighbours on the same arc are ~5.5 px apart.
        row = row[row[:, 0].argsort()]
        adjacent = np.linalg.norm(np.diff(row, axis=0), axis=1) < 6.5
        row = row[np.r_[False, adjacent] | np.r_[adjacent, False]]
        if len(row):
            blocks = np.split(row, np.flatnonzero(np.diff(row[:, 0]) > 10) + 1)
            if len(blocks) != 3 or len(blocks[0]) != len(blocks[2]):
                raise ValueError(f"Unclear aisle boundaries in row {len(rows)+1}")
            rows.append(blocks)
    if not rows:
        raise ValueError("No chair rows found")
    return rows


def measure(path, first=False):
    size = (1718, 1172) if first else (1446, 925)
    offset = 115 if first else 0
    with Image.open(path) as pic:
        if pic.size != size:
            raise ValueError(f"Expected original {size[0]} x {size[1]} plan")
        image = pic.convert("L")
    rows = separate_rows(image, offset, 210)
    counts = [[len(block) for block in row] for row in rows]
    for threshold in (200, 220, 230):
        check = separate_rows(image, offset, threshold)
        if [[len(block) for block in row] for row in check] != counts:
            raise ValueError(f"Seat counts changed at threshold {threshold}")
    print(f"{path.name}   {len(rows)} rows   {sum(map(sum, counts))} symbols")
    return rows


def fit(rows):
    """Solve for one centre, a radius per row, and common along-arc spacing."""
    points = [np.vstack(row) for row in rows]
    # Subtract the mean squared distance in each row to cancel its unknown
    # radius. Weight by inverse radius so rear rows do not dominate the fit.
    matrices, vectors = [], []
    for q in points:
        scale = np.linalg.norm(q - SEED, axis=1).mean()
        squares = (q*q).sum(axis=1)
        matrices.append(2*(q-q.mean(axis=0))/scale)
        vectors.append((squares-squares.mean())/scale)
    centre = np.linalg.lstsq(np.vstack(matrices), np.hstack(vectors), rcond=None)[0]
    radii = [np.linalg.norm(q-centre, axis=1).mean()*SCALE for q in points]
    arcs = []
    for row, radius in zip(rows, radii):
        arcs.append([radius * np.arctan2(centre[0]-b[:, 0], b[:, 1]-centre[1])
                     for b in row])
    pitch = np.mean(np.hstack([-np.diff(b) for row in arcs for b in row]))
    parameters = []
    for radius, (left, middle, right) in zip(radii, arcs):
        start = (left.mean()-right.mean() - pitch*(len(left)-1))/2
        parameters.append([round(float(radius), 3), len(middle), len(left),
                           round(float(start), 3)])
    xy = (np.array(ORIGIN)-centre)[::-1]*SCALE
    return {
        "origin_uv": [round(u, 6) for u in ORIGIN],
        "metres_per_pixel": round(SCALE, 10),
        "centre_xy": [round(float(x), 3) for x in xy],
        "pitch_m": round(float(pitch), 4),
        "front_rows": int(np.argmax(np.diff(radii)))+1,  # widest cross aisle
        "fixed_seats": sum(map(len, points)),
        "row_fields": ["radius_m", "middle", "per_side", "side_start_arc_m"],
        "rows": parameters,
    }


def check_layout(data, rows):
    """Project the rounded model parameters back onto the measured symbols."""
    errors = []
    for row, (radius, middle, wing, start) in zip(rows, data["rows"]):
        pitch = data["pitch_m"]
        side = start + np.arange(wing)*pitch
        mid = ((middle-1)/2 - np.arange(middle))*pitch
        angles = np.r_[side[::-1], mid, -side]/radius
        xy = data["centre_xy"] + radius*np.column_stack((-np.cos(angles), np.sin(angles)))
        uv = data["origin_uv"] - xy[:, ::-1]/data["metres_per_pixel"]
        errors.extend(np.linalg.norm(uv-np.vstack(row), axis=1))
    print(f"Centre {data['centre_xy']} m   pitch {data['pitch_m']} m   "
          f"RMS {np.sqrt(np.mean(np.square(errors))):.3f} px   max {max(errors):.3f} px")
    if max(errors) > 2:
        raise ValueError("Row fit misses a symbol by over two pixels")


def compare(first, second):
    ref = np.vstack([np.vstack(row) for row in second])
    observed = np.vstack([np.vstack(row) for row in first])
    unmatched = [p for p in observed if np.linalg.norm(ref-p, axis=1).min() > 1]
    print(f"001 symbols within one pixel of 002   {len(observed)-len(unmatched)}")
    for u, v in unmatched:
        print(f"001 only   u={u:.1f} v={v+115:.1f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="Y03 002 second floor JPEG")
    parser.add_argument("--first", type=Path, help="Y03 001 first floor JPEG")
    parser.add_argument("--write", type=Path, help="Save measured parameters as JSON")
    args = parser.parse_args()
    rows = measure(args.plan)
    data = {
        "source": "Y03 002",
        "sha256": hashlib.sha256(args.plan.read_bytes()).hexdigest(),
        "image_size": [1446, 925],
        **fit(rows),
    }
    check_layout(data, rows)
    for i, (radius, middle, side, start) in enumerate(data["rows"], 1):
        print(f"{i:2d}   {side:2d} + {middle:2d} + {side:2d}   "
              f"r={radius:.3f} m   side start={start:.3f} m")
    if args.first:
        compare(measure(args.first, first=True), rows)
    if args.write:
        lines = [f'  "{key}": {json.dumps(value)}' for key, value in data.items()
                 if key != "rows"]
        body = ",\n".join("    "+json.dumps(row) for row in data["rows"])
        lines.append('  "rows": [\n'+body+'\n  ]')
        args.write.write_text("{\n"+",\n".join(lines)+"\n}\n", encoding="utf-8")


if __name__ == "__main__":
    main()

"""Count visible radial lines in two published views of the Yibin library.

Usage: python count_yibin_skylight.py photo.jpg [--video-frame frame.jpg]
The photo is 993 x 1330. The optional frame is Y30 at 00:28.5 (576 x 1024).
Requires Pillow. Reads local files only. Image coordinates start at top left.
"""
import argparse
import hashlib
from math import cos, radians, sin
from pathlib import Path
from statistics import median

from PIL import Image

PHOTO_SHA = 'f218f8944d8953019d7e32047221daa35b98e805ec3c78822b04e9801f6f8e33'
FRAME_SHA = 'f5b571ccfaf8b79cc129638f2b3feae13ddedce8c3c46e3de7f8065b8e2ee976'
# Intervals exclude the four concentric bars and centre cap. The last span
# of the video has too little contrast at the top, so leave it uncounted.
PHOTO_BANDS = ((11, 27), (35, 57), (66, 88), (97, 119), (127, 136))
FRAME_BANDS = ((8, 23), (30, 48), (56, 74), (83, 97))
SAMPLES = 1440  # One angular sample every quarter degree.


def profile(image, centre, stretch, band):
    cx, cy = centre
    low, high = band
    values = []
    pixel = image.load()
    for i in range(SAMPLES):
        angle = radians(i / 4)
        dx, dy = cos(angle), stretch * sin(angle)
        total = sum(pixel[round(cx + r*dx), round(cy + r*dy)]
                    for r in range(low, high + 1))
        values.append(total / (high - low + 1))
    return values


def peaks(values, threshold):
    # Compare the centre with shoulders 3 to 3.5 degrees either side.
    offsets = (-14, -13, -12, 12, 13, 14)
    scores = [sum(values[(i + d) % SAMPLES] for d in offsets) / 6 - v
              for i, v in enumerate(values)]
    chosen = []
    for i in sorted(range(SAMPLES), key=scores.__getitem__, reverse=True):
        if scores[i] < threshold:
            break
        # Merge maxima within 5 degrees, including across the 0-degree cut.
        if all(20 < (i - j) % SAMPLES < SAMPLES - 20 for j in chosen):
            chosen.append(i)
    return sorted(i / 4 for i in chosen)


def inspect(path, frame=False):
    if frame:
        size, digest = (576, 1024), FRAME_SHA
        centre, stretch, bands = (296.3, 279.3), 1.135, FRAME_BANDS
    else:
        size, digest = (993, 1330), PHOTO_SHA
        centre, stretch, bands = (505.6, 629.3), 1.0, PHOTO_BANDS
    with Image.open(path) as src:
        if src.size != size:
            raise SystemExit(f'{path} requires the original {size} pixel grid')
        image = src.convert('L')
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    print(path, actual, 'reference' if actual == digest else 'different source bytes')
    print('radii (px)     counts (thresholds 12/15/18)   median gap (degrees)')
    for band in bands:
        values = profile(image, centre, stretch, band)
        runs = [peaks(values, t) for t in (12, 15, 18)]
        angles = runs[1]
        gaps = [(b - a) % 360 for a, b in zip(angles, angles[1:] + angles[:1])]
        counts = '/'.join(str(len(x)) for x in runs)
        gap = f'{median(gaps):.2f}' if gaps else 'unresolved'
        print(f'{band[0]:3d}-{band[1]:3d}        {counts:>8s}                    {gap}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('photo', type=Path)
    parser.add_argument('--video-frame', type=Path, help='Y30 00:28.5')
    args = parser.parse_args()
    inspect(args.photo)
    if args.video_frame:
        inspect(args.video_frame, frame=True)


if __name__ == '__main__':
    main()

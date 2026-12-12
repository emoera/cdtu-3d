#!/usr/bin/env python3
"""Reproduce an exploratory grass texture autocorrelation test on a 3840x2160 frame.

Requires Python 3, NumPy and ffmpeg. Defaults are specific to the first frame
of R33 shot 8 (campus frame 1339). A different view can produce a different lattice or no signal. Peaks
and offsets were selected on that first frame. This is not a probability test.
"""
import argparse
import subprocess
import numpy as np

# Coordinates in the approximately rectified image, x right and y down.
LAGS = [(36, -41), (-69, -22), (105, -19), (-138, -43), (-174, -2), (-244, -24)]
CONTROLS = [(0, 0), (-12, 0), (12, 0), (0, -12), (0, 12)]


def decode_first(path):
    rgb = subprocess.check_output([
        'ffmpeg', '-nostdin', '-loglevel', 'error', '-i', path, '-vframes', '1',
        '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-',
    ])
    if len(rgb) != 2160 * 3840 * 3:
        raise ValueError('Expected one 3840 x 2160 RGB frame')
    return np.frombuffer(rgb, dtype=np.uint8).reshape(2160, 3840, 3)


def box(x, d):
    """Running mean with window side length 2*d via an integral image."""
    a = np.pad(x, ((d, d), (d, d))).cumsum(axis=0).cumsum(axis=1)
    return (a[2*d:, 2*d:] - a[:-2*d, 2*d:] - a[2*d:, :-2*d]
            + a[:-2*d, :-2*d]) / (4*d*d)


def grass_filter(rgb):
    r, g, b = rgb.astype('float32').transpose(2, 0, 1)
    grass = ((g > 105) & (g < 200) & (r > 80) & (r < 185) & (b < 115)
             & (b > 25) & (g-r > 6) & (g-r < 60) & (g-b > 41) & (r-b > 25))
    signal = g - box(g, 7)
    mask = box(grass, 6) > 0.98
    return np.where(mask, signal, 0), mask


def rectify_indices(horizon):
    # Map the 4100 x 1200 output to the input with nearest neighbour sampling.
    # The principal point on the reference row is (1920, 1800) in the input.
    # The y scale of the rectified plane is arbitrary.
    y, x = np.indices((1200, 4100), dtype=np.float32)
    y -= 900
    x -= 2050
    scale = (1800-horizon) / (1800-horizon-y)
    x = (x*scale + 1920).round().astype(int)
    y = (y*scale + 1800).round().astype(int)
    valid = (x >= 0) & (x < 3840) & (y >= 0) & (y < 2160)
    return y.clip(0, 2159), x.clip(0, 3839), valid


def acorr(signal, mask, indices):
    y, x, valid = indices

    def raw_acorr(z):
        return np.fft.irfft2(np.abs(np.fft.rfft2(z[y, x] * valid))**2)

    # Original exploratory estimator uses circular FFT correlation.
    # Attenuate very sparse offsets and scale the zero-lag value to one.
    overlap = raw_acorr(mask)
    c = raw_acorr(signal) / np.maximum(45000, overlap)
    if c[0, 0] <= 0:
        raise ValueError('No grass signal for this region')
    return c / c[0, 0], overlap


def report(name, c, overlap):
    z = np.fft.fftshift(c)
    z[:100] = 0
    z[600:] = 0
    z[570:600, 2015:2085] = 0
    peaks = []
    for _ in range(12):
        k, l = np.unravel_index(z.argmax(), z.shape)
        peaks.append(f'({l-2050:4d},{k-600:4d}) {z[k, l]:.3f}')
        z[max(0, k-10):k+10, max(0, l-10):l+10] = 0
    print(f'\n{name}    masked pixels {overlap[0, 0]:.0f}')
    print('12 peaks (dx,dy) and score after local suppression')
    print('  '.join(peaks))
    print('  dx   dy   overlap    score    x-12    x+12    y-12    y+12')
    for u, v in LAGS:
        values = ' '.join(f'{c[v+dy, u+dx]:7.3f}' for dx, dy in CONTROLS)
        print(f'{u:4d} {v:4d} {overlap[v,u]:9.0f}  {values}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', help='3840 x 2160 image or video, first frame only')
    parser.add_argument('--horizon', type=int, default=200,
                        help='estimated horizon row in original image, default 200')
    args = parser.parse_args()
    if not -5000 <= args.horizon <= 1200:
        parser.error('Use a horizon row in the range -5000 to 1200')
    signal, mask = grass_filter(decode_first(args.path))
    indices = rectify_indices(args.horizon)
    print(f'Frame 0, horizon {args.horizon}, rectified grid 4100 x 1200')
    report('all', *acorr(signal, mask, indices))
    x = np.arange(3840)[None, :]
    for name, lo, hi in [('left', 0, 1550), ('right', 2200, 3840)]:
        region = mask & (x > lo) & (x < hi)
        report(name, *acorr(signal * region, region, indices))


if __name__ == '__main__':
    main()

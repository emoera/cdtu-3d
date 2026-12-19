"""Surface response to the simulated landing distribution of each spray head.

Bake only spatial fields. The shader advances the waves continuously in
seconds, including fractional frames. No camera matrices or frame cache.
"""
from math import sqrt, tau

import numpy as np


_SIDE = 384
_CELL = .04
_SPAN = _SIDE*_CELL


def _fields(xy, radius, seed, bands):
    """Blur arriving volume at three scales and sum outgoing wave trains.

    Offsets in world XY metres relative to this nozzle. Padding keeps the
    circular convolution from wrapping a wake to the opposite bank of the
    patch. Resolve the first few tenths of a metre with the moving crests
    on the spray mesh. Only their longer-lived interference is statistical.
    """
    pad = 32
    n = _SIDE + 2*pad
    axis = np.fft.fftfreq(n)*n*_CELL
    d = np.hypot(axis, axis[:, None])
    window = np.s_[pad:-pad, pad:-pad]
    # Sub-texel placement, including the half-texel offset of a sampled image.
    ij = xy/_CELL + (n-1)/2
    base = ij.astype(int)
    i, j = base.T
    dx, dy = (ij-base).T
    # At comparable impact speeds, the work available to entrain air is
    # proportional to parcel mass. Fine spray contributes very little foam.
    weights = radius**3 / np.sum(radius**3)

    def sources(value):
        grid = np.zeros((n, n), dtype=complex)
        for a, u in enumerate((1-dx, dx)):
            for b, v in enumerate((1-dy, dy)):
                np.add.at(grid, (j+b, i+a), value*u*v)
        return np.fft.fft2(grid)

    def spread(source, kernel):
        return np.fft.ifft2(source*np.fft.fft2(kernel))[window]

    flux = sources(weights)
    out = np.ones((3, _SIDE, _SIDE, 4), np.float32)
    for k, (sigma, area) in enumerate(((.064, 6.9), (.225, 8.6), (.73, 28.))):
        kernel = np.exp(-.5*(d/sigma)**2)/(tau*sigma*sigma)
        density = spread(flux, kernel).real
        out[0, :, :, k] = 1-np.exp(-area*np.maximum(density, 0.))

    # The ongoing arrivals are incoherent. Give each source a fixed phase
    # per band, and store real and imaginary parts of the radiated field.
    # The shader can then translate all phase fronts with two dot products.
    rng = np.random.default_rng(seed)
    decay = np.maximum(1-(d/3.8)**2, 0.)**2 / np.sqrt(.23+d)
    for k, wavelength in enumerate(bands):
        phase = rng.uniform(0., tau, len(weights))
        signal = sources(weights*np.exp(1j*phase))
        wave = spread(signal, decay*np.exp(1j*(tau/wavelength)*d))
        scale = .12 / np.sqrt(np.mean(abs(wave)**2))
        for channel, values in enumerate((wave.real, wave.imag), 1):
            v = values*scale
            out[channel, :, :, k] = .5 + v/np.sqrt(1+4*v*v)
    return out


def _coefficients(g, t, component, y, bands):
    from yibin_fountain import GRAVITY
    v = g.node('CombineXYZ', -2190, y, '重力和表面张力')
    for j, wavelength in enumerate(bands):
        k = tau/wavelength
        omega = sqrt(GRAVITY*k + .000072*k**3)
        phase = g.op('MULTIPLY', t, omega, -2810, y-160*j)
        angle = g.op(component, phase, 0., -2610, y-160*j)
        g.set(v.inputs[j], g.op('MULTIPLY', angle, wavelength, -2400, y-160*j))
    return v.outputs[0]


def response(g, plane, t, heads):
    """Sample the three channels at identical points for every ray type."""
    import bpy
    from yibin_fountain import LOBES

    # Representative short, medium and long bands in metres.
    bands = tuple(LOBES[k][2] for k in (0, 1, 4))
    patches = []
    distance = uv = None
    for j, head in enumerate(heads):
        xy = np.asarray(head['nozzle_xy'])
        pose = np.asarray(head.matrix_basis)
        site = pose[:2, :2]@xy + pose[:2, 3]
        points = np.asarray(head['landing_xy_radius']).reshape(-1, 3)
        offsets = (points[:, :2]-xy) @ pose[:2, :2].T
        patches.append(_fields(offsets, points[:, 2], int(xy[1])+761, bands))
        y = -5770-390*j
        r = g.vec('SUBTRACT', plane, (*site, 0.), -4010, y)
        d = g.node('VectorMath', -3800, y-180, '至喷头距离')
        d.operation = 'LENGTH'
        g.set(d.inputs[0], r)
        length = d.outputs['Value']
        distance = length if j == 0 else g.op('MINIMUM', distance, length, -3570, y-223)
        # The three 15.36 m tiles are well separated on the lake. Outside
        # their support the shader samples only a blank corner of the atlas.
        tile = g.vec('MULTIPLY', r, (1/(_SPAN*len(heads)), 1/_SPAN, 0.), -3800, y)
        tile = g.vec('ADD', tile, ((j+.5)/len(heads), .5, 0.), -3580, y)
        inside = g.op('LESS_THAN', length, .5*_SPAN, -3350, y-158)
        tile = g.vec('SCALE', tile, inside, -3120, y)
        uv = tile if j == 0 else g.vec('ADD', uv, tile, -2910, y)

    wave = None
    labels = ('落点分布', '弧波实部', '弧波虚部')
    for j, texture in enumerate(np.concatenate(patches, axis=2)):
        label = labels[j]
        y = -7040-570*j
        im = bpy.data.images.new('博翠湖 · '+label, width=texture.shape[1], height=_SIDE, alpha=False)
        im.colorspace_settings.name = 'Non-Color'
        im.pixels.foreach_set(texture.ravel())
        im.update()
        im.pack()
        image = g.node('TexImage', -1960, y, label)
        image.image = im
        image.extension = 'EXTEND'
        image.interpolation = 'Cubic'
        g.set(image.inputs[0], uv)
        rgb = image.outputs['Color']
        if j == 0:
            split = g.node('SeparateColor', -1670, y, '落点、扩散与余波')
            g.set(split.inputs[0], rgb)
            continue
        coeff = _coefficients(g, t, 'COSINE' if j == 1 else 'SINE', y, bands)
        values = g.vec('SUBTRACT', rgb, (.5, .5, .5), -1660, y)
        h = g.vec('DOT_PRODUCT', values, coeff, -1450, y)
        wave = h if wave is None else g.op('ADD', wave, h, -1250, y)
    return distance, wave, split.outputs[:3]

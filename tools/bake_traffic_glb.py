#!/usr/bin/env python3
"""Append a portable 60-second traffic animation to a static CDTU web GLB.

python tools/bake_traffic_glb.py INPUT.glb [OUTPUT.glb]
The default output is INPUT-Traffic.glb. Keep the web file for live interaction.
"""
import argparse
import json
from pathlib import Path
import struct
import sys
import tempfile

import numpy as np

TOOLS = Path(__file__).resolve().parent
sys.path[:0] = [str(TOOLS), str(TOOLS.parent / 'src')]
from check_glb import parse, require  # noqa: E402
import mobility  # noqa: E402

FPS = 24
DURATION = 60
TIMES = np.arange(DURATION * FPS + 1, dtype=float) / FPS


def rotations(x=0., y=0., z=0., *, root=False):
    """Blender Euler to glTF xyzw. The change of basis maps (x,y,z) to (x,z,-y)."""
    sx, sy, sz = np.sin(x/2), np.sin(y/2), np.sin(z/2)
    cx, cy, cz = np.cos(x/2), np.cos(y/2), np.cos(z/2)
    # Blender YXZ at the root becomes Ry(yaw) Rx(slope) Rz(-bank).
    # The suspended car body and the wheels use Blender's regular XYZ order.
    sign = 1 if root else -1
    q = np.column_stack((sx*cy*cz - cx*sy*sz, cx*cy*sz + sign*sx*sy*cz,
                         -cx*sy*cz - sx*cy*sz, cx*cy*cz - sign*sx*sy*sz))
    # Never force w positive. Crossing pi or completing a lap must not flip
    # the quaternion, and wheel angles must remain unwrapped until this step.
    require(np.all((q[:-1]*q[1:]).sum(axis=1) > 0), 'Rotation alias at 24 fps')
    return q


def wheel_keys(wheels):
    """Keep one common timeline per vehicle. Never skip two consecutive samples."""
    keep = np.ones(len(TIMES), dtype=bool)
    keep[1::2] = False
    for values in wheels:
        # For steady spin the intermediate instant is the midpoint of the
        # short spherical arc in both Blender and a glTF SLERP player.
        first, mid, last = values[:-2:2], values[1::2], values[2::2]
        predicted = first + last
        predicted /= np.linalg.norm(predicted, axis=1)[:, None]
        keep[1::2] |= (((first * last).sum(axis=1) < .25) |
                       (np.linalg.norm(mid - predicted, axis=1) > 5.e-6))
    return np.flatnonzero(keep)


def key_indices(values):
    # Split each interval at its worst frame until all errors are bounded.
    # The unnormalised chord also prevents long quaternion arcs.
    tol = 1.e-5 if values.shape[1] == 3 else 5.e-6
    keep = np.zeros(len(values), dtype=bool)
    keep[[0, -1]] = True
    while True:
        keys = np.flatnonzero(keep)
        fit = np.column_stack([np.interp(TIMES, TIMES[keys], v[keys]) for v in values.T])
        error = np.max(abs(fit - values), axis=1)
        if error.max() <= tol:
            return keys
        peaks = np.maximum.reduceat(error, keys)
        keep |= (error > tol) & (error == np.repeat(peaks, np.diff(keys, append=len(error))))


class Clip:
    def __init__(self, doc, offset, campus):
        self.doc = doc
        self.offset = offset
        self.binary = bytearray()
        self.cache = {}
        self.channels = []
        self.samplers = []
        self.animation = dict(name='CDTU-' + campus.title() + '-Traffic',
                              channels=self.channels, samplers=self.samplers,
                              extras=dict(fps=FPS, duration=DURATION, loop=False, clampWhenFinished=True))
        actors = [(n['name'], i) for i, n in enumerate(doc['nodes'])
                  if n.get('name', '').startswith('Trip_')]
        self.names = dict(actors)
        require(len(self.names) == len(actors), 'Duplicate traffic node names')
        self.roots = set(doc['scenes'][doc.get('scene', 0)]['nodes'])
        self.used = set()

    def accessor(self, values):
        kind = 'SCALAR' if values.ndim == 1 else 'VEC' + str(values.shape[1])
        raw = np.asarray(values, dtype='<f4').tobytes()
        key = kind, raw
        if key not in self.cache:
            views, accessors = self.doc['bufferViews'], self.doc['accessors']
            acc = dict(bufferView=len(views), componentType=5126, type=kind, count=len(values))
            if kind == 'SCALAR':
                acc.update(min=[0.], max=[float(DURATION)])
            views.append(dict(buffer=0, byteOffset=self.offset+len(self.binary), byteLength=len(raw)))
            self.cache[key] = len(accessors)
            accessors.append(acc)
            self.binary.extend(raw)
        return self.cache[key]

    def channel(self, node_id, path, values, indices=None):
        require(len(values) == len(TIMES) and np.isfinite(values).all(), 'Invalid animation data')
        if indices is None:
            indices = key_indices(values)
        if path == 'rotation':
            q = values[indices]
            require(np.all((q[:-1] * q[1:]).sum(axis=1) > 0), 'Ambiguous rotation after reduction')
        # Match the rest state to t=0 even on players that load before playing.
        self.doc['nodes'][node_id][path] = values[0].tolist()
        self.channels.append(dict(sampler=len(self.samplers), target=dict(node=node_id, path=path)))
        self.samplers.append(dict(input=self.accessor(TIMES[indices]),
                                  output=self.accessor(values[indices]), interpolation='LINEAR'))

    def node(self, name, translation):
        require(name in self.names and name not in self.used, 'Missing or repeated actor part: ' + name)
        self.used.add(name)
        index = self.names[name]
        node = self.doc['nodes'][index]
        require('matrix' not in node and np.allclose(node.get('scale', [1]*3), 1., rtol=0, atol=1e-6),
                'Non-rigid node: ' + name)
        require(np.linalg.norm(np.subtract(node.get('translation', [0]*3), translation)) < .0004,
                'Wrong axis or origin: ' + name)
        # The Blender exporter can leave a few dozen microns on child offsets.
        node['translation'] = list(translation)
        node.pop('rotation', None)
        return index

    def trip(self, name, shot, spec):
        """Match src/mobility_blender.py::_trip using the embedded clock and fleet."""
        radius, axles, track = spec['radius'], spec['axles'], spec['track']
        k, speed = shot['bend'], shot['speed']
        require(radius > 0 and axles[1] > axles[0] and track >= 0, 'Bad wheel dimensions')
        bank = -k*speed**2*.010 if track else np.arctan(k*speed**2/9.81)
        pitch = -.0045*np.clip(shot['accel'], -2.4, 1.8)
        for signal in (bank, pitch):
            signal[:] = np.convolve(np.pad(signal, (2, 2), mode='edge'),
                                    [.08, .23, .38, .23, .08], mode='valid')
        xyz = shot['xyz'][:, [0, 2, 1]] * [1, 1, -1]
        require(np.max(np.linalg.norm(np.diff(xyz, axis=0), axis=1)) < 1., 'Route discontinuity')
        root = self.node(name, xyz[0])
        body = self.node(name + '_body', (0., 0., 0.))
        require(root in self.roots, 'Vehicle must be a scene root: ' + name)
        wheels = {}
        self.channel(root, 'translation', xyz)
        self.channel(root, 'rotation', rotations(x=shot.get('slope', 0.), y=0 if track else bank,
                                                 z=shot['yaw'], root=True))
        if track:
            self.channel(body, 'rotation', rotations(x=pitch, y=bank))
        # Riders and both wheels bank about the contact line at the root.
        # Clearing legacy body rotations in node() prevents a second lean.
        for axle, y in enumerate(axles):
            for side, label in ([(1, 'L'), (-1, 'R')] if track else [(0, 'C')]):
                x = side * track / 2
                wheel = self.node(name + '_' + 'FR'[axle] + label, (x, radius, -y))
                turn = np.arctan2((axles[1]-axles[0])*k, 1.-k*x) if not axle else 0*k
                scale = (1.-x*k) / np.cos(turn)
                delta = np.diff(shot['s']) * .5*(scale[:-1]+scale[1:]) / radius
                require(delta.min() > -1.e-4 and delta.max() < np.pi, 'Aliased or reversed wheel')
                spin = np.r_[0., np.cumsum(delta)]
                wheels[wheel] = rotations(x=spin, z=turn)
        keys = wheel_keys(wheels.values())
        for wheel, values in wheels.items():
            self.channel(wheel, 'rotation', values, keys)
        require({body, *wheels} == set(self.doc['nodes'][root]['children']), 'Unexpected assembly: ' + name)


def bake(source, target):
    require(source.resolve() != target.resolve(), 'Choose a separate output file')
    raw = source.read_bytes()
    doc, _ = parse(raw)
    scene = doc['scenes'][doc.get('scene', 0)]
    plan = scene.get('extras', {}).get('cdtuTraffic')
    require(plan and plan.get('version') == mobility.FORMAT, 'Missing or incompatible cdtuTraffic')
    start = struct.unpack_from('<I', raw, 12)[0] + 28
    clip = Clip(doc, len(raw) - start, plan['campus'])
    count = 0
    for lane in plan['lanes']:
        require(len(lane['actors']) == len(lane['phases']) == lane['count'], 'Incomplete fleet')
        for actor, phase in zip(lane['actors'], lane['phases']):
            shot = mobility.sample(lane, TIMES + phase)
            clip.trip(actor['name'], shot, plan['specs'][actor['model']])
            count += 1
    require(count and clip.used == set(clip.names), 'Orphaned traffic nodes')
    doc['animations'] = [clip.animation]
    size = doc['buffers'][0]['byteLength'] = clip.offset + len(clip.binary)
    payload = json.dumps(doc, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()
    payload += b' ' * (-len(payload) % 4)
    total = 28 + len(payload) + size
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix='.cdtu-traffic-') as tmp:
        output = Path(tmp) / target.name
        with output.open('wb') as stream:
            stream.write(struct.pack('<4sIII4s', b'glTF', 2, total, len(payload), b'JSON'))
            stream.write(payload)
            stream.write(struct.pack('<I4s', size, b'BIN\0'))
            stream.write(memoryview(raw)[start:])
            stream.write(clip.binary)
        require(output.stat().st_size == total, 'Incomplete GLB')
        output.replace(target)
    print(f'{target}: {count} actors, {len(clip.channels)} channels, '
          f'{DURATION}s @ {FPS} fps, {total:,} bytes (+{total - len(raw):,})')


def check_blender(source):
    """Run in background Blender. Compare real imported F-curves to the native builder."""
    from types import SimpleNamespace
    from unittest.mock import patch
    import bpy
    from mathutils import Euler
    import mobility_blender as native

    require(bpy.app.background, 'Run this check in a fresh background Blender process')
    with source.open('rb') as stream:
        length = struct.unpack_from('<I', stream.read(20), 12)[0]
        doc = json.loads(stream.read(length))
    plan = doc['scenes'][doc.get('scene', 0)]['extras']['cdtuTraffic']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = FPS, 1.
    result = bpy.ops.import_scene.gltf(filepath=str(source.resolve()), import_pack_images=False)
    require('FINISHED' in result, 'Blender GLB import failed')
    frames = np.arange(len(TIMES))
    errors, offsets = [], []

    def part(collection, name, *args):
        return SimpleNamespace(name=name, rotation_mode='XYZ')

    def compare(obj, frames, channels):
        target = bpy.data.objects[obj.name]
        action = target.animation_data.action
        if hasattr(action, 'fcurves'):
            curves = action.fcurves
        else:
            slot = target.animation_data.action_slot
            curves = action.layers[0].strips[0].channelbag(slot).fcurves
        curves = {(c.data_path, c.array_index): c for c in curves}

        def evaluate(path, size):
            return np.column_stack([[curves[path, i].evaluate(f) for f in frames] for i in range(size)])

        if ('location', 0) in channels:
            expected = np.column_stack([channels['location', i] for i in range(3)])
            offsets.append(np.linalg.norm(evaluate('location', 3) - expected, axis=1).max())
            require(offsets[-1] < .0003, 'Blender translation mismatch: ' + obj.name)
        euler = np.column_stack([channels.get(('rotation_euler', i), np.zeros(len(frames))) for i in range(3)])
        expected = np.array([Euler(a, obj.rotation_mode).to_quaternion() for a in euler])
        actual = evaluate('rotation_quaternion', 4)
        actual /= np.linalg.norm(actual, axis=1)[:, None]
        # q and -q encode the same orientation. Compare their shorter chord.
        chord = np.minimum(np.linalg.norm(actual - expected, axis=1),
                           np.linalg.norm(actual + expected, axis=1))
        errors.append(4*np.arcsin(chord.max()/2))
        require(errors[-1] < .0002, 'Blender rotation mismatch: ' + obj.name)

    # Reuse the production motion math, intercept only object creation and
    # key insertion. This avoids building a second campus or changing assets.
    meshes = dict.fromkeys(('body', 'left', 'right', 'front', 'rear'))
    with patch.object(native, '_object', part), patch.object(native, '_keys', compare):
        for lane in plan['lanes']:
            for actor, phase in zip(lane['actors'], lane['phases']):
                shot = mobility.sample(lane, TIMES + phase)
                native._trip(part(None, actor['name']), None, frames, shot, plan['specs'][actor['model']], meshes)
    print(f'Blender: {len(offsets)} actors, {len(errors)} objects, {len(frames)} samples, '
          f'worst errors {max(offsets)*1000:.4f} mm / {max(errors):.7f} radians')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('target', nargs='?', type=Path)
    parser.add_argument('--check-blender', action='store_true', help='read back a baked file in Blender')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else None)
    if args.check_blender:
        require(args.target is None, 'Only supply the animated GLB for readback')
        check_blender(args.source)
        return
    bake(args.source, args.target or args.source.with_name(args.source.stem + '-Traffic.glb'))


if __name__ == '__main__':
    main()

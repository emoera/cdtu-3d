"""Audit the actual animated jet vertices, without changing a saved file.

Run in Blender or bpy 5.2 with this repository as the current directory.
"""
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from campuskit import base_palette
import yibin_fountain as fountain


def check_reset(obj):
    """Verify the entire mesh clears the surface across a vector-pass seam.

    Frame samples may miss a protruding tip for some starting phases. Each
    vertex follows a concave parabola, so the two samples nearest the air
    must still be immersed for a full frame on both sides of every reset.
    """
    z = []
    for key in obj.data.shape_keys.key_blocks:
        points = np.empty(3*len(key.data), dtype='f')
        key.data.foreach_get('co', points)
        z.append(points[2::3].astype(float))
    base, linear, arc = z
    step = 1/(24*obj['cycle_s'])
    for t in (0., step, 1-step, 1.):
        depth = base+(linear-base)*(.125+.75*t)+(arc-base)*(.125+3*t*(1-t))
        assert depth.max() < fountain.WATER, (obj.name, t, depth.max())
    # A six-section wave strip has two quads per interval. At the
    # highest point only the interior ridge may emerge from the lake.
    quads = [min(p.vertices) for p in obj.data.polygons if len(p.vertices) == 4
             and obj.data.materials[p.material_index].name != 'water']
    if quads:
        assert len(quads) % 10 == 0
        bend = 3*(arc-base)
        speed = .75*(linear-base)+bend
        peak = base+.125*(linear+arc-2*base)+speed**2/(4*bend)
        index = np.asarray(quads[::10])[:, None]+np.arange(18)
        heights = (peak[index]-fountain.WATER).reshape(-1, 6, 3)
        assert heights[:, :, (0, 2)].max() < 0
        assert heights[:, (0, 5), 1].max() < 1e-5
        assert heights[:, 2:4, 1].min() > .009
    return len(base)


def crossings(obj, descending):
    """Return (x, y, fraction of packet cycle) and radius at water contact.

    Sample the centres of all bipyramids, ignoring the quads of the
    spreading crests. Solve for the crossing between integer frames.
    """
    triangles = [min(p.vertices) for p in obj.data.polygons if len(p.vertices) == 3]
    waist = np.asarray(triangles[::8])[:, None] + np.arange(4)
    centres = []
    for key in obj.data.shape_keys.key_blocks:
        xyz = np.empty((len(key.data), 3), dtype='f')
        key.data.foreach_get('co', xyz.ravel())
        centres.append(xyz[waist].mean(axis=1, dtype=float))
    base, linear, arc = centres
    start = base+.125*(linear+arc-2*base)
    bend = 3*(arc-base)
    velocity = .75*(linear-base)+bend
    v, g = velocity[:, 2], bend[:, 2]
    d = np.sqrt(v*v+4*g*(start[:, 2]-fountain.WATER))
    t = (v+d if descending else v-d)/(2*g)
    assert np.all((t > 0) & (t < 1))
    crossing = start+t[:, None]*(velocity-t[:, None]*bend)
    events = np.column_stack((crossing[:, :2], t))
    # Opposite lateral vertices stay one diameter apart under both keys.
    radius = .5*np.linalg.norm(xyz[waist[:, 0]]-xyz[waist[:, 2]], axis=1)
    return events, radius


def check_waves(obj, impact, radius, parents, phase, steps):
    """Match the expanding ridge to the actual falling waist at contact."""
    water = [min(p.vertices) for p in obj.data.polygons
             if obj.data.materials[p.material_index].name == 'water']
    assert water and obj.data.uv_layers.active
    # Four quads span the ridge, from one submerged edge to the other.
    index = np.asarray(water).reshape(-1, 4*steps)[:, :1]+np.arange(5*(steps+1))
    keys = []
    for key in obj.data.shape_keys.key_blocks:
        xyz = np.empty((len(key.data), 3), dtype='f')
        key.data.foreach_get('co', xyz.ravel())
        keys.append(xyz[index].astype(float).reshape(-1, steps+1, 5, 3))
    base, linear, arc = keys
    start = base+.125*(linear+arc-2*base)
    bend = 3*(arc-base)
    velocity = .75*(linear-base)+bend
    v, g = velocity[..., 2], bend[..., 2]
    peak = start[..., 2]+v*v/(4*g)-fountain.WATER
    assert peak[:, :, (0, 4)].max() < 0
    assert peak[:, (0, -1), :].max() < 1e-5
    assert peak[:, steps//2, 2].min() > .006
    # Solve for the instant the crest first emerges. All the centreline
    # vertices are then at the contact radius, moving radially outwards.
    d = np.sqrt(4*g[:, steps//2, 2]*peak[:, steps//2, 2])
    t = (v[:, steps//2, 2]-d)/(2*g[:, steps//2, 2])
    ridge = start[:, :, 2, :2]+t[:, None, None]*velocity[:, :, 2, :2]
    speed = velocity[:, :, 2, :2]/obj['cycle_s']
    centre = ridge[:, steps//2]
    direction = speed[:, steps//2].copy()
    direction /= np.linalg.norm(direction, axis=1)[:, None]
    contact = impact[None, :, :2]+radius[None, :, None]*direction[:, None, :]
    nearest = np.linalg.norm(contact-centre[:, None], axis=2).argmin(axis=1)
    assert np.array_equal(np.sort(nearest), np.unique(parents))
    source = impact[nearest]
    radial = ridge-source[:, None, :2]
    r = radius[nearest]
    k = np.pi/(6*r)
    c = np.sqrt(9.81/k+.000072*k)
    dx = np.linalg.norm(radial-r[:, None, None]*speed/c[:, None, None], axis=2)
    dv = np.abs(np.linalg.norm(speed, axis=2)-c[:, None])
    delay = np.abs((t+phase-source[:, 2])*obj['cycle_s'])
    return list(zip(dx.max(axis=1), dv.max(axis=1), delay))


def check_impacts(packets, count, level):
    """Check that every rebound starts at an actual landing in its cycle."""
    primary = {ob['cycle_s']: ob for ob in packets if '飞行水滴' in ob.name}
    secondary = [ob for ob in packets if '入水与回溅' in ob.name]
    assert len(primary) == len(secondary) == count
    errors, waves = [], []
    for obj in secondary:
        parent = primary[obj['cycle_s']]
        impact, radius = crossings(parent, True)
        rebound, _ = crossings(obj, False)
        phase = (parent['starting_phase']-obj['starting_phase']) % 1
        rebound[:, 2] += phase
        nearest = np.linalg.norm(rebound[:, None, :2]-impact[None, :, :2], axis=2).argmin(axis=1)
        waves.extend(check_waves(obj, impact, radius, nearest, phase, 16 if level else 20))
        dx, dy, dt = (rebound-impact[nearest]).T
        errors.extend(zip(np.hypot(dx, dy), np.abs(dt)*obj['cycle_s']))
    errors_max = np.max(waves, axis=0)
    assert np.all(errors_max < (.0001, .0004, .00001)), errors_max
    print('waves', len(waves), 'maximum errors (m, m/s, s)', errors_max)
    distance, delay = np.max(errors, axis=0)
    assert distance < .0001 and delay < .00001, (distance, delay)
    print('impacts', len(errors), 'rebounds, max error', distance, 'm and', delay, 's')


def check(level):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    base_palette()
    fountain.build({'origin':[111,1.7],'yaw':69.4},scene.collection,level)
    packets=[ob for ob in scene.objects if 'cycle_s' in ob]
    count=len(fountain.AERATORS)*(38 if not level else 31)
    check_impacts(packets, count, level)
    print('reset',level,len(packets),'packets',sum(check_reset(ob) for ob in packets),'vertices')
    previous={}
    max_error=0.
    measured=0
    for frame in range(954,1034):
        scene.frame_set(frame)
        for obj in packets:
            keys=obj.data.shape_keys
            assert all(d.driver.is_valid for d in keys.animation_data.drivers)
            base,linear,arc=keys.key_blocks
            t=(linear.value-.125)/.75
            predict=((frame-1)/(24*obj['cycle_s'])+obj['starting_phase'])%1
            assert abs(t-predict)<.0001, (obj.name,t,predict)
            # First four vertices form the waist of the first drop.
            z=sum(base.data[i].co.z*(1-linear.value-arc.value)
                  +linear.data[i].co.z*linear.value
                  +arc.data[i].co.z*arc.value for i in range(4))/4
            hist=previous.setdefault(obj.name,[])
            if hist and t<hist[-1][0]:
                assert z < fountain.WATER and hist[-1][1]<fountain.WATER
                hist.clear()
            if len(hist)>=2:
                error=abs((z-2*hist[-1][1]+hist[-2][1])*24**2+9.81)
                max_error=max(max_error,error)
                measured+=1
            hist.append((t,z))
    assert max_error<.01, max_error
    print('flight',level,len(packets),'packets',measured,'acceleration tests',max_error)


for lod in (0,1):
    check(lod)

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
    return len(base)


def check(level):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    base_palette()
    fountain.build({'origin':[111,1.7],'yaw':69.4},scene.collection,level)
    packets=[ob for ob in scene.objects if 'cycle_s' in ob]
    count=len(fountain.AERATORS)*(38 if not level else 31)
    assert len(packets)==count+7*len(fountain.AERATORS)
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

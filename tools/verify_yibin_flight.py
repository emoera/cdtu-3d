"""Audit the actual animated jet vertices, without changing a saved file.

Run in Blender or bpy 5.2 with this repository as the current directory.
"""
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from campuskit import base_palette
import yibin_fountain as fountain


def check(level):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    base_palette()
    fountain.build({'origin':[111,1.7],'yaw':69.4},scene.collection,level)
    streams=[ob for ob in scene.objects if 'cycle_s' in ob]
    assert len(streams)==len(fountain.AERATORS)*(38 if not level else 31)
    previous={}
    max_error=0.
    measured=0
    for frame in range(954,1034):
        scene.frame_set(frame)
        for obj in streams:
            keys=obj.data.shape_keys
            assert all(d.driver.is_valid for d in keys.animation_data.drivers)
            base,linear,arc=keys.key_blocks
            t=(linear.value-.125)/.75
            predict=((frame-1)/(24*obj['cycle_s'])+obj['starting_phase'])%1
            assert abs(t-predict)<.0001, (obj.name,t,predict)
            # Midpoint of the first three vertices, the base of the drop.
            z=sum(base.data[i].co.z*(1-linear.value-arc.value)
                  +linear.data[i].co.z*linear.value
                  +arc.data[i].co.z*arc.value for i in range(3))/3
            hist=previous.setdefault(obj.name,[])
            if hist and t<hist[-1][0]:
                assert z < -1.58 and hist[-1][1]<-1.58
                hist.clear()
            if len(hist)>=2:
                error=abs((z-2*hist[-1][1]+hist[-2][1])*24**2+9.81)
                max_error=max(max_error,error)
                measured+=1
            hist.append((t,z))
    assert max_error<.01, max_error
    print('flight',level,len(streams),'packets',measured,'acceleration tests',max_error)


for lod in (0,1):
    check(lod)

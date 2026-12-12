"""Reproduce the pre-survey exclusion mask for placement seeds outside the lab.

A project-wide seeded random sequence generated the earlier surveyed views.
Even a small cut to a road changes rejection sampling far outside the edit.
This is a disposable sampling pass only. No legacy mesh is sent to Blender.
"""
from pathlib import Path
from shapely.affinity import rotate,translate
from shapely.geometry import LineString,box
import runpy


def proxies():
    for name,x,y,w,h in (('S06',0,35,88,30),('S07',31,-14,26,62),('S08',-15,-15,58,64)):
        yield name,translate(rotate(box(x-w/2,y-h/2,x+w/2,y+h/2),45,origin=(0,0)),-322,-187)
    yield 'P03',LineString([(-395.5,-189.6),(-389,-165),(-366,-143),(-334,-116),(-319.6,-112.5)])


def outside(plan):
    old=runpy.run_path(str(Path(__file__).with_name('plan_yibin.py')),
                       init_globals={'_sampling_only':True})['plan']
    def local(x,y):
        return -425<x<-231 and -296<y<-96
    def inside(item):
        return local(*item[1:3])
    # Only the south-west lot uses the new candidates. The order of all
    # original samples outside the lot is retained, including wetland reeds.
    changed=iter(p for p in plan['props'] if inside(p))
    keep=[]
    for item in old['props']:
        if inside(item):
            item=next(changed,None)
        if item:
            keep.append(item)
    keep.extend(changed)
    return keep

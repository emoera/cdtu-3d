"""Independent planar and rephotography checks of Zhonghong Hall, in metres.

Run under the site-plan Python environment. Recomputes old and current values
from the retained survey feature, without requiring a checkout of R13.
"""
from pathlib import Path
from math import radians
import json
import sys

import numpy as np
import shapely as sh
from shapely.affinity import rotate, translate

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
from yibin_camera import world, pose, YAW

data = root/'data/yibin'
plan = json.loads((data/'site.json').read_text())
sources = json.loads((data/'survey/campus_m.geojson').read_text())['features']
survey = sh.geometry.shape(next(f['geometry'] for f in sources
                                if f['properties']['osm_id'] == 1280204331))
prior = [(-41.6,153.6,46,16.2,66.6),(-31.7,123,36,15.4,-19.3),
         (-39.4,191.5,41,36.5,23)]
# Explicitly keep both readings of the four disputed left roof corners.
old = [(145,268),(325,300),(462,261),(306,218)]
again = [(161,230),(146,296),(462,261),(381,217)]
names = ['图书馆','悦彬楼','北院','南端','湖侧']
picks = [[0,3,2,1,3,0,2],[2,3,6,7],[2,3,0,1],[0,4,1],[3,7]]


def wings(previous):
    parts = {n:next(b.copy() for b in plan['buildings'] if n in b['name']) for n in names}
    if previous:
        for name,(x,y,w,d,a) in zip(('湖侧','南端','北院'),prior):
            parts[name]['pose'] = (*world((x,y,0))[:2],a+np.degrees(YAW))
            parts[name]['size'] = (w,d,parts[name]['size'][2])
    return parts


def footprint(parts):
    rects = []
    for name in ('湖侧','南端','北院'):
        b = parts[name]
        w,d,_ = b['size']
        x,y,a = b['pose']
        rects.append(translate(rotate(sh.box(-w/2,-d/2,w/2,d/2),a,(0,0)),x,y))
    outline = sh.union_all(rects)
    assert outline.geom_type=='Polygon'
    return survey.intersection(outline).area/survey.union(outline).area


def image(parts):
    eye,(rx,ry,rz),lens = pose(1351)
    sx,sy,sz = np.sin([rx,ry,rz])
    cx,cy,cz = np.cos([rx,ry,rz])
    basis = np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]]) @ np.array(
        [[cy,0,sy],[0,1,0],[-sy,0,cy]]) @ np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]])
    out = []
    for name,ids in zip(names,picks):
        x,y,a = parts[name]['pose']
        w,d,h = parts[name]['size']
        c,s = np.cos(radians(a)),np.sin(radians(a))
        for j,k in enumerate(ids):
            u = w*.5*(-1 if k%4 in (0,3) else 1)
            v = d*.5*(-1 if k%4 in (0,1) else 1)
            z = 14 if name=='图书馆' and j>=4 else .14+(h if k<4 else 0)
            X,Y,Z = basis.T@(np.array([x+c*u-s*v,y+s*u+c*v,z])-eye)
            assert Z<0
            out.append(np.array([512,288])+1024*lens/36/Z*np.array([-X,Y]))
    return np.asarray(out)


def residual(points, north):
    target = [(848,64),(748,68),(600,65),(699,61),(742,161),(840,146),(599,143),
              (815,238),(969,283),(806,370),(952,447),*north,
              (634,195),(630,263),(550,187),(592,218),(590,316)]
    squares = np.sum((points-target)**2,axis=1)
    return tuple(round(float(np.sqrt(v.mean())),2) for v in (squares,squares[11:]))


if __name__=='__main__':
    for previous in (True,False):
        parts = wings(previous)
        px = image(parts)
        print('R13' if previous else 'current','IoU',round(footprint(parts),5),
              'original (all, hall)',residual(px,old),'reviewed (all, hall)',residual(px,again))
    assert footprint(wings(False))>.97
